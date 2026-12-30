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

# protection_enfance/services/dossiers.py
"""Échéances, points d'attention et décisions des dossiers ASE (jeunes majeurs, assistants familiaux, adoption, pupilles)."""
from datetime import date

from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.utils import timezone

from protection_enfance import normes
from protection_enfance.models.m_dossiers import (AGREE, INSTRUCTION, REFUSE, RETIRE, AssistantFamilial,
                                                  CandidatureAdoption, DemandeJeuneMajeur, EtapeAssistant,
                                                  EtapeCandidature, EtapePupille, Pupille)
from protection_enfance.models.m_mesure import AVEC_ACCUEIL, JEUNE_MAJEUR, MesureProtection
from protection_enfance.models.m_parametres import ParametresEnfance
from protection_enfance.services.mesures import Echeance, MesureError, age_a, fin_apres


def mois(n):
    return relativedelta(months=n)


def v(code, jour=None):
    return normes.valeur(code, jour or timezone.localdate())


def _echeances(dues):
    aujourd_hui, alerte = timezone.localdate(), ParametresEnfance.courant().alerte_jours
    res = []
    for libelle, jour in dues:
        j = (jour - aujourd_hui).days
        res.append(Echeance(libelle, jour, j, 'retard' if j < 0 else 'proche' if j <= alerte else 'ok'))
    return sorted(res, key=lambda e: e.date)


def _derniere(dossier, *types):
    return max((e.date for e in dossier.etapes.all() if e.type_etape in types), default=None)


# ---------------------------------------------------------------------- jeunes majeurs
def analyse_jeune_majeur(d):
    """('DROIT' | 'FACULTATIF' | 'HORS', explication) : aide à la décision, le Département décide."""
    age = age_a(d.jeune, timezone.localdate())
    limite = v('AGE_FIN_JEUNE_MAJEUR')
    if age is None:
        return 'HORS', "Date de naissance inconnue : complétez le dossier du jeune."
    if age >= limite:
        return 'HORS', f"Le jeune a {limite} ans ou plus."
    if age < 18 and not d.emancipe:
        return 'HORS', "Le jeune est mineur et n'est pas émancipé."
    if not (d.ressources_insuffisantes and d.soutien_insuffisant):
        return 'FACULTATIF', "Précisez si les ressources et le soutien familial sont insuffisants : c'est la condition de la loi."
    if d.oqtf:
        return 'FACULTATIF', "L'obligation de quitter le territoire écarte le droit à la prise en charge."
    if d.ase_avant_majorite and age >= 18:
        return 'DROIT', "Confié à l'ASE avant sa majorité, sans ressources ni soutien suffisants : la prise en charge est un droit."
    return 'FACULTATIF', "Le Département peut accorder une prise en charge temporaire, sans y être obligé."


def attentions_jeune_majeur(d):
    if d.statut != 'INSTRUCTION':
        return []
    genre, texte = analyse_jeune_majeur(d)
    res = [] if genre == 'DROIT' else [texte]
    if not d.besoins:
        res.append("Indiquez les besoins à couvrir.")
    if not d.projet.strip():
        res.append("Le projet d'accès à l'autonomie n'est pas rédigé.")
    return res


@transaction.atomic
def decider_jeune_majeur(d, user, cd):
    d.statut, d.date_decision, d.motif_decision = cd['statut'], cd['date'], cd['motif']
    if d.statut == 'ACCORDEE':
        if analyse_jeune_majeur(d)[0] == 'HORS':
            raise MesureError(analyse_jeune_majeur(d)[1])
        from protection_enfance.services import mesures
        debut, duree = cd['date_debut'], cd['duree_mois']
        fin = min(fin_apres(debut, duree), d.jeune.date_naissance + relativedelta(years=v('AGE_FIN_JEUNE_MAJEUR'), days=-1))
        if fin < debut:
            raise MesureError("Le jeune aura déjà atteint l'âge limite au début de la mesure.")
        m = MesureProtection.objects.create(
            enfant=d.jeune, type_mesure=JEUNE_MAJEUR, mds=d.mds, referent=d.referent, date_decision=d.date_decision,
            decidee_par="Président du conseil départemental (délégation)", accord_parents='JEUNE', date_debut=debut,
            date_fin_prevue=fin, objectifs=d.projet, cree_par=user)
        mesures.journal(m, user, f"Mesure ouverte à la suite de la demande {d.numero}")
        mesures.activer(m, user)
        d.mesure = m
    d.save()


