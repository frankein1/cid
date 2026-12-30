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

from protection_enfance.models.m_mesure import (A_COMPLETER, AED, AEMO, EN_COURS, ENTOURAGE, JEUNE_MAJEUR, PLACEMENT,
                                                PPE, RAPPORT, TERMINEE, TISF, HistoriqueMesure, LieuAccueil,
                                                MesureProtection)
from protection_enfance.models.m_parametres import ParametresEnfance

# Suite décidée par l'inspecteur → mesures que l'on peut ouvrir depuis l'IP
TYPES_PAR_DECISION = {'AED': (AED, TISF), 'SAISINE_PROCUREUR': (AEMO, PLACEMENT)}

AGE_FIN_JEUNE_MAJEUR = 21       # art. L. 222-5 du CASF : majeurs de moins de vingt et un ans, mineurs émancipés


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
def duree_max_mois(type_mesure, enfant, date_decision, p=None):
    p = p or ParametresEnfance.courant()
    if type_mesure == PLACEMENT:
        age = age_a(enfant, date_decision)
        if p.loi_2026(date_decision) and age is not None and age < p.age_placement_jeune:
            return p.duree_placement_jeune_mois
        return p.duree_judiciaire_mois
    return p.duree_judiciaire_mois if type_mesure == AEMO else p.duree_administrative_mois


def duree_proposee_mois(type_mesure, enfant, date_decision, p=None):
    p = p or ParametresEnfance.courant()
    plafond = duree_max_mois(type_mesure, enfant, date_decision, p)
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


def echeances(mesure, aujourd_hui=None, p=None):
    """Échéances d'une mesure en cours, de la plus proche à la plus lointaine."""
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
        dues.append(("Projet pour l'enfant", origine + relativedelta(months=p.delai_ppe_mois)))
    if mesure.type_mesure not in (TISF, JEUNE_MAJEUR):
        base = _derniere(mesures, RAPPORT) or origine
        seuil = p.age_placement_jeune if p.loi_2026(aujourd_hui) else p.age_rapport_jeune
        age = age_a(mesure.enfant, base)
        mois = p.rapport_jeune_mois if age is not None and age < seuil else p.rapport_mois
        dues.append(("Rapport de situation", base + relativedelta(months=mois)))
    if (mesure.type_mesure == PLACEMENT and mesure.en_urgence and p.loi_2026(mesure.date_decision)
            and _derniere([mesure], ENTOURAGE) is None):
        dues.append(("Évaluation de l'entourage",
                     mesure.date_decision + relativedelta(months=p.delai_entourage_mois)))
    res = []
    for libelle, jour in dues:
        jours = (jour - aujourd_hui).days
        res.append(Echeance(libelle, jour, jours,
                            'retard' if jours < 0 else 'proche' if jours <= p.alerte_jours else 'ok'))
    return sorted(res, key=lambda e: e.date)


# ---------------------------------------------------------------------- points d'attention
def attentions(mesure, p=None):
    """Phrases d'alerte sur la mesure : jamais bloquantes."""
    p = p or ParametresEnfance.courant()
    res = []
    if mesure.statut == TERMINEE:
        return res
    loi = p.loi_2026(mesure.date_decision)
    if mesure.date_debut and mesure.date_fin_prevue:
        maxi = duree_max_mois(mesure.type_mesure, mesure.enfant, mesure.date_decision, p)
        if mesure.date_fin_prevue > fin_apres(mesure.date_debut, maxi):
            res.append(f"La durée dépasse {maxi} mois, le maximum prévu pour cette mesure.")
    if mesure.type_mesure == PLACEMENT and loi and mesure.precedente_id and not mesure.motivation_renouvellement.strip():
        res.append("Le renouvellement d'un placement doit être spécialement motivé : indiquez le motif retenu par le juge.")
    if not mesure.judiciaire and mesure.statut == EN_COURS and not mesure.accord_parents:
        res.append("Indiquez qui a donné son accord écrit à cette mesure administrative.")
    if mesure.accord_parents == 'UN_SUR_DEUX':
        if not loi:
            res.append("L'accord d'un seul des deux parents n'est prévu que par la loi votée en décembre 2026, qui ne "
                       "s'applique pas à cette décision.")
        elif not mesure.date_information_parent:
            res.append("L'autre titulaire de l'autorité parentale peut s'opposer : indiquez quand il a été informé.")
    if mesure.type_mesure != JEUNE_MAJEUR and mesure.date_fin_prevue and mesure.enfant.date_naissance:
        majorite = mesure.enfant.date_naissance + relativedelta(years=18)
        if mesure.date_fin_prevue > majorite:
            res.append(f"L'enfant sera majeur le {majorite:%d/%m/%Y}, avant la fin prévue de la mesure.")
    if mesure.type_mesure == JEUNE_MAJEUR and mesure.enfant.date_naissance:
        if mesure.date_debut and age_a(mesure.enfant, mesure.date_debut) < 18:
            res.append("Le jeune est mineur au début de la mesure : elle n'est possible que s'il est émancipé.")
        limite = mesure.enfant.date_naissance + relativedelta(years=AGE_FIN_JEUNE_MAJEUR)
        if mesure.date_fin_prevue and mesure.date_fin_prevue >= limite:
            res.append(f"Le jeune aura {AGE_FIN_JEUNE_MAJEUR} ans le {limite:%d/%m/%Y}, avant la fin prévue de la mesure.")
    if mesure.avec_accueil and mesure.statut == EN_COURS and not any(
            a.date_fin is None or a.date_fin >= timezone.localdate() for a in mesure.accueils.all()):
        res.append("Aucun lieu d'accueil en cours n'est indiqué.")
    for a in mesure.accueils.all():
        if not a.hors_departement or not p.loi_2026(a.date_debut) or a.date_fin:
            continue
        if not a.date_avis_departement:
            res.append(f"{a.designation} est hors du département : prévenez le Département d'accueil "
                       f"({p.preavis_departement_mois} mois avant l'arrivée, ou sans délai en urgence).")
        elif not mesure.en_urgence and a.date_avis_departement > a.date_debut - relativedelta(
                months=p.preavis_departement_mois):
            res.append(f"{a.designation} : le Département d'accueil a été prévenu moins de "
                       f"{p.preavis_departement_mois} mois avant l'arrivée.")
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
    journal(mesure, user, "Mesure en cours", f"Du {mesure.date_debut:%d/%m/%Y} au {mesure.date_fin_prevue:%d/%m/%Y}")
    ancienne = mesure.precedente
    if ancienne and ancienne.statut == EN_COURS:
        dernier = accueil_principal_ouvert(ancienne)
        terminer(ancienne, user, max(ancienne.date_debut, mesure.date_debut - relativedelta(days=1)), 'RENOUVELLEMENT')
        if dernier and not mesure.accueils.exists():
            LieuAccueil.objects.create(
                mesure=mesure, type_lieu=dernier.type_lieu, designation=dernier.designation,
                code_postal=dernier.code_postal, ville=dernier.ville, date_debut=mesure.date_debut,
                date_avis_departement=dernier.date_avis_departement, saisi_par=user)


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
             "Retrouvez-la dans Accompagnement → Mesures de protection.\n\nMessage automatique de CID.")
    journal(mesure, expediteur, f"Référent désigné : {r.get_full_name() or r.username}")
