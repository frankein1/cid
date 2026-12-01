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
# logement/urls.py
from django.urls import path

from . import views

app_name = 'logement'
urlpatterns = [
    path('fsl/nouvelle/<str:code_interne>/', views.fsl_nouvelle, name='fsl_nouvelle'),
    path('fsl/<int:pk>/', views.fsl_detail, name='fsl_detail'),
    path('fsl/<int:pk>/modifier/', views.fsl_modifier, name='fsl_modifier'),
    path('fsl/<int:pk>/dossier.pdf', views.fsl_pdf, name='fsl_pdf'),
    path('fsl/<int:pk>/action/', views.fsl_action, name='fsl_action'),
    path('demande/<str:code_interne>/', views.logement_social, name='logement_social'),
    path('indigne/', views.indigne_liste, name='indigne_liste'),
    path('indigne/nouveau/', views.indigne_nouveau, name='indigne_nouveau'),
    path('indigne/statistiques/', views.indigne_stats_vue, name='indigne_stats'),
    path('indigne/<int:pk>/', views.indigne_detail, name='indigne_detail'),
    path('indigne/<int:pk>/modifier/', views.indigne_modifier, name='indigne_modifier'),
    path('indigne/<int:pk>/action/', views.indigne_action, name='indigne_action'),
    path('indigne/<int:pk>/note-vad.pdf', views.indigne_note_pdf, name='indigne_note_pdf'),
    path('dalo/<str:code_interne>/', views.dalo_formulaire, name='dalo_formulaire'),
    path('dalo/<str:code_interne>/cerfa.pdf', views.dalo_pdf, name='dalo_pdf'),
    path('copp/nouvelle/<str:code_interne>/', views.copp_nouvelle, name='copp_nouvelle'),
    path('copp/<int:pk>/', views.copp_detail, name='copp_detail'),
    path('copp/<int:pk>/modifier/', views.copp_modifier, name='copp_modifier'),
    path('copp/<int:pk>/fiche.pdf', views.copp_pdf, name='copp_pdf'),
    path('copp/<int:pk>/action/', views.copp_action, name='copp_action'),
    path('envoi/<str:nature>/<int:pk>/', views.envoi_dossier, name='envoi_dossier'),
    path('papier-economise/', views.papier_economise, name='papier_economise'),
    path('expulsions/', views.expulsion_liste, name='expulsion_liste'),
    path('expulsions/nouveau/', views.expulsion_nouveau, name='expulsion_nouveau'),
    path('expulsions/statistiques/', views.expulsion_stats, name='expulsion_stats'),
    path('expulsions/secteur/', views.expulsion_secteur, name='expulsion_secteur'),
    path('expulsions/<int:pk>/', views.expulsion_detail, name='expulsion_detail'),
    path('expulsions/<int:pk>/modifier/', views.expulsion_modifier, name='expulsion_modifier'),
    path('expulsions/<int:pk>/action/', views.expulsion_action, name='expulsion_action'),
    path('expulsions/<int:pk>/fiche.pdf', views.expulsion_pdf, name='expulsion_pdf'),
    path('expulsions/<int:pk>/convoquer/', views.expulsion_convoquer, name='expulsion_convoquer'),
    path('expulsions/convocation/<int:pk>/courrier.pdf', views.convocation_pdf, name='convocation_pdf'),
    path('expulsions/convocation/<int:pk>/noter/', views.convocation_noter, name='convocation_noter'),
    path('expulsions/<int:pk>/questionnaire/', views.questionnaire_preparer, name='questionnaire_preparer'),
    path('expulsions/<int:pk>/questionnaire.pdf', views.questionnaire_pdf, name='questionnaire_pdf'),
    path('expulsions/<int:pk>/questionnaire/recu/', views.questionnaire_recu, name='questionnaire_recu'),
    path('expulsions/<int:pk>/diagnostic/', views.diagnostic_nouveau, name='diagnostic_nouveau'),
    path('expulsions/diagnostic/<int:pk>/', views.diagnostic_detail, name='diagnostic_detail'),
    path('expulsions/diagnostic/<int:pk>/modifier/', views.diagnostic_modifier, name='diagnostic_modifier'),
    path('expulsions/diagnostic/<int:pk>/document.pdf', views.diagnostic_pdf, name='diagnostic_pdf'),
    path('expulsions/diagnostic/<int:pk>/action/', views.diagnostic_action, name='diagnostic_action'),
    path('expulsions/commissions/', views.commissions_liste, name='commissions_liste'),
    path('expulsions/commissions/nouvelle/', views.commission_form, name='commission_nouvelle'),
    path('expulsions/commissions/<int:pk>/', views.commission_detail, name='commission_detail'),
    path('expulsions/commissions/<int:pk>/modifier/', views.commission_form, name='commission_modifier'),
    path('expulsions/commissions/<int:pk>/ordre-du-jour.pdf', views.commission_odj, name='commission_odj'),
    path('expulsions/commissions/<int:pk>/inscrire/', views.commission_inscrire, name='commission_inscrire'),
    path('expulsions/commissions/<int:pk>/tenue/', views.commission_tenue, name='commission_tenue'),
    path('expulsions/passage/<int:pk>/', views.passage_detail, name='passage_detail'),
    path('expulsions/passage/<int:pk>/actualisation.pdf', views.passage_pdf, name='passage_pdf'),
    path('expulsions/passage/<int:pk>/action/', views.passage_action, name='passage_action'),
    path('hebergement/', views.hebergement_liste, name='hebergement_liste'),
    path('hebergement/statistiques/', views.hebergement_stats, name='hebergement_stats'),
    path('hebergement/nouveau/<str:code_interne>/', views.hebergement_nouveau, name='hebergement_nouveau'),
    path('hebergement/<int:pk>/', views.hebergement_detail, name='hebergement_detail'),
    path('hebergement/<int:pk>/action/', views.hebergement_action, name='hebergement_action'),
    path('hebergement/fiche/<int:pk>/', views.fiche_hebergement, name='fiche_hebergement'),
    path('hebergement/fiche/<int:pk>/fiche.pdf', views.fiche_hebergement_pdf, name='fiche_hebergement_pdf'),
    path('hebergement/fiche/<int:pk>/action/', views.fiche_hebergement_action, name='fiche_hebergement_action'),
    path('asell/nouvelle/<str:code_interne>/', views.asell_nouvelle, name='asell_nouvelle'),
    path('asell/<int:pk>/', views.asell_detail, name='asell_detail'),
    path('asell/<int:pk>/fiche.pdf', views.asell_pdf, name='asell_pdf'),
    path('asell/<int:pk>/action/', views.asell_action, name='asell_action'),
]
