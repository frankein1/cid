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

# protection_enfance/models/m_mesure.py
"""
Registre des mesures de protection de l'enfance : une mesure = un enfant.

  - administratives : TISF, AED, accueil provisoire, accueil d'un jeune majeur (avec l'accord des parents ou du jeune) ;
  - judiciaires : AEMO, placement (décidés par le juge des enfants ou, en urgence, par le parquet).

Une mesure « à compléter » vient d'une IP : la décision est prise, les dates restent à saisir. Un renouvellement est
une nouvelle mesure reliée à la précédente (une décision = une ligne). Les lieux d'accueil successifs sont gardés.
Les échéances sont calculées dans services/mesures.py, avec les règles légales de normes.py et les choix
locaux de ParametresEnfance.
"""
from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from .m_generique import generate_numero

CAP_PILOTER_ASE = 'ase_piloter'      # cadre de MDS : ouvrir, modifier, terminer les mesures de sa MDS
CAP_REFERENT_ASE = 'ase_referent'    # professionnel pouvant être référent de toutes les mesures (PMI)
CAP_PIEF = 'ip_pief'                 # inspecteur enfance famille : toutes les mesures

TISF, AED, ACCUEIL_PROVISOIRE, JEUNE_MAJEUR = 'TISF', 'AED', 'ACCUEIL_PROVISOIRE', 'JEUNE_MAJEUR'
AEMO, PLACEMENT = 'AEMO', 'PLACEMENT'
TYPES = [
    ("Mesures administratives", [
        (TISF, "TISF (technicien de l'intervention sociale et familiale)"),
        (AED, "Aide éducative à domicile (AED)"),
        (ACCUEIL_PROVISOIRE, "Accueil provisoire"),
        (JEUNE_MAJEUR, "Accueil d'un jeune majeur"),
    ]),
    ("Mesures judiciaires", [
        (AEMO, "Action éducative en milieu ouvert (AEMO)"),
        (PLACEMENT, "Placement judiciaire"),
    ]),
]
# Mission par nature de mesure, confiée agent par agent (core/missions.py)
CAP_PAR_TYPE = {TISF: 'ase_tisf', AED: 'ase_aed', AEMO: 'ase_aemo', ACCUEIL_PROVISOIRE: 'ase_accueil',
                PLACEMENT: 'ase_accueil', JEUNE_MAJEUR: 'ase_jeune_majeur'}
CAPS_REFERENT = tuple(dict.fromkeys((CAP_REFERENT_ASE, *CAP_PAR_TYPE.values())))


def referent_possible(user, type_mesure):
    """L'agent peut-il être désigné référent d'une mesure de cette nature ?"""
    return user.a_la_capacite(CAP_REFERENT_ASE) or user.a_la_capacite(CAP_PAR_TYPE.get(type_mesure, CAP_REFERENT_ASE))


JUDICIAIRES = (AEMO, PLACEMENT)
AVEC_ACCUEIL = (ACCUEIL_PROVISOIRE, JEUNE_MAJEUR, PLACEMENT)

A_COMPLETER, EN_COURS, TERMINEE = 'A_COMPLETER', 'EN_COURS', 'TERMINEE'
STATUTS_MESURE = [(A_COMPLETER, "À compléter"), (EN_COURS, "En cours"), (TERMINEE, "Terminée")]
BADGES_MESURE = {A_COMPLETER: 'bg-amber-100 text-amber-800', EN_COURS: 'bg-blue-100 text-blue-800',
                 TERMINEE: 'bg-gray-100 text-gray-600'}

ACCORDS = [
    ('DEUX', "Les deux parents (ou tous les titulaires de l'autorité parentale)"),
    ('SEUL_TITULAIRE', "Le seul titulaire de l'autorité parentale"),
    ('UN_SUR_DEUX', "Un seul des deux titulaires (loi de 2026 : l'autre peut s'opposer)"),
    ('JEUNE', "Le jeune majeur lui-même"),
]
MOTIFS_FIN = [
    ('ECHEANCE', "Fin de la mesure à son terme"),
    ('RENOUVELLEMENT', "Renouvelée"),
    ('RETOUR_FAMILLE', "Retour en famille"),
    ('AUTRE_MESURE', "Remplacée par une autre mesure"),
    ('MAINLEVEE', "Mainlevée par le juge"),
    ('MAJORITE', "Majorité"),
    ('ADOPTION', "Adoption ou admission comme pupille de l'État"),
    ('DEPART', "Départ dans un autre département"),
    ('FIN_ACCORD', "Fin de l'accord des parents ou du jeune"),
    ('AUTRE', "Autre"),
]


