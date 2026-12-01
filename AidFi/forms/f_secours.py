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

# AidFi/forms/f_secours.py
from django import forms

from AidFi.models.m_referentiel import ParametresAides

CSS = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500'


class DemandeSecoursForm(forms.Form):
    motivation = forms.CharField(label="Situation et motif de la demande",
                                 widget=forms.Textarea(attrs={'class': CSS, 'rows': 4}))
    evaluation_charges_ressources = forms.CharField(
        label="Évaluation des charges et ressources", widget=forms.Textarea(attrs={'class': CSS, 'rows': 4}))
    montant = forms.DecimalField(label="Montant demandé (€)", min_value=1, max_digits=8, decimal_places=2,
                                 widget=forms.NumberInput(attrs={'class': CSS, 'step': '0.01', 'min': 1}))
    avis_ts_montant = forms.CharField(label="Avis du travailleur social sur le montant",
                                      widget=forms.Textarea(attrs={'class': CSS, 'rows': 3}))
    crise_exceptionnelle = forms.BooleanField(
        label="Crise exceptionnelle : montant majoré au-delà du montant d'urgence", required=False)
    motif_majoration = forms.CharField(label="Motif de la majoration", required=False,
                                       widget=forms.Textarea(attrs={'class': CSS, 'rows': 2}))

    def clean(self):
        cd = super().clean()
        montant = cd.get('montant')
        urgence = ParametresAides.actuels().secours_montant_urgence
        if montant and urgence is not None and montant > urgence and not cd.get('crise_exceptionnelle'):
            self.add_error('montant', f"Au-delà du montant d'urgence ({urgence} €) : cochez « crise exceptionnelle » "
                                      "et motivez la majoration.")
        if cd.get('crise_exceptionnelle') and not (cd.get('motif_majoration') or '').strip():
            self.add_error('motif_majoration', "Motivez la majoration pour crise exceptionnelle.")
        return cd


class DecisionSecoursForm(forms.Form):
    decision = forms.ChoiceField(label="Décision", widget=forms.RadioSelect,
                                 choices=[('ACCORD', "Accord"), ('REFUS', "Refus")], initial='ACCORD')
    montant_accorde = forms.DecimalField(label="Montant accordé (€)", required=False, min_value=0,
                                         max_digits=8, decimal_places=2,
                                         widget=forms.NumberInput(attrs={'class': CSS, 'step': '0.01'}))
    motif_refus = forms.CharField(label="Motif du refus", required=False,
                                  widget=forms.Textarea(attrs={'class': CSS, 'rows': 2}))

    def clean(self):
        cd = super().clean()
        if cd.get('decision') == 'ACCORD' and not cd.get('montant_accorde'):
            self.add_error('montant_accorde', "Indiquez le montant accordé.")
        if cd.get('decision') == 'REFUS' and not (cd.get('motif_refus') or '').strip():
            self.add_error('motif_refus', "Indiquez le motif du refus.")
        return cd
