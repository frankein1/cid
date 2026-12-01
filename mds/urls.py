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

# mds/urls.py
from django.urls import path
from .views import base_views, user_views, reception_views, api_views, salle_views 

app_name = 'mds'

urlpatterns = [
    # BASE / MDS
    path('', base_views.liste_mds, name='liste_mds'),
    path('creer/', base_views.creer_mds, name='creer_mds'),
    path('<int:mds_id>/', base_views.detail_mds, name='detail_mds'),
    path('<int:mds_id>/modifier/', base_views.modifier_mds, name='modifier_mds'),
    path('<int:mds_id>/statistiques/', base_views.statistiques_mds, name='statistiques_mds'),
    
    # UTILISATEURS
    path('<int:mds_id>/utilisateurs/', user_views.gestion_utilisateurs_mds, name='gestion_utilisateurs_mds'),
    path('<int:mds_id>/utilisateurs/ajouter/', user_views.ajouter_utilisateur_mds, name='ajouter_utilisateur_mds'),
    path('<int:mds_id>/utilisateurs/<int:user_id>/modifier/', user_views.modifier_profil_utilisateur, name='modifier_profil_utilisateur'),
    path('<int:mds_id>/utilisateurs/<int:user_id>/supprimer/', user_views.supprimer_utilisateur_mds, name='supprimer_utilisateur_mds'),
    
    # RÉCEPTION
    path('mes-demi-journees/', reception_views.mes_demi_journees, name='mes_demi_journees'),
    path('gestion-demi-journees/', reception_views.mes_demi_journees, name='gestion_demi_journees'),
    path('toggle-demi-journee/', reception_views.toggle_demi_journee, name='toggle_demi_journee'),
    path('update-demi-journee-lieu/', reception_views.update_demi_journee_lieu, name='update_demi_journee_lieu'),
    
    # SALLES
    path('<int:mds_id>/salles/', salle_views.gestion_salles_mds, name='gestion_salles_mds'),
    path('<int:mds_id>/salles/creer/', salle_views.creer_salle_mds, name='creer_salle_mds'),
    path('<int:mds_id>/salles/<int:salle_id>/modifier/', salle_views.modifier_salle_mds, name='modifier_salle_mds'),
    path('<int:mds_id>/salles/<int:salle_id>/supprimer/', salle_views.supprimer_salle_mds, name='supprimer_salle_mds'),
    
    # API JSON
    path('ajax/ville-par-cp/', api_views.ajax_get_ville_from_cp, name='get_ville_by_cp'),
    path('<int:mds_id>/utilisateurs/json/', api_views.get_utilisateurs_mds_json, name='get_utilisateurs_mds_json'),
    path('<int:mds_id>/salles/json/', api_views.get_salles_mds_json, name='get_salles_mds_json'),
]
