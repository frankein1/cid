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

# messagerie/urls.py - AJOUTER LA ROUTE DE RECHERCHE
from django.urls import path
from . import views

app_name = 'messagerie'

urlpatterns = [
    path('', views.boite_reception, name='boite_reception'),
    path('envoyes/', views.messages_envoyes, name='messages_envoyes'),
    path('nouveau/', views.nouveau_message, name='nouveau_message'),
    path('nouveau/<int:beneficiaire_id>/', views.nouveau_message, name='nouveau_message_beneficiaire'),
    path('message/<int:message_id>/', views.voir_message, name='voir_message'),
    path('repondre/<int:message_id>/', views.repondre_message, name='repondre_message'),
    path('reponse-usager/<int:message_id>/', views.reponse_usager, name='reponse_usager'),
    path('decision-reaffectation/<int:message_id>/', views.decider_reaffectation, name='decider_reaffectation'),
    path('api/nb-non-lus/', views.nb_messages_non_lus, name='nb_non_lus'),
]