# ---------------------------------------------------------------------- assistants familiaux
def echeances_assistant(a):
    dues = []
    if a.statut == INSTRUCTION and a.date_dossier_complet:
        delai = v('AF_DECISION') + (v('AF_PROLONGATION') if a.instruction_prolongee else 0)
        dues.append(("Décision d'agrément", a.date_dossier_complet + mois(delai)))
    elif a.statut == AGREE and a.date_debut:
        if a.date_fin:
            dues.append(("Fin de l'agrément", a.date_fin))
            demande = _derniere(a, 'RENOUVELLEMENT')
            if not demande or demande < a.date_fin - mois(12):
                dues.append(("Demande de renouvellement", a.date_fin - mois(v('AF_RENOUVELLEMENT'))))
        rythme = v('AF_CONTROLE')
        if rythme:
            dues.append(("Contrôle périodique", max(a.date_debut, _derniere(a, 'CONTROLE') or a.date_debut) + mois(rythme)))
    elif a.statut == 'SUSPENDU' and a.date_decision:
        dues.append(("Fin de la suspension", a.date_decision + mois(v('AF_SUSPENSION'))))
    return _echeances(dues)


def attentions_assistant(a):
    res = []
    enfants = {x.mesure.enfant_id for x in a.accueils_en_cours()}
    if enfants and a.statut != AGREE:
        res.append(f"{len(enfants)} enfant(s) accueilli(s) alors que l'agrément n'est pas en cours.")
    if a.places and a.places_occupees() > a.places:
        res.append(f"{a.places_occupees()} enfants accueillis pour {a.places} place(s) agréée(s).")
    if enfants and not _derniere(a, 'STAGE', 'DIPLOME'):
        res.append("Le stage préparatoire, obligatoire avant le premier accueil, n'est pas noté.")
    if a.statut == INSTRUCTION and any(e.niveau == 'retard' for e in echeances_assistant(a)):
        res.append("Le délai de décision est dépassé : sans réponse, l'agrément est réputé acquis.")
    controle = _derniere(a, 'HONORABILITE')
    demande = _derniere(a, 'RENOUVELLEMENT')
    if (a.statut == INSTRUCTION and not controle) or (
            a.statut == AGREE and demande and demande > a.date_debut and (not controle or controle < demande - mois(6))):
        res.append("Attestation d'honorabilité de moins de six mois à vérifier, pour l'intéressé et les personnes de "
                   "treize ans et plus de son domicile.")
    if a.type_agrement == 'RELAIS' and not normes.loi_2026(timezone.localdate()):
        res.append("L'agrément limité aux accueils relais n'existe qu'avec la loi votée en décembre 2026.")
    return res


@transaction.atomic
def decider_assistant(a, user, cd):
    a.statut, a.date_decision = cd['statut'], cd['date']
    details = []
    if a.statut == AGREE:
        a.date_debut, a.sans_limite, a.places, a.derogation = (cd['date_debut'], cd['sans_limite'], cd['places'], cd['derogation'])
        a.date_fin = None if a.sans_limite else fin_apres(a.date_debut, v('AF_DUREE'))
        details.append(f"{a.places} place(s), " + (f"du {a.date_debut:%d/%m/%Y} au {a.date_fin:%d/%m/%Y}" if a.date_fin else
                                                  f"à partir du {a.date_debut:%d/%m/%Y}, sans limitation de durée"))
        if a.derogation:
            details.append(f"dérogation : {a.derogation}")
    a.save()
    _noter(EtapeAssistant, a, user, cd, details)


def _noter(modele, dossier, user, cd, details=()):
    morceaux = [dossier.get_statut_display(), *details, cd.get('motif') or '', f"Règles légales version {normes.VERSION_NOYAU}"]
    modele.objects.create(dossier=dossier, type_etape='DECISION', date=cd['date'], auteur=user,
                          commentaire=". ".join(m for m in morceaux if m))


