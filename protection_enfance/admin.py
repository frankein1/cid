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

# protection_enfance/admin.py
from django.contrib import admin

from .models import (ActionIP, AdulteIP, AssistantFamilial, CandidatureAdoption, DemandeJeuneMajeur, EnfantIP, HistoriqueAction, HistoriqueMesure, InformationPreoccupante,
                     LieuAccueil, MesureProtection, NumeroCounter, ParametresEnfance, Pupille, RapportIP, SaisineIP, SuiviMesure,
                     TypeDanger)


@admin.register(TypeDanger)
class TypeDangerAdmin(admin.ModelAdmin):
    """Liste des types de danger : à ajuster sans toucher au code (désactiver plutôt que supprimer)."""
    list_display = ['libelle', 'code', 'ordre', 'actif']
    list_editable = ['ordre', 'actif']
    prepopulated_fields = {'code': ('libelle',)}


class AdulteInline(admin.TabularInline):
    model = AdulteIP
    extra = 0
    raw_id_fields = ('beneficiaire',)
    fields = ('qualite', 'prenom', 'nom', 'ville', 'code_postal', 'autorite_parentale', 'heberge_enfants', 'convoque')


class EnfantInline(admin.TabularInline):
    model = EnfantIP
    extra = 0
    raw_id_fields = ('beneficiaire',)


@admin.register(InformationPreoccupante)
class InformationPreoccupanteAdmin(admin.ModelAdmin):
    list_display = ['numero', 'date_reception_crip', 'mds', 'statut', 'date_echeance']
    list_filter = ['statut', 'origine', 'mds']
    search_fields = ['numero', 'famille_libelle', 'famille__nom']
    date_hierarchy = 'date_reception_crip'
    raw_id_fields = ('famille',)
    inlines = [AdulteInline, EnfantInline]


@admin.register(HistoriqueAction)
class HistoriqueActionAdmin(admin.ModelAdmin):
    list_display = ['information', 'action', 'user', 'date']
    search_fields = ['information__numero', 'action']
    date_hierarchy = 'date'


@admin.register(ActionIP)
class ActionIPAdmin(admin.ModelAdmin):
    list_display = ['ip', 'type_action', 'date', 'resultat', 'auteur']
    list_filter = ['type_action', 'resultat']


admin.site.register(SaisineIP)
admin.site.register(RapportIP)
admin.site.register(NumeroCounter)


@admin.register(ParametresEnfance)
class ParametresEnfanceAdmin(admin.ModelAdmin):
    """Une seule fiche : les choix locaux, dans les limites de la loi (normes.py)."""
    fieldsets = [
        ("Choix du Département", {
            'description': "Les règles légales ne se modifient pas ici : elles sont affichées, avec leurs articles, dans "
                           "Accompagnement → Aide sociale à l'enfance → Règles légales.",
            'fields': ['duree_aed_mois', 'duree_tisf_mois', 'delai_ppe_mois', 'rapport_mois', 'alerte_jours']}),
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        from django.shortcuts import redirect
        return redirect('admin:protection_enfance_parametresenfance_change', ParametresEnfance.courant().pk)


class LieuAccueilInline(admin.TabularInline):
    model = LieuAccueil
    extra = 0
    raw_id_fields = ('saisi_par',)


class SuiviMesureInline(admin.TabularInline):
    model = SuiviMesure
    extra = 0
    raw_id_fields = ('auteur',)


@admin.register(MesureProtection)
class MesureProtectionAdmin(admin.ModelAdmin):
    """Saisie courante : Accompagnement → Mesures de protection. L'administration sert au dépannage."""
    list_display = ['numero', 'enfant', 'type_mesure', 'statut', 'mds', 'date_debut', 'date_fin_prevue']
    list_filter = ['statut', 'type_mesure', 'mds']
    search_fields = ['numero', 'enfant__nom', 'enfant__code_interne']
    raw_id_fields = ('enfant', 'ip', 'precedente', 'referent', 'cree_par')
    inlines = [LieuAccueilInline, SuiviMesureInline]


class _DossierAdmin(admin.ModelAdmin):
    """Saisie courante : Accompagnement → Aide sociale à l'enfance. L'administration sert au dépannage."""
    list_display = ['__str__', 'statut']
    list_filter = ['statut']
    search_fields = ['numero']


@admin.register(DemandeJeuneMajeur)
class DemandeJeuneMajeurAdmin(_DossierAdmin):
    raw_id_fields = ('jeune', 'referent')


@admin.register(Pupille)
class PupilleAdmin(_DossierAdmin):
    raw_id_fields = ('enfant',)


admin.site.register([AssistantFamilial, CandidatureAdoption], _DossierAdmin)


@admin.register(HistoriqueMesure)
class HistoriqueMesureAdmin(admin.ModelAdmin):
    list_display = ['mesure', 'action', 'user', 'date']
    search_fields = ['mesure__numero', 'action']
