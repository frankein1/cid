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

from django import forms
from django.core.exceptions import ValidationError

from AidFi.models.m_afase import (
    DemandeAFASE,
    EvaluationSocialeAFASE,
    BudgetAFASE,
    DecisionAFASE,
    ACCORD_AFASE_CHOICES,
    REFUS_AFASE_CHOICES,
)


class DemandeAFASEForm(forms.ModelForm):
    class Meta:
        model = DemandeAFASE
        fields = (
            "numero_dossier_ase",
            "premiere_demande",
            "avis_ts",
            "montant_sollicite",
            "duree_demande",
        )


class EvaluationSocialeAFASEForm(forms.ModelForm):
    class Meta:
        model = EvaluationSocialeAFASE
        fields = (
            "situation_sociale",
            "analyse_problematique",
            "justification_demande",
            "commentaire_familial",
        )


class BudgetAFASEForm(forms.ModelForm):
    class Meta:
        model = BudgetAFASE
        fields = ("ressources", "charges")


class DecisionAFASEForm(forms.ModelForm):
    ajouter_commentaire = forms.BooleanField(
        label="Ajouter un commentaire (facultatif)", required=False,
        widget=forms.CheckboxInput(attrs={"class": "rounded"}))

    class Meta:
        model = DecisionAFASE
        fields = (
            "type_decision",
            "code_decision",
            "montant_accorde",
            "duree_accordee",
            "motivation",
            "precision_notification",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Ajout d'émoticônes + code numérique pour distinguer accord et refus
        accord_choices = [(code, f"🟢 {code} - {label}") for code, label in ACCORD_AFASE_CHOICES]
        refus_choices = [(code, f"🔴 {code} - {label}") for code, label in REFUS_AFASE_CHOICES]
        
        # Construction de la liste déroulante avec les deux groupes
        self.fields["code_decision"].widget = forms.Select(
            # Groupes : les codes d'accord et de refus partagent les mêmes valeurs (1 à 8) ;
            # la page n'affiche que le groupe du type de décision choisi.
            choices=[("", "--- Sélectionner un motif ---"), ("Accord", accord_choices), ("Refus", refus_choices)]
        )
        
        # Motif : obligatoire pour un refus ou un ajournement (vérifié dans clean) ; facultatif pour un accord
        self.fields["motivation"].required = False
        self.fields["motivation"].label = "Motif"
        self.fields["motivation"].widget.attrs.update({"class": "w-full p-2 border border-red-300 rounded"})
        
        # Ajout de classes CSS pour le champ code_decision
        self.fields["code_decision"].widget.attrs.update({"class": "w-full p-2 rounded"})

    def clean(self):
        cleaned_data = super().clean()
        type_decision = cleaned_data.get("type_decision")
        motivation = (cleaned_data.get("motivation") or "").strip()
        if type_decision == "ACCORD" and not cleaned_data.get("ajouter_commentaire"):
            # case non cochée : un texte resté dans la zone masquée (ancien ajournement…) n'est pas gardé
            cleaned_data["motivation"] = ""
        elif type_decision == "REFUS" and not motivation:
            self.add_error("motivation", "Le motif est obligatoire pour un refus.")
        elif type_decision == "AJO" and not motivation:
            self.add_error("motivation", "Indiquez au travailleur social ce qu'il faut compléter.")
        return cleaned_data