class MesureProtection(models.Model):
    numero = models.CharField(max_length=20, unique=True, editable=False)
    enfant = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.PROTECT,
                               related_name='mesures_protection')
    type_mesure = models.CharField("Mesure", max_length=20, choices=TYPES)
    statut = models.CharField(max_length=12, choices=STATUTS_MESURE, default=A_COMPLETER)
    ip = models.ForeignKey('protection_enfance.InformationPreoccupante', on_delete=models.SET_NULL, null=True,
                           blank=True, related_name='mesures', verbose_name="Information préoccupante d'origine")
    precedente = models.OneToOneField('self', on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='suivante', verbose_name="Mesure renouvelée")

    # Décision
    date_decision = models.DateField("Date de la décision", null=True, blank=True)
    decidee_par = models.CharField("Décidée par", max_length=150, blank=True,
                                help_text="Ex. : inspecteur enfance famille, juge des enfants, parquet.")
    reference_decision = models.CharField("Référence de la décision", max_length=100, blank=True)
    accord_parents = models.CharField("Accord", max_length=15, choices=ACCORDS, blank=True,
                                      help_text="Mesures administratives : qui a donné son accord écrit.")
    date_information_parent = models.DateField(
        "Autre parent informé le", null=True, blank=True,
        help_text="Si un seul des deux titulaires a donné son accord : date à laquelle l'autre a été informé.")
    en_urgence = models.BooleanField("Décidée en urgence", default=False)
    renforcee = models.BooleanField("AEMO renforcée ou intensifiée", default=False)
    motivation_renouvellement = models.TextField(
        "Motif du renouvellement", blank=True,
        help_text="Loi de 2026 : le renouvellement d'un placement est spécialement motivé.")

    # Période
    date_debut = models.DateField("Début", null=True, blank=True)
    date_fin_prevue = models.DateField("Fin prévue", null=True, blank=True)
    date_fin_reelle = models.DateField("Fin réelle", null=True, blank=True)
    motif_fin = models.CharField("Motif de fin", max_length=15, choices=MOTIFS_FIN, blank=True)

    # Suivi
    mds = models.ForeignKey('mds.MDS', on_delete=models.PROTECT, null=True, blank=True,
                            related_name='mesures_protection', verbose_name="MDS en charge")
    referent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='mesures_referees', verbose_name="Référent")
    service_executant = models.CharField("Service qui exerce la mesure", max_length=200, blank=True,
                                         help_text="Ex. : association habilitée, service de la MDS.")
    objectifs = models.TextField("Objectifs", blank=True)

    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='mesures_creees')
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-date_debut', '-id')
        verbose_name = "Mesure de protection"
        verbose_name_plural = "Mesures de protection"

    def __str__(self):
        return f"{self.numero} – {self.get_type_mesure_display()}"

    def save(self, *args, **kwargs):
        if not self.numero:
            self.numero = generate_numero("MESURE")
        super().save(*args, **kwargs)

    @property
    def badge(self):
        return BADGES_MESURE.get(self.statut, '')

    @property
    def judiciaire(self):
        return self.type_mesure in JUDICIAIRES

    @property
    def avec_accueil(self):
        return self.type_mesure in AVEC_ACCUEIL

    @property
    def accueil_actuel(self):
        aujourdhui = timezone.localdate()
        return next((a for a in self.accueils.all()
                     if a.date_debut <= aujourdhui and (a.date_fin is None or a.date_fin >= aujourdhui)), None)

    # ------------------------------------------------------------------ droits
    def peut_gerer(self, user):
        """Ouvrir, modifier, renouveler, terminer : inspecteur, ou cadre de la MDS en charge."""
        if user.is_superuser or user.a_la_capacite(CAP_PIEF):
            return True
        return user.a_la_capacite(CAP_PILOTER_ASE) and bool(self.mds) and user.a_acces_mds(self.mds)

    def peut_suivre(self, user):
        """Noter le suivi et les lieux d'accueil : référent, cadre ou inspecteur."""
        return (user.pk is not None and user.pk == self.referent_id) or self.peut_gerer(user)

    def peut_voir(self, user):
        return user.is_authenticated and self.peut_suivre(user)

    @classmethod
    def visibles_par(cls, user):
        qs = cls.objects.all()
        if user.is_superuser or user.a_la_capacite(CAP_PIEF):
            return qs
        filtre = Q(referent=user)
        if user.a_la_capacite(CAP_PILOTER_ASE):
            from mds.models import UserMDSProfile
            filtre |= Q(mds_id__in=UserMDSProfile.objects.filter(user=user, actif=True).values('mds_id'))
        return qs.filter(filtre)


