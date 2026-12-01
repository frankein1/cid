# =============================================================================
# CID - Application web pour les Maisons départementales de la solidarité
# Copyright (C) 2026 Frederic COTTA
# Assistance technique : IA
#
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Ce programme est un logiciel libre : vous pouvez le redistribuer et/ou le
# modifier selon les termes de la Licence Publique Générale Affero GNU publiée
# par la Free Software Foundation, soit la version 3 de la licence, soit (à
# votre gré) toute version ultérieure.
#
# Ce programme est distribué dans l'espoir qu'il sera utile, mais SANS AUCUNE
# GARANTIE. Voir le fichier LICENCE.md ou <https://gnu.org> pour
# plus de détails.
# =============================================================================

# =============================================================================
# © AGPL3 - CID - Developpeur : Frederic COTTA
# Assistance technique: l'IA
# Interdiction de réutilisation commerciale
# =============================================================================
# AidFi/services/afase_circuit.py
"""
Circuit du paiement d'une AFASE accordée :

  cadre (ou secrétariat) ──► SERVICE DE CONTRÔLE ──► logiciel comptable (service finances) ──► paierie
  « transmettre »            « paiement demandé »                                      « payé » → clôture

- La transmission est BLOQUÉE tant que le dossier est incomplet (évite les allers-retours) :
  identité(s), livret de famille, RIB du destinataire du paiement, facture ou devis.
- Le service de contrôle voit le dossier complet (pièces comprises) ; les finances ne reçoivent,
  via le logiciel comptable, que le nom, le RIB et la somme : rien n'en passe par CID.
- Le contrôle peut renvoyer le dossier à la MDS avec un motif.
- Chaque étape prévient le suivant par message CID ; le paiement prévient l'AS et le cadre.
"""
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from AidFi.models.m_generique import PIECES_EQUIVALENTES, PIECES_REQUISES_AFASE, PieceJustificative

STATUTS_CONTROLE = ('TRANSMISE_CONTROLE', 'PAIEMENT_DEMANDE', 'CLOTUREE')


class CircuitErreur(Exception):
    pass


# -----------------------------------------------------------------------------
# Droits
# -----------------------------------------------------------------------------

def est_controle(user):
    return user.is_authenticated and user.a_la_capacite('afase_controle')


def controle_peut_voir(user, demande):
    """Le service de contrôle voit les dossiers qui lui ont été transmis (toutes MDS)."""
    decision = getattr(demande, 'decision', None)
    return (est_controle(user) and demande.statut in STATUTS_CONTROLE
            and decision is not None and decision.date_transmission_controle is not None)


def inspecteur_peut_voir(user, demande):
    """Famille avec une mesure ASE : l'inspecteur enfance-famille décide, il voit donc le dossier déposé."""
    return (user.is_authenticated and user.a_la_capacite('ip_pief')
            and getattr(demande, 'decision_inspecteur', False) and demande.statut != 'BROUILLON')


def peut_transmettre(user, demande):
    decision = getattr(demande, 'decision', None)
    if demande.statut != 'ACCORDEE' or not decision or decision.type_decision != 'ACCORD':
        return False
    if inspecteur_peut_voir(user, demande):
        return True
    return any(user.peut_agir_sur_objet(demande, cap) for cap in ('peut_decider', 'peut_valider_cheque_aidfi'))


# -----------------------------------------------------------------------------
# Complétude du dossier
# -----------------------------------------------------------------------------

def etat_pieces(demande):
    """[(code, libellé, nombre de pièces jointes)] pour les pièces exigées."""
    pieces = PieceJustificative.objects.filter(demande_id=demande.pk, document_ged__isnull=False)
    return [(code, libelle, pieces.filter(type_piece__in=PIECES_EQUIVALENTES.get(code, (code,))).count())
            for code, libelle in PIECES_REQUISES_AFASE]


def pieces_manquantes(demande):
    return [libelle for code, libelle, n in etat_pieces(demande) if n == 0]


# -----------------------------------------------------------------------------
# Messages
# -----------------------------------------------------------------------------

def _agent_depot(demande):
    from AidFi.models.m_generique import SuiviDemande
    depot = SuiviDemande.objects.filter(demande_id=demande.pk, statut_nouveau="DEPOSEE").order_by('-id').first()
    return (depot.agent if depot and depot.agent else None) or demande.cree_par


