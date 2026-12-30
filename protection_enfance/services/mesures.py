# =============================================================================
# CID - Application web de gestion des dossiers sociaux numériques
# Copyright (c) 2026 Frederic Cotta & Eric Janoyer
# assistance technique : IA
# SPDX-License-identifier : AGPL-3.0-or-later
# ce programme est un logiciel libre tel que défini dans la licence AGPL et distribué dans l'espoir
# qu'il sera utile, mais sans aucune garantie. Il vous appartient donc de souscrire, si vous le souhaitez,
# un contrat de maintenance (auprès du prestataire de votre choix) afin d'en garantir l'installation
# et la disponibilité.
# =============================================================================

# protection_enfance/services/mesures.py
"""
Règles des mesures de protection : durée maximale, échéances, points d'attention, ouverture depuis une IP,
renouvellement, fin. CID prévient, il ne bloque pas une décision déjà prise par un juge ou un inspecteur.
"""
from dataclasses import dataclass
from datetime import date

from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.utils import timezone

from protection_enfance import normes
from protection_enfance.models.m_mesure import (A_COMPLETER, AED, AEMO, EN_COURS, ENTOURAGE, JEUNE_MAJEUR, PLACEMENT,
                                                PPE, RAPPORT, TERMINEE, TISF, HistoriqueMesure, LieuAccueil,
                                                MesureProtection)
from protection_enfance.models.m_parametres import ParametresEnfance

# Suite décidée par l'inspecteur → mesures que l'on peut ouvrir depuis l'IP
TYPES_PAR_DECISION = {'AED': (AED, TISF), 'SAISINE_PROCUREUR': (AEMO, PLACEMENT)}


class MesureError(Exception):
    """Étape impossible : le message est affiché tel quel."""


@dataclass(frozen=True)
class Echeance:
    libelle: str
    date: date
    jours: int          # jours restants (négatif : dépassée)
    niveau: str         # 'retard', 'proche' ou 'ok'


def journal(mesure, user, action, commentaire=""):
    return HistoriqueMesure.objects.create(mesure=mesure, action=action[:200], user=user, commentaire=commentaire)


def age_a(enfant, jour):
    """Âge en années révolues ce jour-là ; None si la date de naissance est inconnue."""
    if not enfant.date_naissance or not jour:
        return None
    return relativedelta(jour, enfant.date_naissance).years


# ---------------------------------------------------------------------- durées
def regle_duree(type_mesure, enfant, date_decision):
    """Code de la règle légale qui fixe la durée maximale de cette mesure."""
    if type_mesure == PLACEMENT:
        age, seuil = age_a(enfant, date_decision), normes.valeur('AGE_PLACEMENT_JEUNE', date_decision)
        if seuil is not None and age is not None and age < seuil:
            return 'DUREE_PLACEMENT_JEUNE'
    return 'DUREE_JUDICIAIRE' if type_mesure in (PLACEMENT, AEMO) else 'DUREE_ADMINISTRATIVE'


def duree_max_mois(type_mesure, enfant, date_decision):
    return normes.valeur(regle_duree(type_mesure, enfant, date_decision), date_decision)


def duree_proposee_mois(type_mesure, enfant, date_decision, p=None):
    p = p or ParametresEnfance.courant()
    plafond = duree_max_mois(type_mesure, enfant, date_decision)
    return min(plafond, {AED: p.duree_aed_mois, TISF: p.duree_tisf_mois}.get(type_mesure, plafond))


def fin_apres(debut, mois):
    """Dernier jour d'une période de n mois : du 15/01/2027 pour 12 mois → 14/01/2028."""
    return debut + relativedelta(months=mois) - relativedelta(days=1)


# ---------------------------------------------------------------------- échéances
def chaine(mesure):
    """La mesure et celles qu'elle renouvelle, de la plus récente à la plus ancienne."""
    vues, m = [], mesure
    while m is not None and m.pk not in [v.pk for v in vues]:
        vues.append(m)
        m = m.precedente
    return vues