# ---------------------------------------------------------------------- candidatures à l'adoption
def echeances_candidature(c):
    dues = []
    if c.statut == INSTRUCTION:
        if not c.date_information:
            dues.append(("Information des candidats", c.date_demande + mois(v('ADO_INFORMATION'))))
        if c.date_confirmation:
            dues.append(("Décision d'agrément", c.date_confirmation + mois(v('ADO_DECISION'))))
    elif c.statut == AGREE and c.date_decision:
        dues.append(("Fin de l'agrément", c.date_fin))
        confirmation = _derniere(c, 'CONFIRMATION')
        suivante = max(c.date_decision, confirmation or c.date_decision) + mois(v('ADO_CONFIRMATION'))
        if suivante < c.date_fin:
            dues.append(("Confirmation annuelle du projet", suivante))
        if not _derniere(c, 'ENTRETIEN'):
            dues.append(("Entretien de la deuxième année", c.date_decision + mois(v('ADO_ENTRETIEN'))))
    return _echeances(dues)


def attentions_candidature(c):
    res = []
    if c.statut not in (INSTRUCTION, AGREE):
        if c.statut in (REFUSE, RETIRE) and c.date_decision:
            res.append(f"Nouvelle demande possible à partir du {c.date_decision + mois(v('ADO_NOUVELLE_DEMANDE')):%d/%m/%Y}.")
        return res
    j = timezone.localdate()
    ages = [relativedelta(j, n).years for n in (c.date_naissance, c.date_naissance_2) if n]
    un_an = c.vie_commune_depuis and c.vie_commune_depuis + mois(v('ADO_VIE_COMMUNE')) <= j
    if min(ages) < v('ADO_AGE') and not (c.situation != 'SEUL' and un_an):
        res.append(f"Condition à vérifier : plus de {v('ADO_AGE')} ans, ou un an de vie commune pour un couple.")
    if min(ages) - c.age_min > v('ADO_ECART'):
        res.append(f"Plus de {v('ADO_ECART')} ans d'écart avec l'enfant le plus jeune du projet : de justes motifs sont nécessaires.")
    faites = {e.type_etape for e in c.etapes.all()}
    if c.statut == INSTRUCTION:
        manque = [t for code, t in (('PREPARATION', "préparation"), ('SOCIALE', "évaluation sociale"),
                                    ('PSYCHOLOGIQUE', "évaluation psychologique")) if code not in faites]
        if manque:
            res.append("À réaliser avant la commission : " + ", ".join(manque) + ".")
        if 'HONORABILITE' not in faites:
            res.append("Contrôle d'honorabilité à faire avant l'agrément : attestation de moins de six mois" + (
                ", aussi pour les personnes de plus de treize ans du domicile." if normes.loi_2026(j) else "."))
    elif (_derniere(c, 'HONORABILITE') or date.min) < j - mois(12):
        res.append("Nouvelle attestation d'honorabilité à présenter avec la confirmation annuelle du projet.")
    return res


@transaction.atomic
def decider_candidature(c, user, cd):
    if cd['statut'] == AGREE and cd['avis_commission'] != 'FAVORABLE':
        raise MesureError("L'agrément n'est délivré que sur avis favorable de la commission (avis conforme, art. L. 225-2 du CASF).")
    c.statut, c.date_decision = cd['statut'], cd['date']
    details = []
    if cd['avis_commission']:
        c.avis_commission, c.date_commission = cd['avis_commission'], cd['date_commission']
        details.append(f"Avis de la commission : {c.get_avis_commission_display().lower()}")
    elif c.statut in (REFUSE, RETIRE):
        details.append("Sans avis de la commission")
    if c.statut == AGREE:
        c.date_fin = fin_apres(c.date_decision, v('ADO_DUREE'))
    c.save()
    _noter(EtapeCandidature, c, user, cd, details)


def apres_etape_candidature(c, user, etape):
    """L'agrément prend fin à l'arrivée de l'enfant ; pour un pupille placé, il court jusqu'au jugement (R. 224-17)."""
    if etape.type_etape == 'ARRIVEE' and c.statut == AGREE and not c.pupilles.filter(statut='PLACE').exists():
        c.statut = 'CADUC'
        c.save()


