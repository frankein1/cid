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

# protection_enfance/forms/f_dossiers.py
from django import forms
from django.utils import timezone

from protection_enfance import normes
from protection_enfance.models import (AssistantFamilial, CandidatureAdoption, DemandeJeuneMajeur, EtapeAssistant,
                                       EtapeCandidature, EtapePupille, Pupille)
from protection_enfance.models.m_dossiers import AGREE, BESOINS, INSTRUCTION, REFUSE, RETIRE
from protection_enfance.models.m_mesure import CAP_PAR_TYPE, CAP_PIEF, CAP_REFERENT_ASE, JEUNE_MAJEUR

from .f_ip import _styler
from .f_mesure import mds_de


def _dates(form):
    for f in form.fields.values():
        if isinstance(f, forms.DateField):
            f.widget = forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')
    _styler(form)


def usager_par_code(code, user):
    from beneficiaire.models import Beneficiaire
    b = Beneficiaire.objects.filter(code_interne__iexact=(code or '').strip()).select_related('mds').first()
    if b is None or not (user.a_la_capacite(CAP_PIEF) or user.a_la_capacite('adoption_gerer') or b.peut_etre_vu_par(user)):
        raise forms.ValidationError("Aucun dossier accessible avec ce code.")
    return b


class DossierForm(forms.ModelForm):
    """Base : l'agent connecté est passé à la construction ; la personne concernée ne change plus après la création."""
    PERSONNE = None                      # nom du champ lié à un dossier CID, s'il y en a un

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if self.PERSONNE and self.instance.pk:
            del self.fields['code_personne']
        self.preparer()
        _dates(self)

    def preparer(self):
        pass

    def clean_code_personne(self):
        return usager_par_code(self.cleaned_data['code_personne'], self.user)

    def clean(self):
        cd = super().clean()
        demande = cd.get('date_demande') or cd.get('date_recueil')
        if demande and demande > timezone.localdate():
            self.add_error('date_demande' if 'date_demande' in self.fields else 'date_recueil', "Cette date est dans le futur.")
        for champ in ('date_dossier_complet', 'date_information', 'date_confirmation'):
            if cd.get(champ) and demande and cd[champ] < demande:
                self.add_error(champ, "Cette date précède la demande.")
        return cd

    def save(self, commit=True):
        if self.PERSONNE and 'code_personne' in self.fields:
            setattr(self.instance, self.PERSONNE, self.cleaned_data['code_personne'])
        return super().save(commit)


def _code():
    return forms.CharField(label="Code du dossier dans CID", max_length=20, help_text="Code interne (ex. MDSTEST1-0001).")


class JeuneMajeurForm(DossierForm):
    PERSONNE = 'jeune'
    code_personne = _code()
    besoins = forms.MultipleChoiceField(label="Besoins à couvrir", choices=BESOINS, required=False,
                                        widget=forms.CheckboxSelectMultiple)
    field_order = ['code_personne']

    class Meta:
        model = DemandeJeuneMajeur
        fields = ['date_demande', 'mds', 'referent', 'ase_avant_majorite', 'emancipe', 'ressources_insuffisantes',
                  'soutien_insuffisant', 'oqtf', 'besoins', 'projet', 'notes']
        widgets = {'projet': forms.Textarea(attrs={'rows': 5}), 'notes': forms.Textarea(attrs={'rows': 2})}

    def preparer(self):
        from core.models import User
        self.fields['mds'].queryset = mds_de(self.user)
        self.fields['referent'].queryset = User.objects.filter(
            is_active=True, profils__actif=True,
            profils__capacites__code__in=(CAP_REFERENT_ASE, CAP_PAR_TYPE[JEUNE_MAJEUR]), profils_mds__actif=True,
            profils_mds__mds__in=self.fields['mds'].queryset).distinct().order_by('last_name', 'first_name')
        self.fields['referent'].label_from_instance = lambda u: u.get_full_name() or u.username


class AssistantForm(DossierForm):
    class Meta:
        model = AssistantFamilial
        fields = ['nom', 'prenom', 'date_naissance', 'adresse', 'code_postal', 'ville', 'telephone', 'email', 'employeur',
                  'type_agrement', 'date_demande', 'date_dossier_complet', 'instruction_prolongee', 'notes']
        widgets = {'notes': forms.Textarea(attrs={'rows': 2})}


