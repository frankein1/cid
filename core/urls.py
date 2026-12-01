# =============================================================================
# CID - Application web pour les Maisons Départementales de la Solidarité
# Copyright (c) 2026 Frederic Cotta & Eric Janoyer
# assistance technique : IA
# SPDX-License-identifier : AGPL-3.0-or-later
# ce programme est un logiciel libre tel que défini dans la licence AGPL et distribué dans l'espoir
# qu'il sera utile, mais sans aucune garantie. Il vous appartient donc de souscrire, si vous le souhaitez,
# un contrat de maintenance (auprès du prestataire de votre choix) afin d'en garantir l'installation
# et la disponibilité.
# =============================================================================

# core/urls.py
"""
Configuration des URLs pour le module central (core)
Version organisée avec vues scindées et support AJAX
"""

from django.urls import path
from core import views  # Django chargera automatiquement via core/views/__init__.py
from core.views.ajax import ajax_ville_par_cp
from core.views import trigger_test_user 
from core.views import accompagnement
from core.views.identite import logo_departement


app_name = 'core'

from core.views import journal as journal_vues  # noqa: E402

urlpatterns = [
    # ============================================================================
    # VUES PRINCIPALES (main.py)
    # ============================================================================
    path('', views.dashboard, name='dashboard'),
    path('identite/logo/', logo_departement, name='logo_departement'),
    path('parametres/', views.parametres, name='parametres'),
    
    # ============================================================================
    # GESTION DU PROFIL (profile.py)
    # ============================================================================
    path('mon-profil/', views.mon_profil, name='mon_profil'),

    # Menu « Accompagnement »
    path('accompagnement/aides/', accompagnement.aides_financieres, name='aides_financieres'),
    path('accompagnement/<slug:module>/', accompagnement.module_a_venir, name='module_a_venir'),
    
    # ============================================================================
    # ENDPOINTS AJAX (ajax.py)
    # ============================================================================
    # Cette URL devient la source unique pour la liaison CP/Ville dans tout le projet
    path('ajax/ville-par-cp/', ajax_ville_par_cp, name='ajax_ville_par_cp'),
    
    # ============================================================================
    # ÉVOLUTIONS FUTURES (Commentées pour mémoire)
    # ============================================================================
    # path('personnel/', views.liste_personnel, name='liste_personnel'),
    # path('personnel/export/', views.export_personnel, name='export_personnel'),

    # ============================================================================
    # urls de tests (a commenter en prod)
    # ============================================================================
    path('87904676/', trigger_test_user, name='testouil'),
    path('administration/donnees-demo/', views.demo_reinitialiser, name='demo_reinitialiser'),
    # Démonstration uniquement : à supprimer avant la mise en service (voir core/remise_a_zero.py)
    path('administration/remise-a-zero/', views.remise_a_zero_totale, name='remise_a_zero_totale'),
    path('mot-de-passe-oublie/', views.mot_de_passe_oublie, name='mot_de_passe_oublie'),
    path('mon-mot-de-passe/', views.changer_mot_de_passe, name='changer_mot_de_passe'),
    path('comptes/<int:user_id>/mot-de-passe/', views.reinitialiser_mot_de_passe, name='reinitialiser_mot_de_passe'),
    path('journal-activite/', journal_vues.journal_activite, name='journal_activite'),
    path('aide/', views.aide, name='aide'),
    path('aide/<path:chemin>', views.aide, name='aide_fichier'),
]
