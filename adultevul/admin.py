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

# adultevul/admin.py
from django.contrib import admin

from .models import CelluleEvaluation, HistoriqueAV, SituationAdulteVulnerable


class CelluleInline(admin.StackedInline):
    model = CelluleEvaluation
    extra = 0


class HistoriqueInline(admin.TabularInline):
    model = HistoriqueAV
    extra = 0
    readonly_fields = ('date', 'auteur', 'action', 'detail')


@admin.register(SituationAdulteVulnerable)
class SituationAdmin(admin.ModelAdmin):
    list_display = ('numero', 'personne_nom', 'mds', 'statut', 'date_reception')
    list_filter = ('statut', 'mds')
    search_fields = ('numero', 'personne_nom', 'personne_prenom')
    readonly_fields = ('numero', 'date_creation', 'date_modification')
    inlines = [CelluleInline, HistoriqueInline]