def _prevenir(expediteur, destinataires, demande, objet, texte):
    from AidFi.signals import _envoyer
    for d in {u for u in destinataires if u and u.pk != expediteur.pk}:
        _envoyer(expediteur, d, demande, objet=objet, contenu=texte + "\n\nMessage automatique de CID.",
                 motif='suivi_dossier', priorite='importante')


def _titre(demande):
    b = demande.beneficiaire
    return f"{b.prenom} {b.nom.upper()} (dossier {demande.pk})"


def _pieces_et_documents(demande):
    """(documents de la GED joints au dossier, pages réelles de ces pièces)."""
    from logement.services import envoi
    pieces = demande.pieces_justificatives.filter(document_ged__isnull=False).select_related('document_ged')
    documents = []
    for code, _libelle in PIECES_REQUISES_AFASE:
        documents += [p.document_ged for p in pieces.filter(type_piece__in=PIECES_EQUIVALENTES.get(code, (code,)))]
    return documents, envoi.pages_documents(documents)


def _adresses_uagaf():
    """Adresses de l'UAGAF : destinataires actifs saisis ou importés dans l'administration ; à défaut, la variable
    d'environnement AFASE_UAGAF_EMAILS, puis les agents du service de contrôle."""
    from django.conf import settings
    from core.models import User
    from AidFi.services.destinataires_uagaf import adresses_actives
    if adresses_actives():
        return adresses_actives()
    if getattr(settings, 'AFASE_UAGAF_EMAILS', None):
        return list(settings.AFASE_UAGAF_EMAILS)
    return list(User.objects.filter(is_active=True, profils__code='SERVICE_CONTROLE_AFASE', profils__actif=True)
                .exclude(email='').values_list('email', flat=True).distinct())


def _envoyer_dossier(demande, user, mode):
    """Envoi du dossier au service de contrôle ; enregistre l'envoi (pages évitées si envoi par mail)."""
    from logement.models import EnvoiDossier
    from logement.services import envoi
    documents, pages_pieces = _pieces_et_documents(demande)
    if mode == EnvoiDossier.MAIL:
        if not envoi.mail_configure():
            raise CircuitErreur("La messagerie de CID n'est pas réglée : choisissez l'envoi imprimé.")
        destinataires = _adresses_uagaf()
        if not destinataires:
            raise CircuitErreur("Aucune adresse de l'UAGAF n'est réglée (administration : Destinataires de l'UAGAF).")
        d = demande.decision
        objet = envoi.objet_mail(demande.mds, f"AFASE n° {demande.pk}", demande.beneficiaire)
        message = (f"Dossier AFASE complet, transmis par {user.get_full_name() or user.username}.\n"
                   f"Montant accordé : {d.montant_accorde} € ; paiement à : {d.get_paiement_a_display()}"
                   f"{' – ' + d.organisme_paiement if d.organisme_paiement else ''}.\n"
                   f"Pièces jointes : {len(documents)} document(s).")
        try:
            envoi.envoyer_mail(destinataires, objet, message, None, None, documents,
                               reply_to=demande.mds.email if demande.mds else None)
        except Exception as e:                                       # noqa: BLE001
            raise CircuitErreur(f"L'envoi par mail à l'UAGAF a échoué : {e}") from e
    envoi.enregistrer(demande, "AFASE", demande.mds, mode, 0, pages_pieces)   # l'AFASE n'a pas de PDF : dossier = 0


# -----------------------------------------------------------------------------
# Étapes
# -----------------------------------------------------------------------------

