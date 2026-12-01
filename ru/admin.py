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
# ru/admin.py
from django.contrib import admin

from .models import DemandeRelationUsager, FicheRetourSAS, HistoriqueRU, RelanceRU


class RelanceInline(admin.TabularInline):
    model = RelanceRU
    extra = 0
    readonly_fields = ("date_relance", "commentaire", "effectuee_par", "transmission_direction")


class HistoriqueInline(admin.TabularInline):
    model = HistoriqueRU
    extra = 0
    can_delete = False
    readonly_fields = ("action", "detail", "acteur", "date_action")


class FicheRetourSASInline(admin.StackedInline):
    model = FicheRetourSAS
    extra = 0
    max_num = 1
    readonly_fields = ("date_transmission", "transmis_par")


@admin.register(DemandeRelationUsager)
class DemandeRelationUsagerAdmin(admin.ModelAdmin):
    list_display = ("reference", "nom_usager", "objet", "mds", "priorite", "statut", "date_reception")
    list_filter = ("statut", "priorite", "circuit", "mds")
    search_fields = ("nom_usager", "prenom_usager", "objet", "reference_externe")
    readonly_fields = ("cree_par", "modifie_par", "created_at", "updated_at", "date_escalade_direction")
    inlines = (FicheRetourSASInline, RelanceInline, HistoriqueInline)
