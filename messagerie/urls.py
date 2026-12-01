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