class CandidatureForm(DossierForm):
    class Meta:
        model = CandidatureAdoption
        fields = ['situation', 'vie_commune_depuis', 'nom', 'prenom', 'date_naissance', 'nom_2', 'prenom_2',
                  'date_naissance_2', 'adresse', 'code_postal', 'ville', 'telephone', 'email', 'date_demande',
                  'date_information', 'date_confirmation', 'origine', 'nombre_enfants', 'age_min', 'age_max', 'projet', 'notes']
        widgets = {'projet': forms.Textarea(attrs={'rows': 4}), 'notes': forms.Textarea(attrs={'rows': 2})}

    def clean(self):
        cd = super().clean()
        if cd.get('situation') and cd['situation'] != 'SEUL':
            for champ in ('nom_2', 'prenom_2', 'date_naissance_2'):
                if not cd.get(champ):
                    self.add_error(champ, "À renseigner pour un couple.")
        elif cd.get('situation') == 'SEUL':
            cd['nom_2'], cd['prenom_2'], cd['date_naissance_2'], cd['vie_commune_depuis'] = '', '', None, None
        if cd.get('age_min') is not None and cd.get('age_max') is not None and cd['age_max'] < cd['age_min']:
            self.add_error('age_max', "L'âge maximal est inférieur à l'âge minimal.")
        return cd


class PupilleForm(DossierForm):
    PERSONNE = 'enfant'
    code_personne = _code()
    field_order = ['code_personne']

    class Meta:
        model = Pupille
        fields = ['cas', 'date_recueil', 'tuteur', 'mds', 'projet_vie', 'notes']
        widgets = {'projet_vie': forms.Textarea(attrs={'rows': 4}), 'notes': forms.Textarea(attrs={'rows': 2})}

    def clean_code_personne(self):
        b = super().clean_code_personne()
        if Pupille.objects.filter(enfant=b, statut__in=('PROVISOIRE', 'ADMIS', 'PLACE')).exists():
            raise forms.ValidationError("Cet enfant a déjà un dossier de pupille ouvert.")
        return b


# ---------------------------------------------------------------------- décisions
class DecisionForm(forms.Form):
    """Décision datée ; un refus ou un retrait est toujours motivé."""
    MOTIVES = (REFUSE, RETIRE, 'REFUSEE', 'SUSPENDU')
    CHOIX = ()
    statut = forms.ChoiceField(label="Décision")
    date = forms.DateField(label="Date de la décision")
    motif = forms.CharField(label="Motif", required=False, widget=forms.Textarea(attrs={'rows': 2}),
                            help_text="Obligatoire pour un refus, une suspension ou un retrait.")

    def __init__(self, *args, dossier, **kwargs):
        super().__init__(*args, **kwargs)
        self.dossier = dossier
        libelles = dict(dossier.STATUTS)
        self.fields['statut'].choices = [('', "- Choisir une option -")] * bool(self.choix_possibles()) + [
            (c, libelles[c]) for c in self.choix_possibles()]
        self.preparer()
        _dates(self)

    def choix_possibles(self):
        return self.CHOIX

    def preparer(self):
        pass

    def clean(self):
        cd = super().clean()
        if cd.get('statut') in self.MOTIVES and not (cd.get('motif') or '').strip():
            self.add_error('motif', "Indiquez le motif de cette décision.")
        if cd.get('date') and cd['date'] > timezone.localdate():
            self.add_error('date', "Une décision se note une fois prise.")
        return cd


class DecisionJeuneMajeurForm(DecisionForm):
    CHOIX = ('ACCORDEE', 'REFUSEE', 'SANS_SUITE')
    date_debut = forms.DateField(label="Début de la prise en charge", required=False)
    duree_mois = forms.IntegerField(label="Durée (mois)", required=False, min_value=1)

    def preparer(self):
        maxi = normes.valeur('DUREE_ADMINISTRATIVE', timezone.localdate())
        self.fields['duree_mois'].max_value = maxi
        self.fields['duree_mois'].help_text = f"{maxi} mois au plus, renouvelable."

    def clean(self):
        cd = super().clean()
        if cd.get('statut') == 'ACCORDEE':
            for champ in ('date_debut', 'duree_mois'):
                if not cd.get(champ) and champ not in self.errors:
                    self.add_error(champ, "À renseigner pour un accord.")
        maxi = self.fields['duree_mois'].max_value
        if cd.get('duree_mois') and cd['duree_mois'] > maxi:
            self.add_error('duree_mois', f"{maxi} mois au plus.")
        return cd