def _derniere(mesures, type_suivi):
    dates = [s.date for m in mesures for s in m.suivis.all() if s.type_suivi == type_suivi]
    return max(dates, default=None)


def _court(legal, local):
    return min(legal, local) if local else legal


def echeances(mesure, aujourd_hui=None, p=None):
    """Échéances d'une mesure en cours, de la plus proche à la plus lointaine. Le plus court du délai légal et du
    délai local s'applique."""
    if mesure.statut != EN_COURS or not mesure.date_debut:
        return []
    p = p or ParametresEnfance.courant()
    aujourd_hui = aujourd_hui or timezone.localdate()
    mesures = chaine(mesure)
    origine = min(m.date_debut for m in mesures if m.date_debut)
    dues = []
    if mesure.date_fin_prevue:
        dues.append(("Fin de la mesure", mesure.date_fin_prevue))
    if mesure.type_mesure != JEUNE_MAJEUR and _derniere(mesures, PPE) is None:
        dues.append(("Projet pour l'enfant", origine + relativedelta(months=_court(normes.valeur('PPE', origine), p.delai_ppe_mois))))
    if mesure.type_mesure not in (TISF, JEUNE_MAJEUR):
        base = _derniere(mesures, RAPPORT) or origine
        age = age_a(mesure.enfant, base)
        jeune = age is not None and age < normes.valeur('AGE_RAPPORT_JEUNE', aujourd_hui)
        mois = _court(normes.valeur('RAPPORT_JEUNE' if jeune else 'RAPPORT', aujourd_hui), p.rapport_mois)
        dues.append(("Rapport de situation", base + relativedelta(months=mois)))
    delai_entourage = normes.valeur('ENTOURAGE_URGENCE', mesure.date_decision)
    if (mesure.type_mesure == PLACEMENT and mesure.en_urgence and delai_entourage
            and _derniere([mesure], ENTOURAGE) is None):
        dues.append(("Évaluation de l'entourage",
                     mesure.date_decision + relativedelta(months=delai_entourage)))
    if mesure.avec_accueil and mesure.type_mesure != JEUNE_MAJEUR and mesure.enfant.date_naissance:
        entretien = mesure.enfant.date_naissance + relativedelta(years=normes.valeur('JM_ENTRETIEN_AVANT', aujourd_hui))
        if entretien <= aujourd_hui + relativedelta(years=1) and _derniere(mesures, 'ENT_MAJORITE') is None:
            dues.append(("Entretien avant la majorité", entretien))
    res = []
    for libelle, jour in dues:
        jours = (jour - aujourd_hui).days
        res.append(Echeance(libelle, jour, jours,
                            'retard' if jours < 0 else 'proche' if jours <= p.alerte_jours else 'ok'))
    return sorted(res, key=lambda e: e.date)