# ---------------------------------------------------------------------- pupilles
def admission_possible(p):
    delai = 0 if p.cas in ('5', '6') else v('PUP_DELAI_PARENT') if p.cas == '3' else v('PUP_DELAI')
    return p.date_recueil + mois(delai) + relativedelta(days=1 if delai else 0)      # une fois le délai expiré


def fin_des_recours(p):
    notification = _derniere(p, 'NOTIFICATION')
    return notification + relativedelta(days=v('PUP_RECOURS')) if notification else None


def recours_en_cours(p):
    recours = _derniere(p, 'RECOURS')
    return bool(recours) and (_derniere(p, 'FIN_RECOURS') or date.min) < recours


def echeances_pupille(p):
    dues = []
    if p.statut == 'PROVISOIRE':
        dues.append(("Admission possible à partir du", admission_possible(p)))
        if p.cas in ('3', '4') and not _derniere(p, 'CONSEIL'):
            dues.append(("Premier conseil de famille", p.date_recueil + mois(v('PUP_CONSEIL_PREMIER'))))
    elif p.statut in ('ADMIS', 'PLACE'):
        conseil, fin_recours = _derniere(p, 'CONSEIL'), _derniere(p, 'FIN_RECOURS')
        depart = max(p.date_arrete, fin_recours or p.date_arrete)
        if not conseil or conseil < depart:
            dues.append(("Conseil de famille après l'admission" if depart == p.date_arrete else
                         "Conseil de famille après le recours", depart + mois(v('PUP_CONSEIL_PREMIER'))))
        else:
            dues.append(("Conseil de famille (une fois par an)", conseil + mois(v('PUP_CONSEIL'))))
        fin = fin_des_recours(p)
        if fin and fin >= timezone.localdate():
            dues.append(("Fin du délai de recours", fin))
    return _echeances(dues)


def attentions_pupille(p):
    res = []
    faites = {e.type_etape for e in p.etapes.all()}
    if p.statut == 'PROVISOIRE' and p.cas in ('1', '2'):
        res.append("Pendant deux mois, l'enfant peut être repris sans formalité par le parent qui l'a confié.")
    if p.statut == 'PROVISOIRE' and p.cas == '3':
        res.append("L'enfant peut être repris sans formalité : deux mois par le parent qui l'a confié, six mois par l'autre. "
                   "Le service doit rechercher les intentions de l'autre parent.")
    if p.statut == 'ADMIS':
        if 'NOTIFICATION' not in faites:
            res.append("Notifiez l'arrêté aux parents (sauf délaissement ou retrait de l'autorité parentale) et aux proches "
                       "qui ont manifesté un intérêt pour l'enfant.")
        fin = fin_des_recours(p)
        if fin and fin >= timezone.localdate():
            res.append(f"L'arrêté peut encore être contesté jusqu'au {fin:%d/%m/%Y} : attendre avant un placement est prudent.")
        if 'BILAN' not in faites:
            res.append("Le bilan médical, psychologique et social est à faire dans les meilleurs délais.")
        if not p.projet_vie.strip():
            res.append("Le projet de vie n'est pas défini.")
    if recours_en_cours(p) and p.statut in ('ADMIS', 'PLACE'):
        res.append("Un recours est en cours : aucun projet d'adoption ne peut être examiné avant la décision définitive.")
    age = age_a(p.enfant, timezone.localdate())
    if p.statut == 'PLACE' and age is not None and age >= v('PUP_CONSENTEMENT') and not faites & {'ACCORD_ENFANT', 'AVIS_ADHOC'}:
        res.append("L'enfant de plus de treize ans doit consentir à son adoption avant le jugement.")
    return res


