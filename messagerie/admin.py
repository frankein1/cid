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

# messagerie/admin.py
from django.contrib import admin
from .models import Message, StatutLecture

class MessageAdmin(admin.ModelAdmin):
    list_display = ['objet', 'expediteur', 'destinataire', 'copie', 'priorite', 'created_at']
    list_filter = ['priorite', 'categorie', 'created_at']
    search_fields = ['objet', 'contenu', 'expediteur__username', 'destinataire__username']
    raw_id_fields = ['expediteur', 'destinataire', 'copie', 'reponse_a']
    filter_horizontal = ['pieces_jointes']
    
    # OPTIONNEL - Organiser les champs dans l'interface
    fieldsets = (
        ('Participants', {
            'fields': ('expediteur', 'destinataire', 'copie')
        }),
        ('Contenu', {
            'fields': ('objet', 'contenu', 'priorite', 'categorie')
        }),
        ('Pièces jointes', {
            'fields': ('pieces_jointes',)
        }),
        ('Liaison', {
            'fields': ('reponse_a', 'content_type', 'object_id', 'reference'),
            'classes': ('collapse',)  # Section repliable
        }),
    )
    
    # OPTIONNEL - Champs en lecture seule
    readonly_fields = ['created_at', 'date_modification', 'cree_par', 'modifie_par']

@admin.register(StatutLecture)
class StatutLectureAdmin(admin.ModelAdmin):
    list_display = ['message', 'utilisateur', 'type_reception', 'lu', 'date_lecture']
    list_filter = ['lu', 'type_reception', 'date_lecture']
