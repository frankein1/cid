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

# AidFi/admin/a_afase.py

from django.contrib import admin
from AidFi.models.m_afase import (
    DemandeAFASE,
    EvaluationSocialeAFASE,
    BudgetAFASE,
    DecisionAFASE,
)
from AidFi.models.afase_documents import DocumentAFASE


# ---------------------------------------------------------------------------
# INLINE DOCUMENTS GED
# ---------------------------------------------------------------------------

class DocumentAFASEInline(admin.TabularInline):
    model = DocumentAFASE
    extra = 0
    autocomplete_fields = ["document"]
    fields = ("document", "type_document", "obligatoire")
    verbose_name = "Document associé"
    verbose_name_plural = "Documents associés (GED)"


# ---------------------------------------------------------------------------
# INLINE ÉVALUATION / BUDGET / DÉCISION
# ---------------------------------------------------------------------------

class EvaluationSocialeInline(admin.StackedInline):
    model = EvaluationSocialeAFASE
    extra = 0


class BudgetAFASEInline(admin.StackedInline):
    model = BudgetAFASE
    extra = 0
    readonly_fields = ("nb_personnes_foyer", "reste_a_vivre")


class DecisionAFASEInline(admin.StackedInline):
    model = DecisionAFASE
    extra = 0


# ---------------------------------------------------------------------------
# DEMANDE AFASE
# ---------------------------------------------------------------------------

@admin.register(DemandeAFASE)
class DemandeAFASEAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "beneficiaire",
        "statut",
        "montant_sollicite",
        "duree_demande",
        "date_creation",
    )

    list_filter = ("statut",)

    search_fields = (
        "beneficiaire__nom",
        "beneficiaire__prenom",
        "numero_dossier_ase",
    )

    ordering = ("-date_creation",)

    fieldsets = (
        ("Bénéficiaire", {
            "fields": ("beneficiaire", "numero_dossier_ase", "premiere_demande")
        }),
        ("Proposition AFASE", {
            "fields": ("avis_ts", "montant_sollicite", "duree_demande")
        }),
        ("Statut", {
            "fields": ("statut",)
        }),
    )

    readonly_fields = ("date_creation",)

    inlines = [
        EvaluationSocialeInline,
        BudgetAFASEInline,
        DecisionAFASEInline,
        DocumentAFASEInline,
    ]
