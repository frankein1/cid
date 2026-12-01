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

# adultevul/urls.py
from django.urls import path

from . import views

app_name = "adultevul"
urlpatterns = [
    path("", views.liste, name="liste"),
    path("recueillir/", views.creer, name="creer"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/qualifier/", views.qualifier_view, name="qualifier"),
    path("<int:pk>/cellule/", views.cellule, name="cellule"),
    path("<int:pk>/soumettre/", views.soumettre, name="soumettre"),
    path("<int:pk>/viser/", views.viser, name="viser"),
    path("<int:pk>/renvoyer/", views.renvoyer, name="renvoyer"),
    path("<int:pk>/decider/", views.decider_view, name="decider"),
    path("<int:pk>/cloturer/", views.cloturer_view, name="cloturer"),
    path("<int:pk>/protection/", views.protection, name="protection"),
    path("<int:pk>/masp/", views.masp, name="masp"),
    path("<int:pk>/fiche/", views.fiche, name="fiche"),
    path("<int:pk>/fiche/<str:tribunal>.pdf", views.fiche_parquet_pdf, name="fiche_parquet_pdf"),
    path("<int:pk>/annexe/<str:numero>.pdf", views.annexe_pdf, name="annexe_pdf"),
]
