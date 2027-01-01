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

# protection_enfance/forms/f_mesure.py
from django import forms
from django.db.models import Q
from django.utils import timezone

from protection_enfance import normes
from protection_enfance.models import LieuAccueil, MesureProtection, SuiviMesure
from protection_enfance.models.m_mesure import (AEMO, CAP_PIEF, CAPS_REFERENT, EN_COURS, JEUNE_MAJEUR,
                                                MOTIFS_FIN, PLACEMENT, referent_possible)
from protection_enfance.services import mesures as services

from .f_ip import _styler


def _date():
    return forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')


def mds_de(user):
    """MDS que l'agent peut choisir : toutes pour l'inspecteur, les siennes pour un cadre."""
    from mds.models import MDS, UserMDSProfile
    qs = MDS.objects.filter(active=True)
    if user.is_superuser or user.a_la_capacite(CAP_PIEF) or user.a_la_capacite('peut_administrer'):
        return qs.order_by('nom')
    return qs.filter(pk__in=UserMDSProfile.objects.filter(user=user, actif=True).values('mds_id')).order_by('nom')


class MesureForm(forms.ModelForm):
    """Création ou modification. « activer » (bouton) exige la décision et les dates ; sinon la mesure reste à compléter."""
    code_enfant = forms.CharField(label="Code du dossier de l'enfant dans CID", max_length=20,
                                  help_text="Code interne (ex. MDSTEST1-0001). L'enfant doit avoir un dossier dans CID.")

    class Meta:
        model = MesureProtection
        fields = ['type_mesure', 'date_decision', 'decidee_par', 'reference_decision', 'en_urgence', 'accord_parents',
                  'date_information_parent', 'renforcee', 'motivation_renouvellement', 'date_debut',
                  'date_fin_prevue', 'mds', 'referent', 'service_executant', 'objectifs']
        widgets = {'date_decision': _date(), 'date_information_parent': _date(), 'date_debut': _date(),
                   'date_fin_prevue': _date(), 'objectifs': forms.Textarea(attrs={'rows': 4}),
                   'motivation_renouvellement': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, user, activer=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.user, self.activer = user, activer
        m = self.instance
        from mds.models import MDS
        self.fields['mds'].queryset = MDS.objects.filter(
            Q(pk__in=mds_de(user).values('pk')) | Q(pk=m.mds_id or 0)).order_by('nom')
        self.fields['mds'].required = True
        from core.models import User
        referents = Q(is_active=True, profils__actif=True, profils__capacites__code__in=CAPS_REFERENT,
                      profils__capacites__actif=True)
        self.fields['referent'].queryset = User.objects.filter(
            pk__in=User.objects.filter(referents | Q(pk=m.referent_id or 0)).values('pk'),
        ).filter(Q(profils_mds__actif=True, profils_mds__mds__in=self.fields['mds'].queryset)
                 | Q(pk=m.referent_id or 0)).distinct().order_by('last_name', 'first_name')
        self.fields['referent'].label_from_instance = lambda u: u.get_full_name() or u.username
        self.fields['date_fin_prevue'].help_text = "Vide : calculée d'après la durée réglée pour cette mesure."
        if m.pk:                       # l'enfant et la nature d'une mesure ne changent plus : on en ouvre une autre
            del self.fields['code_enfant'], self.fields['type_mesure']
        if not m.precedente_id:
            del self.fields['motivation_renouvellement']
        _styler(self)

    def clean_code_enfant(self):
        from beneficiaire.models import Beneficiaire
        code = (self.cleaned_data.get('code_enfant') or '').strip()
        enfant = Beneficiaire.objects.filter(code_interne__iexact=code).select_related('mds').first()
        if enfant is None or not (self.user.a_la_capacite(CAP_PIEF) or enfant.peut_etre_vu_par(self.user)):
            raise forms.ValidationError("Aucun dossier accessible avec ce code.")
        return enfant

    def clean(self):
        cd = super().clean()
        enfant = cd.get('code_enfant') or (self.instance.enfant if self.instance.pk else None)
        type_mesure = cd.get('type_mesure') or self.instance.type_mesure
        debut, fin, decision = cd.get('date_debut'), cd.get('date_fin_prevue'), cd.get('date_decision')
        if self.activer or self.instance.statut == EN_COURS:
            for champ in ('date_decision', 'date_debut'):
                if not cd.get(champ) and champ not in self.errors:
                    self.add_error(champ, "À renseigner pour une mesure en cours.")
        if debut and not fin and enfant and type_mesure and 'date_fin_prevue' not in self.errors:
            mois = services.duree_proposee_mois(type_mesure, enfant, decision or debut)
            fin = cd['date_fin_prevue'] = services.fin_apres(debut, mois)
        if debut and fin and fin < debut:
            self.add_error('date_fin_prevue', "La fin prévue ne peut pas précéder le début.")
        if enfant and type_mesure and debut:
            age = services.age_a(enfant, debut)
            if type_mesure == JEUNE_MAJEUR and age is not None and age >= normes.valeur('AGE_FIN_JEUNE_MAJEUR', debut):
                self.add_error('date_debut', "Cette personne a déjà 21 ans à cette date (art. L. 222-5 du CASF).")
            elif type_mesure != JEUNE_MAJEUR and age is not None and age >= 18:
                self.add_error('date_debut', "Cette personne est majeure à cette date.")
        referent, mds = cd.get('referent'), cd.get('mds')
        if referent and mds and referent.pk != self.instance.referent_id and not referent.profils_mds.filter(
                mds=mds, actif=True).exists():
            self.add_error('referent', f"Ce professionnel n'est pas rattaché à {mds}.")
        if referent and type_mesure and referent.pk != self.instance.referent_id and not referent_possible(
                referent, type_mesure):
            self.add_error('referent', "Ce professionnel n'a pas la mission correspondant à cette mesure. "
                                       "Elle se coche dans sa fiche d'agent.")
        # Champs sans objet pour cette nature de mesure
        if type_mesure in (AEMO, PLACEMENT):
            cd['accord_parents'], cd['date_information_parent'] = '', None
        if type_mesure != AEMO:
            cd['renforcee'] = False
        return cd

    def save(self, commit=True):
        if self.cleaned_data.get('code_enfant'):
            self.instance.enfant = self.cleaned_data['code_enfant']
        return super().save(commit)


class LieuAccueilForm(forms.ModelForm):
    """L'assistant familial se choisit dans la liste des agréés ; son nom et son adresse sont repris."""
    class Meta:
        model = LieuAccueil
        fields = ['type_lieu', 'assistant', 'designation', 'code_postal', 'ville', 'date_debut', 'date_fin', 'date_avis_departement']
        widgets = {'date_debut': _date(), 'date_fin': _date(), 'date_avis_departement': _date()}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from protection_enfance.models import AssistantFamilial
        self.fields['assistant'].queryset = AssistantFamilial.objects.filter(statut='AGREE')
        self.fields['assistant'].label_from_instance = lambda a: f"{a.nom.upper()} {a.prenom} ({a.ville or a.numero})"
        self.fields['designation'].required = False
        _styler(self)

    def clean(self):
        cd = super().clean()
        a = cd.get('assistant')
        if a and cd.get('type_lieu') not in ('ASSISTANT_FAMILIAL', 'ACCUEIL_RELAIS'):
            self.add_error('assistant', "Choisissez le type « Assistant familial » ou « Accueil relais ».")
        elif a:
            cd['designation'] = cd.get('designation') or f"{a.prenom} {a.nom.upper()}"
            cd['code_postal'], cd['ville'] = cd.get('code_postal') or a.code_postal, cd.get('ville') or a.ville
        elif not cd.get('designation'):
            self.add_error('designation', "Indiquez l'établissement ou la personne.")
        if cd.get('date_debut') and cd.get('date_fin') and cd['date_fin'] < cd['date_debut']:
            self.add_error('date_fin', "Le départ ne peut pas précéder l'arrivée.")
        return cd


class SuiviForm(forms.ModelForm):
    class Meta:
        model = SuiviMesure
        fields = ['type_suivi', 'date', 'commentaire']
        widgets = {'date': _date(), 'commentaire': forms.Textarea(attrs={'rows': 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _styler(self)

    def clean_date(self):
        d = self.cleaned_data['date']
        if d > timezone.localdate():
            raise forms.ValidationError("Notez une étape une fois réalisée (date du jour ou passée).")
        return d


class FinForm(forms.Form):
    date_fin = forms.DateField(label="Date de fin", widget=_date())
    motif = forms.ChoiceField(label="Motif", choices=[m for m in MOTIFS_FIN if m[0] != 'RENOUVELLEMENT'])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _styler(self)

    def clean_date_fin(self):
        d = self.cleaned_data['date_fin']
        if d > timezone.localdate():
            raise forms.ValidationError("La fin ne peut pas être dans le futur.")
        return d
