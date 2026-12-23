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

# AidFi/services/plafonds_aides.py
"""
Repères du règlement pour les aides financières (AFASE, régie, secours aux adultes, CAP) : les règles saisies en
administration (PlafondAide) sont comparées à la demande et aux aides déjà accordées par le moteur commun
core/plafonds.py. CID prévient, le cadre décide. Les contrôles bloquants existants (secours, CAP) ne changent pas.
"""
from django.utils import timezone

from core.plafonds import montant, repere

from AidFi.models.m_afase import DecisionAFASE, DemandeAFASE
from AidFi.models.m_cap import DemandeCAP
from AidFi.models.m_referentiel import PlafondAide
from AidFi.models.m_regie import DemandeRegie
from AidFi.models.m_secours import DemandeSecoursAdulte

AIDES = {DemandeAFASE: PlafondAide.AFASE, DemandeRegie: PlafondAide.REGIE,
         DemandeSecoursAdulte: PlafondAide.SECOURS, DemandeCAP: PlafondAide.CAP}
NON_ACCORDEES = ('REFUSEE', 'ANNULEE')


def _situation(demande):
    """(montant, jour, code du motif AFASE) : ce qui est accordé si la décision est prise, sinon ce qui est demandé."""
    if isinstance(demande, DemandeAFASE):
        d = getattr(demande, 'decision', None)
        if d and d.type_decision == 'ACCORD':
            return montant(d.montant_accorde) * (d.duree_accordee or 1), timezone.localdate(d.date_decision), \
                d.code_decision
        return montant(demande.montant_sollicite) * (demande.duree_demande or 1), timezone.localdate(), \
            demande.motif_envisage
    if demande.date_decision and demande.montant_accorde is not None:
        return montant(demande.montant_accorde), timezone.localdate(demande.date_decision), ""
    return montant(demande.montant_sollicite), timezone.localdate(), ""


def _historique(demande):
    """Aides de même nature déjà accordées : [(date, montant, code du motif)]. AFASE : toute la famille ; sinon l'usager."""
    if isinstance(demande, DemandeAFASE):
        from AidFi.services.aide_decision import _famille
        decisions = (DecisionAFASE.objects.filter(type_decision='ACCORD',
                                                  demande__beneficiaire_id__in=_famille(demande.beneficiaire))
                     .exclude(demande_id=demande.pk).exclude(demande__statut='ANNULEE'))
        return [(timezone.localdate(d.date_decision), montant(d.montant_accorde) * (d.duree_accordee or 1),
                 d.code_decision) for d in decisions]
    passees = (type(demande).objects.filter(beneficiaire=demande.beneficiaire, date_decision__isnull=False,
                                            montant_accorde__isnull=False)
               .exclude(pk=demande.pk).exclude(statut__in=NON_ACCORDEES))
    return [(timezone.localdate(p.date_decision), montant(p.montant_accorde), "") for p in passees]


def reperes(demande):
    """Une ligne par règle concernée (vide sans règle saisie, ou si la demande est refusée ou annulée)."""
    if demande.statut in NON_ACCORDEES:
        return []
    regles = list(PlafondAide.objects.filter(aide=AIDES[type(demande)], actif=True).select_related('motif'))
    if not regles:
        return []
    somme, jour, code = _situation(demande)
    # une aide accordée après celle-ci ne compte pas quand on relit un dossier ancien
    passees = [p for p in _historique(demande) if p[0] <= jour]
    return [repere(r.regle(), somme, [(j, m) for j, m, c in passees if not r.motif or c == r.motif.code], jour)
            for r in regles if not r.motif or r.motif.code == code]


def alertes(demande):
    """Phrases à rappeler au cadre une fois son accord enregistré."""
    return [f"{r['libelle']} : {r['texte']}" for r in reperes(demande) if r['etat'] == 'alerte']


def prevenir(request, demande):
    from django.contrib import messages
    for texte in alertes(demande):
        messages.warning(request, f"Hors des repères du règlement. {texte}")
