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

# AidFi/forms/f_generique.py

from django import forms
from django.forms import ModelForm
from ..models.m_generique import DemandeAide, PieceJustificative

class DemandeAideForm(ModelForm):
    class Meta:
        model = DemandeAide
        fields = ['type_aide', 'motif_demande', 'montant_sollicite', 'evaluation_sociale']
        widgets = {'evaluation_sociale': forms.Textarea(attrs={"rows": 4, "class": "textarea"})}

class PieceJustificativeForm(ModelForm):
    class Meta:
        model = PieceJustificative
        fields = ['type_piece', 'document_ged']
