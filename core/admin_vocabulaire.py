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


# core/admin_vocabulaire.py
"""Administration → Vocabulaire du Département : MDS ou CMS, UAGAF ou service financier… (une seule fiche)."""

from django.contrib import admin
from django.shortcuts import redirect
from django.urls import reverse

from core.models import VocabulaireTerritoire


@admin.register(VocabulaireTerritoire)
class VocabulaireTerritoireAdmin(admin.ModelAdmin):
    readonly_fields = ["date_maj"]
    fieldsets = [
        ("Structures de proximité", {"fields": ["structure", "structure_long", "structure_feminin"]}),
        ("Services", {"fields": [("controle", "controle_feminin"), ("payeur", "payeur_feminin"),
                                 ("service_logement", "service_logement_feminin")]}),
        ("Collectivité", {"fields": [("collectivite", "collectivite_feminin"), ("decideur", "decideur_feminin")]}),
        ("Règlement", {"fields": ["reglement", "date_maj"]}),
    ]

    def has_add_permission(self, request):
        return not VocabulaireTerritoire.objects.exists() and super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        # une seule fiche : on ouvre directement sa page (créée avec les valeurs par défaut si besoin)
        fiche, _ = VocabulaireTerritoire.objects.get_or_create(pk=1)
        return redirect(reverse("admin:core_vocabulaireterritoire_change", args=[fiche.pk]))
