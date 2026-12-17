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

# planning/admin.py
from django.contrib import admin
from .models import CreneauRdv, JourBloque

@admin.register(CreneauRdv)
class CreneauRdvAdmin(admin.ModelAdmin):
    list_display = ('date', 'heure_debut', 'heure_fin', 'salle', 'agent', 'type_rdv', 'statut')
    list_filter = ('date', 'type_rdv', 'statut', 'salle')
    search_fields = ('agent__last_name', 'agent__first_name', 'beneficiaire__nom', 'beneficiaire__prenom')
    date_hierarchy = 'date'
    ordering = ('-date', 'heure_debut')
    
    fieldsets = (
        ('Informations principales', {
            'fields': ('date', 'heure_debut', 'heure_fin', 'salle', 'agent')
        }),
        ('Rendez-vous', {
            'fields': ('beneficiaire', 'type_rdv', 'statut', 'description')
        }),
        ('Métadonnées', {
            'fields': ('date_creation', 'date_modification', 'cree_par'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('date_creation', 'date_modification')
    
    def save_model(self, request, obj, form, change):
        if not change:  # Si c'est une création
            obj.cree_par = request.user
        super().save_model(request, obj, form, change)

@admin.register(JourBloque)
class JourBloqueAdmin(admin.ModelAdmin):
    list_display = ('date', 'raison', 'salle', 'agent')
    list_filter = ('date', 'raison')
    search_fields = ('raison_detail',)
    date_hierarchy = 'date'
    actions = ['generer_feries']
   
    def save_model(self, request, obj, form, change):
        if not change:
            obj.cree_par = request.user
        super().save_model(request, obj, form, change)
    
    @admin.action(description="Générer les jours fériés 2026")
    def generer_feries(self, request, queryset):
        # L'import est déplacé ici pour éviter les imports circulaires si nécessaire
        from planning.utils import generer_jours_feries_annee
        nb = generer_jours_feries_annee(2026)
        self.message_user(request, f"{nb} jours fériés 2026 ont été créés !")


from .models_ateliers import Atelier, ParticipantAtelier, SeanceAtelier  # noqa: E402


@admin.register(Atelier)
class AtelierAdmin(admin.ModelAdmin):
    list_display = ('nom', 'mds', 'actif')
    list_filter = ('actif', 'mds')
    search_fields = ('nom',)


class ParticipantInline(admin.TabularInline):
    model = ParticipantAtelier
    extra = 0
    raw_id_fields = ('beneficiaire',)
    fields = ('type', 'beneficiaire', 'prenom', 'nom', 'liste', 'presence', 'paiement_recu')


@admin.register(SeanceAtelier)
class SeanceAtelierAdmin(admin.ModelAdmin):
    list_display = ('date', 'heure_debut', 'atelier', 'mds', 'places', 'statut')
    list_filter = ('statut', 'mds', 'atelier')
    date_hierarchy = 'date'
    inlines = [ParticipantInline]


# Référent social (planning/models_referent.py)
from .models_referent import (AbsenceReferent, Astreinte, DemandeCadre, HistoriqueReferent,  # noqa: E402
                              ParametresReferent)


@admin.register(ParametresReferent)
class ParametresReferentAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'mode', 'qui_change', 'astreintes')

    def has_add_permission(self, request):
        return not ParametresReferent.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(HistoriqueReferent)
class HistoriqueReferentAdmin(admin.ModelAdmin):
    list_display = ('date', 'beneficiaire', 'ancien', 'nouveau', 'motif', 'par')
    raw_id_fields = ('beneficiaire',)

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(AbsenceReferent)
class AbsenceReferentAdmin(admin.ModelAdmin):
    list_display = ('agent', 'debut', 'retour_prevu', 'motif', 'declaree_par')


@admin.register(Astreinte)
class AstreinteAdmin(admin.ModelAdmin):
    list_display = ('date', 'heure_debut', 'heure_fin', 'agent', 'mds')
    list_filter = ('mds',)


@admin.register(DemandeCadre)
class DemandeCadreAdmin(admin.ModelAdmin):
    list_display = ('creee_le', 'beneficiaire', 'origine', 'statut', 'referent', 'agent_designe')
    list_filter = ('statut', 'origine')
    raw_id_fields = ('beneficiaire', 'creneau')
