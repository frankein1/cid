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
