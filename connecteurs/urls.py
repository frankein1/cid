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

# connecteurs/urls.py
from django.urls import path

from . import views, views_invitations, views_rdv_insertion, views_rdvsp_synchro, views_simulation

app_name = 'connecteurs'

from . import views_droits, views_inclusion  # noqa: E402

urlpatterns = [
    path('inclusion/', views_inclusion.recherche, name='inclusion_recherche'),
    path('inclusion/<int:pk>/ajouter-annuaire/', views_inclusion.ajouter_annuaire, name='inclusion_ajouter'),
    path('inclusion/mise-a-jour/', views_inclusion.etat, name='inclusion_etat'),
    path('usager/<str:code_interne>/simulation-droits/', views_simulation.simuler_droits, name='simuler_droits'),
    path('usager/<str:code_interne>/situation/actualiser/', views.actualiser_situation,
         name='actualiser_situation'),
    path('usager/<str:code_interne>/situation/ecart/<int:pk>/regle/', views_droits.regler_ecart, name='regler_ecart'),
    path('usager/<str:code_interne>/situation/aides/', views_droits.relever_prestations, name='relever_prestations'),
    # Passerelle RDV Service Public (désactivée par défaut)
    path('rdv-service-public/', views.rdvsp_etat, name='rdvsp_etat'),
    path('rdv-service-public/connexion/', views.rdvsp_connexion, name='rdvsp_connexion'),
    path('rdv-service-public/retour/', views.rdvsp_retour, name='rdvsp_retour'),
    path('rdv-service-public/avis/', views_rdvsp_synchro.avis, name='rdvsp_avis'),
    path('rdv-service-public/synchroniser/', views_rdvsp_synchro.synchroniser, name='rdvsp_synchroniser'),
    path('rdv-service-public/declarer/', views_rdvsp_synchro.declarer, name='rdvsp_declarer'),
    path('invitations-rsa/', views_invitations.invitations_rsa, name='invitations_rsa'),
    path('invitations-rsa/<int:pk>/courrier.pdf', views_invitations.invitation_courrier, name='invitation_courrier'),
    path('usager/<str:code_interne>/reservation-en-ligne/', views_invitations.reservation_en_ligne,
         name='reservation_en_ligne'),
    path('usager/<str:code_interne>/rdv-service-public/', views.rdvsp_planifier, name='rdvsp_planifier'),
    # Passerelle rdv-insertion (désactivée par défaut)
    path('rdv-insertion/', views_rdv_insertion.etat, name='rdvi_etat'),
    path('rdv-insertion/avis/', views_rdv_insertion.avis, name='rdvi_avis'),
    path('rdv-insertion/tester/', views_rdv_insertion.tester, name='rdvi_tester'),
    path('rdv-insertion/<str:nature>/<int:pk>/rapprocher/', views_rdv_insertion.rapprocher, name='rdvi_rapprocher'),
    path('usager/<str:code_interne>/rdv-insertion/inviter/', views_rdv_insertion.inviter, name='rdvi_inviter'),
]
