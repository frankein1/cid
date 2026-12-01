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

# protection_enfance/forms.py
from django import forms


class InformationPreoccupanteForm(forms.Form):
enfant_nom = forms.CharField(required=False)
enfant_date_naissance = forms.DateField(required=False)
origine = forms.ChoiceField(choices=[('MDS','MDS'),('PARTENAIRE','Partenaire'),('NUM_ENFANCE','Numéro Enfance')])
description = forms.CharField(widget=forms.Textarea)