TYPES_LIEU = [
    ('AUTRE_PARENT', "Autre parent"),
    ('FAMILLE', "Membre de la famille"),
    ('TIERS', "Tiers digne de confiance"),
    ('DURABLE_BENEVOLE', "Accueil durable et bénévole"),
    ('ASSISTANT_FAMILIAL', "Assistant familial"),
    ('ACCUEIL_RELAIS', "Accueil relais"),
    ('VILLAGE_ENFANTS', "Village d'enfants"),
    ('MECS', "Maison d'enfants à caractère social (MECS)"),
    ('FOYER', "Foyer de l'enfance, pouponnière"),
    ('MERE_ENFANT', "Centre parental ou maternel"),
    ('LIEU_VIE', "Lieu de vie et d'accueil"),
    ('MEDICO_SOCIAL', "Établissement médico-social"),
    ('AUTONOMIE', "Logement autonome, semi-autonomie"),
    ('AUTRE', "Autre"),
]


class LieuAccueil(models.Model):
    """Lieux d'accueil successifs d'un enfant pendant une mesure."""
    mesure = models.ForeignKey(MesureProtection, on_delete=models.CASCADE, related_name='accueils')
    type_lieu = models.CharField("Type d'accueil", max_length=20, choices=TYPES_LIEU)
    designation = models.CharField("Établissement ou personne", max_length=200)
    assistant = models.ForeignKey('protection_enfance.AssistantFamilial', on_delete=models.PROTECT, null=True, blank=True,
                                  related_name='accueils', verbose_name="Assistant familial agréé")
    code_postal = models.CharField("Code postal", max_length=10, blank=True)
    ville = models.CharField(max_length=100, blank=True)
    date_debut = models.DateField("Arrivée")
    date_fin = models.DateField("Départ", null=True, blank=True)
    date_avis_departement = models.DateField(
        "Autre Département prévenu le", null=True, blank=True,
        help_text="Accueil hors du département : date de l'avis envoyé au Département d'accueil.")
    saisi_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='+')

    class Meta:
        ordering = ('-date_debut', '-id')
        verbose_name = "Lieu d'accueil"
        verbose_name_plural = "Lieux d'accueil"

    def __str__(self):
        return f"{self.get_type_lieu_display()} – {self.designation}"

    @property
    def departement(self):
        cp = (self.code_postal or '').strip().upper()
        if cp[:2] in ('97', '98'):
            return cp[:3]
        if cp[:2] == '20':                     # Corse : 200xx et 201xx = 2A, 202xx et 206xx = 2B
            return '2A' if cp[:3] in ('200', '201') else '2B'
        return cp[:2]

    @property
    def hors_departement(self):
        """Code du Département non réglé (Identité du Département) ou code postal absent : pas d'alerte."""
        from core.identite import identite
        code = (identite().code or '').strip().upper()
        if not code or not self.departement:
            return False
        # Collectivité de Corse : « 2A », « 2B » ou « 20 » désignent le même territoire
        def cle(c):
            return '20' if c in ('2A', '2B', '20') else c
        return cle(self.departement) != cle(code)


PPE, RAPPORT, ENTOURAGE = 'PPE', 'RAPPORT', 'ENTOURAGE'
TYPES_SUIVI = [
    (PPE, "Projet pour l'enfant établi ou actualisé"),
    (RAPPORT, "Rapport de situation"),
    (ENTOURAGE, "Évaluation de l'entourage transmise au juge"),
    ('SYNTHESE', "Réunion de synthèse"),
    ('AUDIENCE', "Audience"),
    ('VISITE', "Visite, rencontre avec l'enfant ou la famille"),
    ('ENT_MAJORITE', "Entretien avant la majorité"),
    ('ENT_SORTIE', "Entretien après la sortie"),
    ('AUTRE', "Autre"),
]


class SuiviMesure(models.Model):
    """Étape du suivi. Le projet pour l'enfant, le rapport et l'évaluation de l'entourage font avancer les échéances."""
    mesure = models.ForeignKey(MesureProtection, on_delete=models.CASCADE, related_name='suivis')
    type_suivi = models.CharField("Étape", max_length=12, choices=TYPES_SUIVI)
    date = models.DateField()
    commentaire = models.TextField(blank=True)
    auteur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                               related_name='+')

    class Meta:
        ordering = ('-date', '-id')
        verbose_name = "Suivi d'une mesure"
        verbose_name_plural = "Suivi des mesures"

    def __str__(self):
        return f"{self.get_type_suivi_display()} – {self.date:%d/%m/%Y}"


class HistoriqueMesure(models.Model):
    """Journal d'une mesure (qui a fait quoi, quand)."""
    mesure = models.ForeignKey(MesureProtection, on_delete=models.CASCADE, related_name='historique')
    action = models.CharField(max_length=200)
    commentaire = models.TextField(blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                             related_name='+')
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-date', '-id')
        verbose_name = "Historique d'une mesure"
        verbose_name_plural = "Historique des mesures"

    def __str__(self):
        return f"{self.mesure.numero} – {self.action}"
