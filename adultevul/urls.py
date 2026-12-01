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
