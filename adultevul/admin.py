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
