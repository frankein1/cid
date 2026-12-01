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
from . import views

app_name = 'protection_enfance'

urlpatterns = [
    # Dashboards
    #path('dashboard/ase/', views.dashboard_ase, name='dashboard_ase'),
    #path('dashboard/crip/', views.dashboard_crip, name='dashboard_crip'),
    
    # Informations Préoccupantes
    path('ip/', views.ip_liste, name='ip_liste'),
    path('ip/creation/', views.ip_creation, name='ip_creation'),
    path('ip/<str:ip_id>/', views.ip_detail, name='ip_detail'),
    path('ip/<str:ip_id>/modifier/', views.ip_modifier, name='ip_modifier'),
    path('ip/<str:ip_id>/transmettre-parquet/', views.ip_transmettre_parquet, name='ip_transmettre_parquet'),
    path('ip/<str:ip_id>/assigner-referents/', views.ip_assigner_referents, name='ip_assigner_referents'),
    
    # Placements (à développer)
    #path('placements/', views.placements_liste, name='placements_liste'),
    #path('placements/<int:placement_id>/', views.placement_detail, name='placement_detail'),
]
