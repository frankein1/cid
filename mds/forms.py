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

# mds/forms.py - Version avec salles externes pour cadres MDS

from django import forms
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import MDS, UserMDSProfile, MDSReception
from core.models.profil import Profil
from core.horaires import TexteHoraire

User = get_user_model()

# ================================================================
# 1. FORMULAIRE STRUCTURE MDS
# ================================================================
class MDSForm(forms.ModelForm):
    class Meta:
        model = MDS
        fields = ['code_mds', 'nom', 'adresse', 'code_postal', 'ville', 
                 'telephone', 'email', 'responsable', 'active', 'type_mds', 'mds_territoire',
                 'nb_agents_max']
        # services proposés, communes, coordonnées et configuration : non affichés sur la page, donc hors du
        # formulaire (ils étaient vidés à chaque modification) ; ils se règlent dans l'administration.
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    
        self.fields['responsable'].queryset = User.objects.filter(
            profils__capacites__code='peut_valider',
            is_active=True
        ).distinct().order_by('last_name')
        self.fields['mds_territoire'].queryset = MDS.objects.filter(type_mds=MDS.TERRITOIRE).exclude(
            pk=self.instance.pk).order_by('nom')
        self.fields['secteur'] = forms.CharField(
            label="Secteur (villes, arrondissements)", required=False,
            initial=", ".join(self.instance.communes or []),
            widget=forms.Textarea(attrs={'rows': 2, 'placeholder': "ex. Port-de-Bouc, Saint-Mitre-les-Remparts – ou 13001, 13002"}),
            help_text="Séparés par des virgules. Le Service Logement s'en sert pour proposer la MDS d'après l'adresse.")
    
        common_class = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500'
        for name, field in self.fields.items():
            if not isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({'class': common_class})

    def save(self, commit=True):
        m = super().save(commit=False)
        if 'secteur' in self.data:     # absent du formulaire envoyé : le secteur existant est gardé
            m.communes = [c.strip() for c in self.cleaned_data.get('secteur', '').replace('\n', ',').split(',') if c.strip()]
        if commit:
            m.save()
        return m

# ================================================================
# 2. FORMULAIRE AJOUT AGENT (HYBRIDE : EXISTANT OU NOUVEAU)
# ================================================================
class UserMDSProfileForm(forms.ModelForm):
    mode = forms.ChoiceField(
        choices=[('existant', 'Agent existant'), ('nouveau', 'Créer un nouvel agent')],
        widget=forms.RadioSelect(),
        initial='existant',
        label="Origine de l'agent"
    )
    user_existant = forms.ModelChoiceField(
        queryset=User.objects.none(), 
        required=False,
        label="Agent existant"
    )
    
    nouveau_matricule = forms.CharField(required=False, max_length=20)
    nouveau_prenom = forms.CharField(required=False, max_length=30)
    nouveau_nom = forms.CharField(required=False, max_length=30)
    nouveau_email = forms.EmailField(required=False)
    nouveau_mdp1 = forms.CharField(required=False, widget=forms.PasswordInput)
    nouveau_mdp2 = forms.CharField(required=False, widget=forms.PasswordInput)
    
    profil_core = forms.ModelChoiceField(
        queryset=Profil.objects.filter(code__startswith='MDS_').order_by('nom'),
        required=True,
        label="Profil métier (CORE)"
    )

    class Meta:
        model = UserMDSProfile
        fields = ['date_debut', 'date_fin', 'principale', 'actif', 'fonction', 'role_specifique',
                 'bureau', 'telephone_interne', 'peut_gerer_utilisateurs', 'equipe_ip']
        widgets = {
            'date_debut': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'date_fin': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }

    def __init__(self, *args, **kwargs):
        self.mds = kwargs.pop('mds', None)
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)

        # CORE : on ne propose que les profils que l'utilisateur peut attribuer
        if self.request:
            self.fields['profil_core'].queryset = self.request.user.profils_attribuables()
        
        if not self.instance.pk:
            self.initial['date_debut'] = timezone.now().date()
            self.initial['actif'] = True

        if self.mds:
            deja_presents_actifs = UserMDSProfile.objects.filter(mds=self.mds, actif=True).values_list('user_id', flat=True)
            self.fields['user_existant'].queryset = User.objects.exclude(id__in=deja_presents_actifs).order_by('last_name')

        common_class = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500'
        for name, field in self.fields.items():
            if name != 'mode' and not isinstance(field.widget, (forms.CheckboxInput, forms.RadioSelect)):
                field.widget.attrs.update({'class': common_class})

    def clean(self):
        cleaned_data = super().clean()
        mode = cleaned_data.get('mode')
        if mode == 'nouveau':
            if not cleaned_data.get('nouveau_matricule'):
                self.add_error('nouveau_matricule', "Le matricule est obligatoire pour un nouveau compte.")
            if cleaned_data.get('nouveau_mdp1') != cleaned_data.get('nouveau_mdp2'):
                self.add_error('nouveau_mdp2', "Les mots de passe ne correspondent pas.")
        elif mode == 'existant' and not cleaned_data.get('user_existant'):
            self.add_error('user_existant', "Veuillez sélectionner un agent dans la liste.")
        return cleaned_data

# ================================================================
# 3. FORMULAIRE MISE À JOUR AGENT
# ================================================================
class UserMDSProfileUpdateForm(forms.ModelForm):
    profil_core = forms.ModelChoiceField(
        queryset=Profil.objects.filter(code__startswith='MDS_').order_by('nom'),
        required=False,
        label="Profil métier (CORE)"
    )
    
    class Meta:
        model = UserMDSProfile
        fields = ['date_debut', 'date_fin', 'principale', 'actif', 'fonction', 'role_specifique',
                 'bureau', 'telephone_interne', 'peut_gerer_utilisateurs', 'equipe_ip']
        widgets = {
            'date_debut': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'date_fin': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }

    def __init__(self, *args, **kwargs):
        gestionnaire = kwargs.pop('gestionnaire', None)
        super().__init__(*args, **kwargs)
        if gestionnaire:
            self.fields['profil_core'].queryset = gestionnaire.profils_attribuables()
        common_class = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500'
        for name, field in self.fields.items():
            if not isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({'class': common_class})

# ================================================================
# 4. FORMULAIRE RÉCEPTION (SALLES) - VERSION AVEC SALLES EXTERNES
# ================================================================
class MDSReceptionForm(forms.ModelForm):
    class Meta:
        model = MDSReception
        fields = [
            'nom', 'type_salle', 'capacite', 'actif', 
            'horaire_debut', 'horaire_fin',
            'disponible_lundi', 'disponible_mardi', 'disponible_mercredi',
            'disponible_jeudi', 'disponible_vendredi', 'disponible_samedi',
            'disponible_dimanche',
            'est_externe',
        ]
        widgets = {
            'horaire_debut': TexteHoraire(),
            'horaire_fin': TexteHoraire(),
            'est_externe': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        common_class = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500'
        for name, field in self.fields.items():
            if not isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({'class': common_class})
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.user and hasattr(self.user, 'mds_principale'):
            instance.mds = self.user.mds_principale
            if instance.est_externe:
                instance.mds_origine = self.user.mds_principale
        if commit:
            instance.save()
        return instance