class DecisionAssistantForm(DecisionForm):
    date_debut = forms.DateField(label="Agrément à partir du", required=False)
    places = forms.IntegerField(label="Places", required=False, min_value=1)
    derogation = forms.CharField(label="Motif de la dérogation au nombre de places", required=False, max_length=250)
    sans_limite = forms.BooleanField(label="Sans limitation de durée (diplôme d'État)", required=False)

    def choix_possibles(self):
        return {'INSTRUCTION': (AGREE, REFUSE), AGREE: (AGREE, 'SUSPENDU', RETIRE, 'FIN'),
                'SUSPENDU': (AGREE, RETIRE, 'FIN')}.get(self.dossier.statut, ())

    def clean(self):
        cd = super().clean()
        if cd.get('statut') == AGREE:
            for champ in ('date_debut', 'places'):
                if not cd.get(champ) and champ not in self.errors:
                    self.add_error(champ, "À renseigner pour un agrément.")
            faites = set(self.dossier.etapes.values_list('type_etape', flat=True))
            if cd.get('sans_limite') and ('DIPLOME' not in faites or (
                    self.dossier.statut == INSTRUCTION and 'RENOUVELLEMENT' not in faites)):
                self.add_error('sans_limite', "Seulement au renouvellement, une fois le diplôme obtenu : notez d'abord ces deux "
                                              "étapes. Un premier agrément dure cinq ans (art. D. 421-22 du CASF).")
            maxi = normes.valeur('AF_PLACES', timezone.localdate())
            if (cd.get('places') or 0) > maxi and not cd.get('derogation', '').strip():
                self.add_error('derogation', f"Au-delà de {maxi} places, indiquez le motif de la dérogation.")
        return cd


class DecisionCandidatureForm(DecisionForm):
    avis_commission = forms.ChoiceField(label="Avis de la commission", required=False,
                                        choices=[('', "Sans passage en commission")] + CandidatureAdoption.AVIS,
                                        help_text="Obligatoire pour un agrément. Prévu aussi avant un refus ou un retrait, sauf "
                                                  "condamnation (art. L. 133-6 du CASF).")
    date_commission = forms.DateField(label="Commission du", required=False)

    def choix_possibles(self):
        return {'INSTRUCTION': (AGREE, REFUSE, 'ABANDON'), AGREE: (RETIRE, 'ABANDON')}.get(self.dossier.statut, ())

    def clean(self):
        cd = super().clean()
        if cd.get('avis_commission') and not cd.get('date_commission') and 'date_commission' not in self.errors:
            self.add_error('date_commission', "Indiquez la date de la commission.")
        return cd


class DecisionPupilleForm(DecisionForm):
    candidature = forms.ModelChoiceField(label="Candidature retenue (placement)", required=False,
                                         queryset=CandidatureAdoption.objects.none())
    personne_accueillante = forms.BooleanField(label="Adoption par la personne à qui l'enfant est déjà confié (sans agrément)",
                                               required=False)

    def choix_possibles(self):
        return {'PROVISOIRE': ('ADMIS', 'RESTITUE'), 'ADMIS': ('PLACE', 'RESTITUE', 'FIN'),
                'PLACE': ('ADOPTE', 'ADMIS', 'FIN')}.get(self.dossier.statut, ())

    def preparer(self):
        if self.dossier.statut == 'ADMIS':
            self.fields['statut'].help_text = "Le placement demande l'accord du conseil de famille."
            self.fields['candidature'].queryset = CandidatureAdoption.objects.filter(statut=AGREE)
        else:
            del self.fields['candidature'], self.fields['personne_accueillante']
        if self.dossier.statut == 'PLACE':
            self.fields['statut'].choices = [(c, "Placement interrompu, reste pupille" if c == 'ADMIS' else n)
                                             for c, n in self.fields['statut'].choices]

    def clean(self):
        cd = super().clean()
        cd.setdefault('candidature', None)
        return cd


# ---------------------------------------------------------------------- étapes
def form_etape(modele):
    class EtapeForm(forms.ModelForm):
        class Meta:
            model = modele
            fields = ['type_etape', 'date', 'commentaire']
            widgets = {'commentaire': forms.Textarea(attrs={'rows': 2})}

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.fields['type_etape'].choices = [('', "- Choisir une option -")] + modele.TYPES    # « Décision » est automatique
            _dates(self)

        def clean_date(self):
            d = self.cleaned_data['date']
            if d > timezone.localdate():
                raise forms.ValidationError("Notez une étape une fois réalisée (date du jour ou passée).")
            return d
    return EtapeForm


EtapeAssistantForm = form_etape(EtapeAssistant)
EtapeCandidatureForm = form_etape(EtapeCandidature)
EtapePupilleForm = form_etape(EtapePupille)