# ---------------------------------------------------------------------- points d'attention
def attentions(mesure):
    """Phrases d'alerte sur la mesure : jamais bloquantes."""
    res = []
    if mesure.statut == TERMINEE:
        return res
    loi = normes.loi_2026(mesure.date_decision)
    if mesure.date_debut and mesure.date_fin_prevue:
        maxi = duree_max_mois(mesure.type_mesure, mesure.enfant, mesure.date_decision)
        if mesure.date_fin_prevue > fin_apres(mesure.date_debut, maxi):
            article = normes.version_applicable(
                regle_duree(mesure.type_mesure, mesure.enfant, mesure.date_decision), mesure.date_decision).article
            res.append(f"La durée dépasse {maxi} mois, le maximum prévu pour cette mesure ({article})" + (
                ", sauf accueil de plus longue durée décidé par le juge." if mesure.type_mesure == PLACEMENT else "."))
    if mesure.type_mesure == PLACEMENT and loi and mesure.precedente_id and not mesure.motivation_renouvellement.strip():
        res.append("Le renouvellement d'un placement doit être spécialement motivé : indiquez le motif retenu par le juge.")
    if not mesure.judiciaire and mesure.statut == EN_COURS and not mesure.accord_parents:
        res.append("Indiquez qui a donné son accord écrit à cette mesure administrative.")
    if mesure.accord_parents == 'UN_SUR_DEUX':
        if not loi and mesure.type_mesure not in (AED, TISF):      # aide à domicile : L. 222-2, un parent suffit
            res.append("L'accord d'un seul des deux parents n'est prévu que par la loi votée en décembre 2026, qui ne "
                       "s'applique pas à cette décision.")
        elif loi and mesure.type_mesure in (AED, TISF):
            res.append("Intervention au domicile : tous les titulaires de l'autorité parentale qui y vivent doivent "
                       "donner leur accord.")
        if loi and not mesure.date_information_parent:
            res.append("L'autre titulaire de l'autorité parentale peut s'opposer : indiquez quand il a été informé.")
    if mesure.type_mesure != JEUNE_MAJEUR and mesure.date_fin_prevue and mesure.enfant.date_naissance:
        majorite = mesure.enfant.date_naissance + relativedelta(years=18)
        if mesure.date_fin_prevue > majorite:
            res.append(f"L'enfant sera majeur le {majorite:%d/%m/%Y}, avant la fin prévue de la mesure.")
    if mesure.type_mesure == JEUNE_MAJEUR and mesure.enfant.date_naissance:
        if mesure.date_debut and age_a(mesure.enfant, mesure.date_debut) < 18:
            res.append("Le jeune est mineur au début de la mesure : elle n'est possible que s'il est émancipé.")
        age_limite = normes.valeur('AGE_FIN_JEUNE_MAJEUR', mesure.date_decision)
        limite = mesure.enfant.date_naissance + relativedelta(years=age_limite)
        if mesure.date_fin_prevue and mesure.date_fin_prevue >= limite:
            res.append(f"Le jeune aura {age_limite} ans le {limite:%d/%m/%Y}, avant la fin prévue de la mesure.")
    if mesure.avec_accueil and mesure.statut == EN_COURS and not any(
            a.date_fin is None or a.date_fin >= timezone.localdate() for a in mesure.accueils.all()):
        res.append("Aucun lieu d'accueil en cours n'est indiqué.")
    for a in mesure.accueils.all():
        if a.assistant_id and not a.date_fin:
            if a.assistant.statut != 'AGREE':
                res.append(f"{a.designation} : l'agrément n'est pas en cours.")
            elif a.assistant.type_agrement == 'RELAIS' and a.type_lieu != 'ACCUEIL_RELAIS':
                res.append(f"{a.designation} : l'agrément ne permet que des accueils relais.")
            elif a.assistant.places and a.assistant.places_occupees() > a.assistant.places:
                res.append(f"{a.designation} : plus d'enfants accueillis que de places agréées.")
        preavis = normes.valeur('AVIS_DEPARTEMENT', a.date_debut)
        if not a.hors_departement or not preavis or a.date_fin:
            continue
        if not a.date_avis_departement:
            res.append(f"{a.designation} est hors du département : prévenez le Département d'accueil "
                       f"({preavis} mois avant l'arrivée, ou sans délai en urgence).")
        elif not mesure.en_urgence and a.date_avis_departement > a.date_debut - relativedelta(
                months=preavis):
            res.append(f"{a.designation} : le Département d'accueil a été prévenu moins de "
                       f"{preavis} mois avant l'arrivée.")
    return res


# ---------------------------------------------------------------------- circuit
def enfants_de_l_ip(ip):
    """[(enfant de l'IP, mesures déjà ouvertes)] — sans dossier CID, aucune mesure ne peut être ouverte."""
    res = []
    for e in ip.enfants.select_related('beneficiaire'):
        deja = list(ip.mesures.filter(enfant=e.beneficiaire)) if e.beneficiaire_id else []
        res.append((e, deja))
    return res


