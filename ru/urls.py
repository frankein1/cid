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

# ru/urls.py
from django.urls import path

from . import views

app_name = "ru"
urlpatterns = [
    path("", views.liste, name="liste"),
    path("creer/", views.creer, name="creer"),
    path("<int:pk>/formulaire.pdf", views.formulaire_pdf, name="formulaire_pdf"),
    path("<int:pk>/fiche-retour.pdf", views.fiche_retour_pdf, name="fiche_retour_pdf"),
    path("<int:pk>/courrier-rdv/<int:rang>.pdf", views.courrier_rdv_pdf, name="courrier_rdv_pdf"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/modifier/", views.modifier, name="modifier"),
    path("<int:pk>/transmettre-mds/", views.transmettre_mds, name="transmettre_mds"),
    path("<int:pk>/traitement/", views.traitement, name="traitement"),
    path("<int:pk>/fiche-retour/", views.fiche_retour, name="fiche_retour"),
    path("<int:pk>/action/", views.action, name="action"),
    path("<int:pk>/pieces/ajouter/", views.ajouter_piece, name="ajouter_piece"),
]
