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

"""
ged/forms.py - VERSION POLIE CID 2026
Maintien de toute la logique métier originale avec compatibilité Capacités.
"""

from django import forms
from django.db.models import Q

from .models import DocumentGED, DocumentType

class DocumentGEDForm(forms.ModelForm):
    # Champ virtuel pour l'upload
    file = forms.FileField(
        label="Fichier",
        required=True,
        widget=forms.FileInput(attrs={
            'class': 'form-control',
        })
    )
    
    type_document = forms.ModelChoiceField(
        queryset=DocumentType.objects.filter(actif=True),  # Tous les types actifs
        label="Type de document",
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    class Meta:
        model = DocumentGED
        # Inclusion de date_expiration pour la gestion des alertes
        fields = [
            'type_document', 'titre', 'description', 
            'date_expiration', 'confidentialite', 'agents_autorises'
        ]
        widgets = {
            'titre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Titre descriptif du document'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'date_expiration': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'confidentialite': forms.Select(attrs={'class': 'form-select'}),
            'agents_autorises': forms.SelectMultiple(attrs={'class': 'form-select select2'}),
        }
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Si on est en édition, le fichier n'est plus obligatoire
        if self.instance.pk:
            self.fields['file'].required = False
            self.fields['file'].help_text = "Laissez vide pour conserver le fichier actuel."
            # Un type retiré depuis le dépôt reste proposé pour ce document
            self.fields['type_document'].queryset = DocumentType.objects.filter(
                Q(actif=True) | Q(pk=self.instance.type_document_id))

        from core.models import User
        champ = self.fields['agents_autorises']
        champ.queryset = User.objects.filter(Q(is_active=True) | Q(pk__in=self.instance.agents_autorises.values('pk')
                                             if self.instance.pk else [])).order_by('last_name', 'first_name', 'username')
        champ.label = "Agents autorisés (suivi conjoint)"
        champ.help_text = ("Agents d'un autre service qui peuvent lire ce document, sans pouvoir le modifier. "
                           "Ctrl + clic pour en choisir plusieurs ou en retirer.")
        
        if user:
            # SÉCURITÉ 2026 : Utilisation des Capacités CORE
            if not user.a_la_capacite('peut_valider'):
                # Restriction des choix de confidentialité seulement
                # Les agents standards ne peuvent pas choisir TRES_CONFIDENTIEL
                choices = [c for c in DocumentGED.CONF_CHOICES if c[0] != 'TRES_CONFIDENTIEL']
                self.fields['confidentialite'].choices = choices
            
            # IMPORTANT : On ne filtre PAS les types de documents
            # Tous les agents voient tous les types actifs
            # La sécurité se fera au niveau de la confidentialité du document
            
            # Le queryset reste : DocumentType.objects.filter(actif=True)
            # Déjà défini dans le champ type_document ci-dessus

    def clean(self):
        cleaned_data = super().clean()
        file = cleaned_data.get('file')
        type_doc = cleaned_data.get('type_document')
        
        # Validation dynamique basée sur les règles du Type de Document
        if file and type_doc:
            # Taille, extension autorisée par le type, extensions dangereuses : règle commune (ged/validation.py)
            from .validation import erreurs_fichier
            for erreur in erreurs_fichier(file, type_doc):
                self.add_error('file', erreur)
        
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        
        # Récupérer le fichier depuis le formulaire
        file = self.cleaned_data.get('file')
        if file:
            # Stocker le fichier pour le traitement ultérieur
            instance._uploaded_file = file
            
            # Définir les métadonnées
            instance.taille_octets = file.size
            instance.extension = file.name.split('.')[-1].lower() if '.' in file.name else ''
            
            # Générer un titre par défaut si vide
            if not instance.titre and file.name:
                instance.titre = file.name
        
        if commit:
            instance.save()
            self.save_m2m()
        
        return instance


class DocumentTypeForm(forms.ModelForm):
    extensions_autorisees = forms.CharField(
        label="Extensions autorisées", widget=forms.TextInput(attrs={
            'class': 'form-control', 'placeholder': 'pdf, jpg, png (séparés par des virgules)'}))

    class Meta:
        model = DocumentType
        fields = [
            'code', 'nom', 'categorie', 'extensions_autorisees', 
            'taille_max_mb', 'est_sensible', 'actif'
        ]
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'categorie': forms.Select(attrs={'class': 'form-select'}),
            'taille_max_mb': forms.NumberInput(attrs={'class': 'form-control'}),
            'est_sensible': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'actif': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .validation import extensions
        self.initial['extensions_autorisees'] = ", ".join(extensions(self.instance))

    def clean_extensions_autorisees(self):
        from .validation import INTERDITES
        valeurs = [e.strip().lower().lstrip('.') for e in self.cleaned_data['extensions_autorisees'].split(',')]
        valeurs = [e for e in valeurs if e]
        refusees = [e for e in valeurs if e in INTERDITES]
        if refusees:
            raise forms.ValidationError(f"Extensions dangereuses, jamais acceptées : {', '.join(refusees)}.")
        if not valeurs:
            raise forms.ValidationError("Indiquez au moins une extension.")
        return valeurs
