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
# protection_enfance/urls.py
from django.urls import path

from protection_enfance.views import v_evaluation, v_ip, v_pief, v_stats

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
]
