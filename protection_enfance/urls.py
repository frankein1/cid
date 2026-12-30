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

# protection_enfance/urls.py
from django.urls import path

from protection_enfance.views import v_dossiers, v_evaluation, v_ip, v_mesure, v_pief, v_regles, v_stats

app_name = 'protection_enfance'

urlpatterns = [
    # IP : liste, saisie CRIP, fiche
    path('ip/', v_ip.ip_liste, name='ip_liste'),
    path('ip/nouvelle/', v_ip.ip_saisie, name='ip_creation'),
    path('ip/statistiques/', v_stats.statistiques_ip, name='statistiques_ip'),
    path('ip/<str:ip_id>/', v_ip.ip_detail, name='ip_detail'),
    path('ip/<str:ip_id>/modifier/', v_ip.ip_saisie, name='ip_modifier'),
    path('ip/<str:ip_id>/famille/', v_ip.ip_famille, name='ip_famille'),
    path('ip/<str:ip_id>/transmettre/', v_ip.ip_transmettre, name='ip_transmettre'),
    path('ip/<str:ip_id>/binome/', v_ip.ip_binome, name='ip_binome'),
    path('ip/<str:ip_id>/piece/', v_ip.ip_piece, name='ip_piece'),

    # Évaluation
    path('ip/<str:ip_id>/demarche/', v_evaluation.action_ajouter, name='action_ajouter'),
    path('demarche/<int:action_id>/suivi/', v_evaluation.action_suivi, name='action_suivi'),
    path('ip/<str:ip_id>/audition/', v_evaluation.audition_programmer, name='audition_programmer'),
    path('audition/<int:action_id>/presences/', v_evaluation.audition_presences, name='audition_presences'),
    path('audition/<int:action_id>/relance/', v_evaluation.audition_relance, name='audition_relance'),
    path('demarche/<int:action_id>/courrier.pdf', v_evaluation.courrier_pdf, name='courrier_pdf'),
    path('ip/<str:ip_id>/rapport/', v_evaluation.rapport, name='rapport'),
    path('ip/<str:ip_id>/rapport/viser/', v_evaluation.rapport_viser, name='rapport_viser'),
    path('ip/<str:ip_id>/rapport/renvoyer/', v_evaluation.rapport_renvoyer, name='rapport_renvoyer'),
    path('ip/<str:ip_id>/rapport.pdf', v_evaluation.rapport_pdf, name='rapport_pdf'),

    # Saisine du procureur
    path('ip/<str:ip_id>/saisine/', v_evaluation.saisine_proposer, name='saisine_proposer'),
    path('saisine/<int:saisine_id>/cadre/', v_evaluation.saisine_cadre, name='saisine_cadre'),
    path('saisine/<int:saisine_id>/effectuee/', v_evaluation.saisine_effectuee, name='saisine_effectuee'),
    path('saisine/<int:saisine_id>/courrier.pdf', v_evaluation.saisine_pdf, name='saisine_pdf'),

    # Inspecteur enfance famille
    path('ip/<str:ip_id>/avis/', v_pief.avis_rapport, name='avis_rapport'),
    path('saisine/<int:saisine_id>/inspecteur/', v_pief.saisine_pief, name='saisine_pief'),

    # Mesures de protection (AED, AEMO, TISF, accueils et placements)
    path('ip/<str:ip_id>/mesures/', v_mesure.ip_ouvrir_mesures, name='ip_ouvrir_mesures'),
    path('ase/', v_dossiers.ase, name='ase'),
    path('regles/', v_regles.regles, name='regles'),
    path('dossiers/<slug:genre>/', v_dossiers.dossier_liste, name='dossier_liste'),
    path('dossiers/<slug:genre>/nouveau/', v_dossiers.dossier_saisie, name='dossier_creer'),
    path('dossiers/<slug:genre>/<str:numero>/', v_dossiers.dossier_detail, name='dossier_detail'),
    path('dossiers/<slug:genre>/<str:numero>/modifier/', v_dossiers.dossier_saisie, name='dossier_modifier'),
    path('dossiers/<slug:genre>/<str:numero>/decision/', v_dossiers.dossier_decision, name='dossier_decision'),
    path('dossiers/<slug:genre>/<str:numero>/etape/', v_dossiers.dossier_etape, name='dossier_etape'),
    path('mesures/', v_mesure.mesure_liste, name='mesure_liste'),
    path('mesures/nouvelle/', v_mesure.mesure_saisie, name='mesure_creer'),
    path('mesures/accueil/<int:pk>/avis/', v_mesure.accueil_avis, name='accueil_avis'),
    path('mesures/<str:numero>/', v_mesure.mesure_detail, name='mesure_detail'),
    path('mesures/<str:numero>/modifier/', v_mesure.mesure_saisie, name='mesure_modifier'),
    path('mesures/<str:numero>/accueil/', v_mesure.mesure_accueil, name='mesure_accueil'),
    path('mesures/<str:numero>/suivi/', v_mesure.mesure_suivi, name='mesure_suivi'),
    path('mesures/<str:numero>/terminer/', v_mesure.mesure_terminer, name='mesure_terminer'),
    path('mesures/<str:numero>/renouveler/', v_mesure.mesure_renouveler, name='mesure_renouveler'),
]
