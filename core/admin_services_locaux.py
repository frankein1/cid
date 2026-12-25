# =============================================================================
# CID - Application web de gestion des dossiers sociaux numériques
# Copyright (c) 2026 Frederic Cotta & Eric Janoyer
# assistance technique : IA
# SPDX-License-identifier : AGPL-3.0-or-later
# ce programme est un logiciel libre tel que défini dans la licence AGPL et distribué dans l'espoir
# qu'il sera utile, mais sans aucune garantie. Il vous appartient donc de souscrire, si vous le souhaitez,
# un contrat de maintenance (auprès du prestataire de votre choix) afin d'en garantir l'installation
# et la disponibilité.
# =============================================================================

# core/admin_services_locaux.py
"""Administration → Services et prestataires locaux : plateformes d'écoute, foyers mère-enfants…"""

from django.contrib import admin

from core.models import ServiceLocal


@admin.register(ServiceLocal)
class ServiceLocalAdmin(admin.ModelAdmin):
    list_display = ('nom', 'usage', 'ordre', 'actif')
    list_editable = ('ordre', 'actif')
    list_filter = ('usage', 'actif')
    search_fields = ('nom',)

    def has_delete_permission(self, request, obj=None):
        return False   # un service déjà cité dans un dossier ne se supprime pas : on le désactive