def peut_ouvrir_depuis(ip, user):
    from protection_enfance.models.m_mesure import CAP_PIEF, CAP_PILOTER_ASE
    if ip.statut != 'CLOTUREE' or ip.decision_finale not in TYPES_PAR_DECISION:
        return False
    if user.is_superuser or user.a_la_capacite(CAP_PIEF):
        return True
    return user.a_la_capacite(CAP_PILOTER_ASE) and bool(ip.mds) and user.a_acces_mds(ip.mds)


@transaction.atomic
def ouvrir_depuis_ip(ip, user, type_mesure, enfants):
    """Une mesure « à compléter » par enfant choisi, reprenant ce que l'IP sait déjà."""
    if ip.statut != 'CLOTUREE' or type_mesure not in TYPES_PAR_DECISION.get(ip.decision_finale, ()):
        raise MesureError("Cette mesure ne correspond pas à la suite décidée pour l'IP.")
    if not enfants:
        raise MesureError("Choisissez au moins un enfant.")
    # Verrou sur l'IP : deux clics rapprochés n'ouvrent pas deux fois la même mesure
    type(ip).objects.select_for_update().get(pk=ip.pk)
    creees = []
    for e in enfants:
        if e.ip_id != ip.pk or not e.beneficiaire_id:
            raise MesureError(f"{e} n'a pas de dossier dans CID : créez-le avant d'ouvrir la mesure.")
        if ip.mesures.filter(enfant=e.beneficiaire, type_mesure=type_mesure).exists():
            raise MesureError(f"{e} : cette mesure est déjà ouverte.")
        administrative = ip.decision_finale == 'AED'
        m = MesureProtection.objects.create(
            enfant=e.beneficiaire, type_mesure=type_mesure, ip=ip, mds=ip.mds, cree_par=user, statut=A_COMPLETER,
            # Administrative : la décision est celle de l'inspecteur. Judiciaire : le juge n'a pas encore statué.
            date_decision=timezone.localtime(ip.date_cloture).date() if administrative and ip.date_cloture else None,
            decidee_par="Inspecteur enfance famille" if administrative else "")
        journal(m, user, f"Mesure ouverte à la suite de l'IP {ip.numero}")
        creees.append(m)
    from protection_enfance.services.ip_circuit import journal as journal_ip
    journal_ip(ip, user, "Mesures ouvertes : " + ", ".join(m.numero for m in creees),
               "; ".join(str(m.enfant) for m in creees))
    return creees


@transaction.atomic
def terminer(mesure, user, date_fin, motif):
    if mesure.statut != EN_COURS:
        raise MesureError("Seule une mesure en cours peut être terminée.")
    if date_fin < mesure.date_debut:
        raise MesureError("La fin ne peut pas précéder le début de la mesure.")
    mesure.statut, mesure.date_fin_reelle, mesure.motif_fin = TERMINEE, date_fin, motif
    mesure.save()
    # Le dernier accueil s'arrête avec la mesure ; un renouvellement le reprend dans la nouvelle
    mesure.accueils.filter(date_fin__isnull=True, date_debut__lte=date_fin).update(date_fin=date_fin)
    journal(mesure, user, f"Mesure terminée le {date_fin:%d/%m/%Y}", mesure.get_motif_fin_display())


@transaction.atomic
def renouveler(mesure, user):
    """Termine la mesure à son terme et prépare la suivante, à compléter avec la nouvelle décision."""
    if mesure.statut != EN_COURS or not mesure.date_fin_prevue:
        raise MesureError("Seule une mesure en cours, avec une fin prévue, peut être renouvelée.")
    if MesureProtection.objects.filter(precedente=mesure).exists():
        raise MesureError("Cette mesure est déjà renouvelée.")
    nouvelle = MesureProtection.objects.create(
        enfant=mesure.enfant, type_mesure=mesure.type_mesure, ip=mesure.ip, precedente=mesure, mds=mesure.mds,
        referent=mesure.referent, service_executant=mesure.service_executant, objectifs=mesure.objectifs,
        renforcee=mesure.renforcee, decidee_par=mesure.decidee_par, cree_par=user, statut=A_COMPLETER,
        date_debut=mesure.date_fin_prevue + relativedelta(days=1))
    journal(mesure, user, f"Renouvellement préparé : {nouvelle.numero}")
    journal(nouvelle, user, f"Renouvellement de la mesure {mesure.numero}")
    return nouvelle