@transaction.atomic
def transmettre(demande, user, paiement_a, organisme, identites_confirmees, mode=None):
    from core.models import User
    if not peut_transmettre(user, demande):
        raise CircuitErreur("Ce dossier ne peut pas être transmis.")
    manque = pieces_manquantes(demande)
    if manque:
        raise CircuitErreur("Dossier incomplet : " + " ; ".join(manque) + ".")
    if not identites_confirmees:
        raise CircuitErreur("Confirmez que les pièces d'identité de toutes les personnes concernées sont jointes.")
    if paiement_a not in ('FAMILLE', 'ORGANISME'):
        raise CircuitErreur("Indiquez à qui le paiement doit être fait.")
    if paiement_a == 'ORGANISME' and not organisme.strip():
        raise CircuitErreur("Indiquez l'organisme qui recevra le paiement.")
    d = demande.decision
    d.paiement_a, d.organisme_paiement = paiement_a, organisme.strip() if paiement_a == 'ORGANISME' else ""
    d.date_transmission_controle, d.transmis_par, d.motif_renvoi = timezone.now(), user, ""
    d.save(update_fields=['paiement_a', 'organisme_paiement', 'date_transmission_controle', 'transmis_par',
                          'motif_renvoi'])
    demande.statut, demande._acteur = 'TRANSMISE_CONTROLE', user
    demande.save(update_fields=['statut'])
    from logement.models import EnvoiDossier
    _envoyer_dossier(demande, user, mode or EnvoiDossier.MAIL)
    controleurs =User.objects.filter(is_active=True, profils__code='SERVICE_CONTROLE_AFASE',
                                      profils__actif=True).distinct()
    _prevenir(user, controleurs, demande, f"AFASE à contrôler : {_titre(demande)}",
              f"La MDS {demande.mds} transmet l'AFASE n° {demande.pk} accordée pour "
              f"{d.montant_accorde} € (paiement à : {d.get_paiement_a_display()}"
              f"{' – ' + d.organisme_paiement if d.organisme_paiement else ''}).\n"
              f"Le dossier est complet. Transmis par {user.get_full_name() or user.username}.")


@transaction.atomic
def demander_paiement(demande, user, date, reference):
    if not est_controle(user) or demande.statut != 'TRANSMISE_CONTROLE':
        raise CircuitErreur("Action réservée à l'UAGAF, sur un dossier transmis.")
    d = demande.decision
    d.date_demande_paiement = date or timezone.localdate()
    d.reference_comptable, d.controle_par = (reference or "").strip()[:60], user
    d.save(update_fields=['date_demande_paiement', 'reference_comptable', 'controle_par'])
    demande.statut, demande._acteur = 'PAIEMENT_DEMANDE', user
    demande.save(update_fields=['statut'])


@transaction.atomic
def enregistrer_paiement(demande, user, date, montant):
    if not est_controle(user) or demande.statut != 'PAIEMENT_DEMANDE':
        raise CircuitErreur("Action réservée à l'UAGAF, après la demande de paiement.")
    d = demande.decision
    d.date_delivrance = date or timezone.localdate()
    d.montant_delivre = montant if montant is not None else d.montant_accorde
    if d.montant_delivre < 0 or d.montant_delivre > d.montant_accorde:
        raise CircuitErreur("Le montant payé doit être compris entre 0 et le montant accordé.")
    d.save(update_fields=['date_delivrance', 'montant_delivre'])
    demande.statut, demande._acteur = 'CLOTUREE', user
    demande.save(update_fields=['statut'])
    partiel = d.montant_delivre < d.montant_accorde
    _prevenir(user, [_agent_depot(demande), d.decide_par, d.transmis_par], demande,
              f"AFASE payée : {_titre(demande)}",
              f"L'AFASE n° {demande.pk} a été payée le {d.date_delivrance:%d/%m/%Y} : {d.montant_delivre} €"
              f"{' (paiement partiel, accordé : ' + str(d.montant_accorde) + ' €)' if partiel else ''}"
              f" à {d.get_paiement_a_display().lower()}{' – ' + d.organisme_paiement if d.organisme_paiement else ''}.\n"
              f"Le dossier est clôturé.")


@transaction.atomic
def renvoyer(demande, user, motif):
    if not est_controle(user) or demande.statut != 'TRANSMISE_CONTROLE':
        raise CircuitErreur("Seul un dossier en attente de contrôle peut être renvoyé.")
    if not (motif or "").strip():
        raise CircuitErreur("Indiquez le motif du renvoi.")
    d = demande.decision
    d.motif_renvoi, d.date_transmission_controle, d.controle_par = motif.strip(), None, user
    d.save(update_fields=['motif_renvoi', 'date_transmission_controle', 'controle_par'])
    demande.statut, demande._acteur = 'ACCORDEE', user
    demande.save(update_fields=['statut'])
    _prevenir(user, [d.transmis_par, d.decide_par, _agent_depot(demande)], demande,
              f"AFASE renvoyée par le contrôle : {_titre(demande)}",
              f"L'UAGAF renvoie l'AFASE n° {demande.pk} à la MDS.\nMotif : {motif.strip()}\n"
              f"Complétez le dossier puis transmettez-le à nouveau.")


def lire_montant(texte):
    texte = (texte or "").replace(",", ".").replace("€", "").strip()
    return Decimal(texte) if texte else None