@transaction.atomic
def decider_pupille(p, user, cd):
    statut, jour, details = cd['statut'], cd['date'], []
    faites = {e.type_etape for e in p.etapes.all()}
    if statut == 'ADMIS':
        if p.statut == 'PLACE':               # le placement n'aboutit pas : l'enfant reste pupille
            details.append("Fin du placement en vue d'adoption" + (f" ({p.candidature.numero})" if p.candidature else ""))
            p.candidature = p.date_placement = None
        elif jour < admission_possible(p):
            raise MesureError(f"L'admission n'est possible qu'à partir du {admission_possible(p):%d/%m/%Y}.")
        else:
            p.date_arrete = jour
    elif statut == 'PLACE':
        c = cd['candidature']
        if p.statut != 'ADMIS':
            raise MesureError("Seul un pupille admis peut être placé en vue d'adoption.")
        if cd.get('personne_accueillante'):          # L. 225-2 : la personne qui garde déjà l'enfant n'a pas besoin d'agrément
            c = None
        elif c is None or c.statut != AGREE:
            raise MesureError("Choisissez une candidature dont l'agrément est en cours.")
        if 'ACCORD_CONSEIL' not in faites:
            raise MesureError("Notez d'abord l'accord du conseil de famille.")
        if recours_en_cours(p):
            raise MesureError("Un recours contre l'admission est en cours : attendez la décision définitive (art. R. 224-18 du CASF).")
        p.candidature, p.date_placement = c, jour
        details.append(f"Candidature {c.numero}" if c else "Adoption par la personne à qui l'enfant est déjà confié")
    elif statut == 'ADOPTE':
        if p.statut != 'PLACE':
            raise MesureError("L'adoption suit un placement en vue d'adoption.")
        age = age_a(p.enfant, jour)
        if age is not None and age >= v('PUP_CONSENTEMENT') and not faites & {'ACCORD_ENFANT', 'AVIS_ADHOC'}:
            raise MesureError("L'enfant de plus de 13 ans consent à son adoption (art. 349 du Code civil) : notez son accord, ou "
                              "l'avis de l'administrateur ad hoc s'il ne peut pas consentir.")
        p.date_fin = jour
        if p.candidature and p.candidature.statut == AGREE and not p.candidature.pupilles.filter(statut='PLACE').exclude(pk=p.pk):
            p.candidature.statut = 'CADUC'
            p.candidature.save()
    elif statut == 'RESTITUE' and p.statut == 'PLACE':
        raise MesureError("Le placement en vue d'adoption met fin à toute restitution.")
    else:
        p.date_fin = jour
    p.statut = statut
    p.save()
    _noter(EtapePupille, p, user, cd, details)


# ---------------------------------------------------------------------- sorties de l'ASE
def sorties_a_revoir(mesures_qs):
    """Jeunes sortis majeurs ou émancipés d'un accueil : entretien à prévoir six mois après, jusqu'à 21 ans. [(mesure, échéance)]"""
    j = timezone.localdate()
    qs = mesures_qs.filter(statut='TERMINEE', type_mesure__in=AVEC_ACCUEIL, suivante__isnull=True,
                           date_fin_reelle__isnull=False,
                           enfant__date_naissance__gt=j - relativedelta(years=v('AGE_FIN_JEUNE_MAJEUR'))).select_related('enfant').prefetch_related('suivis')
    encore = set(MesureProtection.objects.filter(statut='EN_COURS', type_mesure__in=AVEC_ACCUEIL,
                                                enfant__in=qs.values('enfant')).values_list('enfant_id', flat=True))
    res, vus = [], set()
    for m in qs.order_by('-date_fin_reelle'):
        majeur = age_a(m.enfant, m.date_fin_reelle) >= 18 or m.type_mesure == JEUNE_MAJEUR      # ou mineur émancipé
        if m.enfant_id in encore or m.enfant_id in vus or not majeur:
            continue
        vus.add(m.enfant_id)
        if not any(s.type_suivi == 'ENT_SORTIE' for s in m.suivis.all()):
            res.append((m, _echeances([("Entretien après la sortie", m.date_fin_reelle + mois(v('JM_ENTRETIEN_SORTIE')))])[0]))
    return res


REGLES_METIER = {
    DemandeJeuneMajeur: (lambda d: [], attentions_jeune_majeur, decider_jeune_majeur),
    AssistantFamilial: (echeances_assistant, attentions_assistant, decider_assistant),
    CandidatureAdoption: (echeances_candidature, attentions_candidature, decider_candidature),
    Pupille: (echeances_pupille, attentions_pupille, decider_pupille),
}