@transaction.atomic
def activer(mesure, user):
    """La décision et les dates sont saisies : la mesure commence ; celle qu'elle renouvelle se termine."""
    mesure.statut = EN_COURS
    mesure.save()
    regle = normes.version_applicable(regle_duree(mesure.type_mesure, mesure.enfant, mesure.date_decision), mesure.date_decision)
    # Trace utile à un contrôle : la règle appliquée ce jour-là et la version du noyau légal
    journal(mesure, user, "Mesure en cours",
            f"Du {mesure.date_debut:%d/%m/%Y} au {mesure.date_fin_prevue:%d/%m/%Y}. Durée maximale : {regle.valeur} mois "
            f"({regle.article}), règles légales version {normes.VERSION_NOYAU}.")
    ancienne = mesure.precedente
    if ancienne and ancienne.statut == EN_COURS:
        dernier = accueil_principal_ouvert(ancienne)
        terminer(ancienne, user, max(ancienne.date_debut, mesure.date_debut - relativedelta(days=1)), 'RENOUVELLEMENT')
        if dernier and not mesure.accueils.exists():
            LieuAccueil.objects.create(
                mesure=mesure, type_lieu=dernier.type_lieu, designation=dernier.designation,
                code_postal=dernier.code_postal, ville=dernier.ville, date_debut=mesure.date_debut,
                date_avis_departement=dernier.date_avis_departement, assistant=dernier.assistant, saisi_par=user)


@transaction.atomic
def ajouter_accueil(mesure, user, accueil):
    """Nouveau lieu d'accueil : le lieu principal encore ouvert s'arrête la veille.

    Un accueil relais s'ajoute au lieu principal, qui continue. Un ancien lieu (avec une date de départ) se saisit aussi
    après coup."""
    accueil.mesure, accueil.saisi_par = mesure, user
    if accueil.type_lieu != 'ACCUEIL_RELAIS':
        ouvert = accueil_principal_ouvert(mesure)
        if ouvert and accueil.date_debut > ouvert.date_debut:
            ouvert.date_fin = accueil.date_debut - relativedelta(days=1)
            ouvert.save(update_fields=['date_fin'])
        elif ouvert and not (accueil.date_fin and accueil.date_fin <= ouvert.date_debut):
            raise MesureError(f"L'enfant est à « {ouvert.designation} » depuis le {ouvert.date_debut:%d/%m/%Y} : indiquez "
                              "une arrivée postérieure ou, pour un ancien lieu, sa date de départ.")
    accueil.save()
    journal(mesure, user, f"Lieu d'accueil : {accueil}", f"À partir du {accueil.date_debut:%d/%m/%Y}")
    return accueil


def accueil_principal_ouvert(mesure):
    return mesure.accueils.filter(date_fin__isnull=True).exclude(type_lieu='ACCUEIL_RELAIS').first()


# ---------------------------------------------------------------------- messages
def prevenir_referent(mesure, expediteur):
    """Message CID au référent qui vient d'être désigné (jamais à soi-même)."""
    from protection_enfance.services.ip_circuit import _envoyer
    r = mesure.referent
    if r is None or not r.is_active or r.pk == expediteur.pk:
        return
    _envoyer(expediteur, r, mesure, f"Vous êtes référent de la mesure {mesure.numero}",
             f"{mesure.get_type_mesure_display()} pour {mesure.enfant.prenom} {mesure.enfant.nom.upper()}.\n"
             "Retrouvez-la dans Accompagnement → Aide sociale à l'enfance.\n\nMessage automatique de CID.")
    journal(mesure, expediteur, f"Référent désigné : {r.get_full_name() or r.username}")
