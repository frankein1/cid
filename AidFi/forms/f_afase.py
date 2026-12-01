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
            "numero_genesis",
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
        
        # Rendre la motivation obligatoire
        self.fields["motivation"].required = True
        self.fields["motivation"].label = "Motif (obligatoire en cas de refus)"
        self.fields["motivation"].widget.attrs.update({"class": "w-full p-2 border border-red-300 rounded"})
        
        # Ajout de classes CSS pour le champ code_decision
        self.fields["code_decision"].widget.attrs.update({"class": "w-full p-2 rounded"})
    def clean(self):
        cleaned_data = super().clean()
        type_decision = cleaned_data.get("type_decision")
        motivation = cleaned_data.get("motivation")
    # Validation : la motivation est OBLIGATOIRE uniquement pour le refus
        if type_decision == "REFUS" and not motivation:
            self.add_error("motivation", "La motivation est obligatoire pour un refus.")
        return cleaned_data
