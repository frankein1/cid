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

# partenaires/forms.py
from django import forms

from .models import Partenaire


class PartenaireForm(forms.ModelForm):
    class Meta:
        model = Partenaire
        fields = ['organisme', 'service', 'thematique', 'civilite', 'prenom_contact', 'nom_contact', 'fonction',
                  'email', 'telephone', 'adresse', 'code_postal', 'ville', 'commentaire']
        widgets = {'commentaire': forms.Textarea(attrs={'rows': 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'w-full px-3 py-2 border border-gray-300 rounded-md'

    def clean(self):
        data = super().clean()
        if not (data.get('email') or data.get('telephone')):
            raise forms.ValidationError("Indiquez au moins un e-mail ou un téléphone.")
        return data
