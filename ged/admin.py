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

# ged/admin.py
from django.contrib import admin
from .models import (
    DocumentGED,
    DocumentType,
    HistoriqueDocument,
    PartageDocument,
    DocumentVersion,
    FichierAEffacer,
)

@admin.register(DocumentType)
class DocumentTypeAdmin(admin.ModelAdmin):
    list_display = ('code', 'nom', 'categorie', 'actif', 'est_sensible')
    list_filter = ('categorie', 'actif', 'est_sensible')
    search_fields = ('code', 'nom')


class DocumentVersionInline(admin.TabularInline):
    model = DocumentVersion
    extra = 0
    can_delete = False
    readonly_fields = (
        'numero',
        'seaweedfs_id',
        'extension',
        'taille_octets',
        'hash_md5',
        'cree_par',
        'date_creation',
    )
    ordering = ('-numero',)


@admin.register(DocumentGED)
class DocumentGEDAdmin(admin.ModelAdmin):
    list_display = (
        'titre',
        'get_categorie',
        'statut',
        'uploaded_by',
        'date_creation',
    )
    list_filter = ('statut', 'confidentialite', 'type_document__categorie')
    search_fields = ('titre', 'hash_md5', 'seaweedfs_id')
    readonly_fields = ('hash_md5', 'taille_octets', 'extension', 'date_creation')
    inlines = [DocumentVersionInline]

    def get_categorie(self, obj):
        return obj.type_document.get_categorie_display()
    get_categorie.short_description = "Catégorie"


@admin.register(DocumentVersion)
class DocumentVersionAdmin(admin.ModelAdmin):
    list_display = (
        'document',
        'numero',
        'extension',
        'taille_octets',
        'cree_par',
        'date_creation',
    )
    readonly_fields = list_display
    ordering = ('-date_creation',)


@admin.register(HistoriqueDocument)
class HistoriqueDocumentAdmin(admin.ModelAdmin):
    list_display = ('date_action', 'action', 'utilisateur', 'document_titre_archive')
    readonly_fields = list_display


@admin.register(PartageDocument)
class PartageDocumentAdmin(admin.ModelAdmin):
    list_display = ('document', 'email_destinataire', 'date_expiration', 'utilise')


@admin.register(FichierAEffacer)
class FichierAEffacerAdmin(admin.ModelAdmin):
    """Lecture seule : la liste se vide d'elle-même (entretien_ged)."""
    list_display = ('fid', 'demande_le', 'essais')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
