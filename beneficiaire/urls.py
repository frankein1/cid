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

"""
URLs pour l'application bénéficiaire
Fichier : beneficiaire/urls.py
AMELIORE : Ajout URLs sortie et décès
"""

from django.urls import path
from . import views, views_rgpd

from . import views_annuaire, views_budget, views_journal, views_stats  # noqa: E402

from django.views.generic import RedirectView

app_name = 'beneficiaire'

urlpatterns = [
    # Liste et recherche
    path('', RedirectView.as_view(pattern_name='beneficiaire:annuaire', permanent=True)),   # ancienne liste : annuaire

    # Archivage RGPD (avant les routes <code_interne>/)
    path('rgpd/archivage/', views_rgpd.rgpd_archivage, name='rgpd_archivage'),
    path('rgpd/archiver/', views_rgpd.rgpd_archiver, name='rgpd_archiver'),
    path('rgpd/effacement/', views_rgpd.rgpd_effacement, name='rgpd_effacement'),
    path('rgpd/dossier/<str:code_interne>/', views_rgpd.rgpd_dossier, name='rgpd_dossier'),
    
    # CRUD Bénéficiaire
    path('ajouter/', views.ajouter_beneficiaire, name='ajouter_beneficiaire'),
    path('annuaire/', views_annuaire.annuaire_usagers, name='annuaire'),
    path('statistiques/accompagnement/', views_stats.statistiques_accompagnement, name='statistiques_accompagnement'),
    path('journal/mes-suites/', views_journal.mes_suites, name='mes_suites'),
    path('journal/mes-notes/', views_journal.mes_notes, name='mes_notes'),
    path('journal/note/<int:pk>/transmission/', views_journal.note_transmission, name='note_transmission'),
    path('journal/note/<int:pk>/supprimer/', views_journal.note_supprimer, name='note_supprimer'),
    path('journal/entretien/<int:pk>/suite-faite/', views_journal.suite_faite, name='entretien_suite_faite'),
    path('<str:code_interne>/journal/', views_journal.journal, name='journal'),
    path('<str:code_interne>/journal/note/', views_journal.note_nouvelle, name='note_nouvelle'),
    path('<str:code_interne>/journal/entretien/', views_journal.entretien_form, name='entretien_nouveau'),
    path('<str:code_interne>/journal/entretien/<int:pk>/', views_journal.entretien_form, name='entretien_modifier'),
    path('<str:code_interne>/budget/', views_budget.budget_foyer, name='budget_foyer'),
    path('<str:code_interne>/budget/nouveau/', views_budget.budget_foyer_form, name='budget_foyer_nouveau'),
    path('<str:code_interne>/budget/<int:pk>/modifier/', views_budget.budget_foyer_form, name='budget_foyer_modifier'),
    path('<str:code_interne>/', views.detail_beneficiaire, name='detail_beneficiaire'),
    path('<str:code_interne>/modifier/', views.modifier_beneficiaire, name='modifier_beneficiaire'),
    
    # Ayant droit
    #path('<str:code_interne>/ayant-droit/ajouter/', views.ajouter_ayant_droit, name='ajouter_ayant_droit'),
    path('<str:code_interne>/lien/ajouter/', views.ajouter_lien_beneficiaire, name='ajouter_lien_beneficiaire'),
    
    # NOUVEAU : Gestion sortie et décès
    path('<str:code_interne>/sortir/', views.sortir_beneficiaire, name='sortir_beneficiaire'),
    path('<str:code_interne>/transferer/', views.transferer_beneficiaire, name='transferer_beneficiaire'),
    path('<str:code_interne>/deces/', views.declarer_deces, name='declarer_deces'),
    path('<str:code_interne>/reactiver/', views.reactiver_beneficiaire, name='reactiver_beneficiaire'),
    path('<str:code_interne>/supprimer/', views.supprimer_beneficiaire, name='supprimer_beneficiaire'),
    
    # AJAX
    path('ajax/load-referents/', views.load_referents, name='load_referents'),
]
