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
# protection_enfance/admin.py
from django.contrib import admin

from .models import (ActionIP, AdulteIP, EnfantIP, HistoriqueAction, InformationPreoccupante, NumeroCounter,
                     RapportIP, SaisineIP, TypeDanger)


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
