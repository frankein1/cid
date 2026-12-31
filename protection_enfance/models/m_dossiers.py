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

# protection_enfance/models/m_dossiers.py
"""
Dossiers de l'aide sociale à l'enfance autres que les mesures : demandes de jeunes majeurs, assistants familiaux,
candidatures à l'adoption, pupilles de l'État. Échéances et points d'attention : services/dossiers.py ; règles : normes.py.
"""
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from .m_generique import generate_numero

CAP_ACCUEIL_FAMILIAL = 'af_gerer'
CAP_ADOPTION = 'adoption_gerer'

INSTRUCTION, AGREE, REFUSE, RETIRE = 'INSTRUCTION', 'AGREE', 'REFUSE', 'RETIRE'


class DossierASE(models.Model):
    PREFIXE = ''
    BADGES = {}
    numero = models.CharField(max_length=20, unique=True, editable=False)
    notes = models.TextField("Notes", blank=True)
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='+', editable=False)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.numero:
            self.numero = generate_numero(self.PREFIXE)
        super().save(*args, **kwargs)

    @property
    def badge(self):
        return self.BADGES.get(self.statut, 'bg-gray-100 text-gray-700')


class Etape(models.Model):
    """Étape datée d'un dossier. Les décisions y sont inscrites automatiquement et restent."""
    date = models.DateField()
    commentaire = models.TextField(blank=True)
    auteur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                               related_name='+')

    class Meta:
        abstract = True
        ordering = ('-date', '-id')

    def __str__(self):
        return f"{self.get_type_etape_display()} – {self.date:%d/%m/%Y}"


# ---------------------------------------------------------------------- jeunes majeurs
BESOINS = [
    ('RESSOURCES', "Ressources financières"), ('LOGEMENT', "Logement ou hébergement"),
    ('EMPLOI', "Emploi, formation, insertion"), ('SOINS', "Soins"),
    ('DEMARCHES', "Démarches administratives"), ('SOCIO_EDUCATIF', "Accompagnement socio-éducatif"),
]


class DemandeJeuneMajeur(DossierASE):
    PREFIXE = 'JM'
    STATUTS = [('INSTRUCTION', "En instruction"), ('ACCORDEE', "Accordée"), ('REFUSEE', "Refusée"),
               ('SANS_SUITE', "Sans suite (demande retirée)")]
    BADGES = {'INSTRUCTION': 'bg-amber-100 text-amber-800', 'ACCORDEE': 'bg-green-100 text-green-800',
              'REFUSEE': 'bg-red-100 text-red-800'}
    jeune = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.PROTECT,
                              related_name='demandes_jeune_majeur')
    date_demande = models.DateField("Date de la demande")
    ase_avant_majorite = models.BooleanField("Confié à l'ASE avant sa majorité", default=False)
    emancipe = models.BooleanField("Mineur émancipé", default=False)
    ressources_insuffisantes = models.BooleanField("Ressources insuffisantes", default=False)
    soutien_insuffisant = models.BooleanField("Soutien familial insuffisant", default=False)
    oqtf = models.BooleanField("Obligation de quitter le territoire en cours", default=False)
    besoins = models.JSONField("Besoins à couvrir", default=list, blank=True)
    projet = models.TextField("Projet d'accès à l'autonomie", blank=True)
    mds = models.ForeignKey('mds.MDS', on_delete=models.PROTECT, related_name='+', verbose_name="MDS en charge")
    referent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='+', verbose_name="Référent")
    statut = models.CharField(max_length=12, choices=STATUTS, default='INSTRUCTION', editable=False)
    date_decision = models.DateField("Date de la décision", null=True, blank=True, editable=False)
    motif_decision = models.TextField("Motif", blank=True, editable=False)
    mesure = models.OneToOneField('protection_enfance.MesureProtection', on_delete=models.SET_NULL, null=True,
                                  blank=True, editable=False, related_name='demande_jeune_majeur')

    class Meta:
        ordering = ('-date_demande', '-id')
        verbose_name = "Demande de jeune majeur"
        verbose_name_plural = "Demandes de jeunes majeurs"

    def __str__(self):
        return f"{self.numero} – {self.jeune.prenom} {self.jeune.nom.upper()}"

    @property
    def besoins_libelles(self):
        return ", ".join(libelle for code, libelle in BESOINS if code in (self.besoins or []))


# ---------------------------------------------------------------------- assistants familiaux
class AssistantFamilial(DossierASE):
    PREFIXE = 'AF'
    STATUTS = [(INSTRUCTION, "Agrément en instruction"), (AGREE, "Agréé"), (REFUSE, "Refusé"),
               ('SUSPENDU', "Agrément suspendu"), (RETIRE, "Agrément retiré"), ('FIN', "Fin d'activité")]
    BADGES = {INSTRUCTION: 'bg-amber-100 text-amber-800', AGREE: 'bg-green-100 text-green-800',
              'SUSPENDU': 'bg-red-100 text-red-800', RETIRE: 'bg-red-100 text-red-800', REFUSE: 'bg-red-100 text-red-800'}
    TYPES = [('COMPLET', "Accueil permanent"), ('RELAIS', "Accueils relais seulement (loi de 2026)")]
    nom = models.CharField(max_length=100)
    prenom = models.CharField("Prénom", max_length=100)
    date_naissance = models.DateField("Date de naissance", null=True, blank=True)
    adresse = models.CharField(max_length=250, blank=True)
    code_postal = models.CharField("Code postal", max_length=10, blank=True)
    ville = models.CharField(max_length=100, blank=True)
    telephone = models.CharField("Téléphone", max_length=30, blank=True)
    email = models.EmailField("Courriel", blank=True)
    employeur = models.CharField(max_length=200, blank=True, help_text="Département ou association.")
    type_agrement = models.CharField("Type d'agrément", max_length=10, choices=TYPES, default='COMPLET')
    date_demande = models.DateField("Demande reçue le")
    date_dossier_complet = models.DateField("Dossier complet le", null=True, blank=True,
                                            help_text="Point de départ du délai de décision.")
    instruction_prolongee = models.BooleanField("Instruction prolongée par décision motivée", default=False)
    statut = models.CharField(max_length=12, choices=STATUTS, default=INSTRUCTION, editable=False)
    date_decision = models.DateField("Date de la décision", null=True, blank=True, editable=False)
    date_debut = models.DateField("Agrément à partir du", null=True, blank=True, editable=False)
    date_fin = models.DateField("Agrément jusqu'au", null=True, blank=True, editable=False)
    sans_limite = models.BooleanField("Agrément sans limitation de durée (diplôme)", default=False, editable=False)
    places = models.PositiveSmallIntegerField("Places", null=True, blank=True, editable=False)
    derogation = models.CharField("Dérogation au nombre de places", max_length=250, blank=True, editable=False)

    class Meta:
        ordering = ('nom', 'prenom')
        verbose_name = "Assistant familial"
        verbose_name_plural = "Assistants familiaux"

    def __str__(self):
        return f"{self.nom.upper()} {self.prenom} ({self.numero})"

    def accueils_en_cours(self):
        """Une fois par enfant : un relais et un accueil principal chez la même personne ne comptent pas double."""
        from django.utils import timezone
        j = timezone.localdate()
        return self.accueils.filter(date_debut__lte=j, mesure__statut='EN_COURS').filter(
            models.Q(date_fin__isnull=True) | models.Q(date_fin__gte=j)).select_related('mesure__enfant')

    def places_occupees(self):
        """Enfants accueillis à titre permanent ; un relais ne prend pas de place (L. 421-5), sauf agrément de relais."""
        qs = self.accueils_en_cours()
        if self.type_agrement != 'RELAIS':
            qs = qs.exclude(type_lieu='ACCUEIL_RELAIS')
        return len({x.mesure.enfant_id for x in qs})


class EtapeAssistant(Etape):
    TYPES = [('ENTRETIEN', "Entretien"), ('VISITE', "Visite au domicile"), ('HONORABILITE', "Contrôle d'honorabilité"),
             ('STAGE', "Stage préparatoire réalisé"), ('FORMATION', "Formation suivie"), ('DIPLOME', "Diplôme d'État obtenu"),
             ('CONTROLE', "Contrôle périodique des conditions d'accueil"), ('RENOUVELLEMENT', "Demande de renouvellement"),
             ('COMMISSION', "Avis de la commission consultative paritaire"), ('AUTRE', "Autre")]
    AUTO = [('DECISION', "Décision")]
    dossier = models.ForeignKey(AssistantFamilial, on_delete=models.CASCADE, related_name='etapes')
    type_etape = models.CharField("Étape", max_length=15, choices=TYPES + AUTO)

    class Meta(Etape.Meta):
        verbose_name = "Étape (assistant familial)"
        verbose_name_plural = "Étapes (assistants familiaux)"


# ---------------------------------------------------------------------- adoption
class CandidatureAdoption(DossierASE):
    PREFIXE = 'ADO'
    STATUTS = [(INSTRUCTION, "En instruction"), (AGREE, "Agrément en cours"), (REFUSE, "Refusé"),
               (RETIRE, "Agrément retiré"), ('CADUC', "Terminé (enfant arrivé)"), ('ABANDON', "Projet abandonné")]
    BADGES = {INSTRUCTION: 'bg-amber-100 text-amber-800', AGREE: 'bg-green-100 text-green-800',
              REFUSE: 'bg-red-100 text-red-800', RETIRE: 'bg-red-100 text-red-800'}
    SITUATIONS = [('SEUL', "Personne seule"), ('MARIES', "Couple marié"), ('PACS', "Partenaires de Pacs"),
                  ('CONCUBINS', "Concubins")]
    ORIGINES = [('INDIFFERENT', "France ou étranger"), ('FRANCE', "France"), ('ETRANGER', "Étranger")]
    AVIS = [('FAVORABLE', "Favorable"), ('DEFAVORABLE', "Défavorable"), ('COMPLEMENT', "Complément demandé")]
    situation = models.CharField(max_length=10, choices=SITUATIONS)
    nom = models.CharField("Nom", max_length=100)
    prenom = models.CharField("Prénom", max_length=100)
    date_naissance = models.DateField("Date de naissance")
    nom_2 = models.CharField("Nom du second candidat", max_length=100, blank=True)
    prenom_2 = models.CharField("Prénom du second candidat", max_length=100, blank=True)
    date_naissance_2 = models.DateField("Date de naissance du second candidat", null=True, blank=True)
    vie_commune_depuis = models.DateField("Vie commune depuis le", null=True, blank=True)
    adresse = models.CharField(max_length=250, blank=True)
    code_postal = models.CharField("Code postal", max_length=10, blank=True)
    ville = models.CharField(max_length=100, blank=True)
    telephone = models.CharField("Téléphone", max_length=30, blank=True)
    email = models.EmailField("Courriel", blank=True)
    origine = models.CharField("Projet : pays", max_length=12, choices=ORIGINES, default='INDIFFERENT')
    nombre_enfants = models.PositiveSmallIntegerField("Projet : nombre d'enfants", default=1,
                                                      validators=[MinValueValidator(1)])
    age_min = models.PositiveSmallIntegerField("Projet : âge de l'enfant, de (ans)", default=0)
    age_max = models.PositiveSmallIntegerField("Projet : âge de l'enfant, à (ans)", default=5)
    projet = models.TextField("Notice : description du projet", blank=True)
    date_demande = models.DateField("Demande reçue le")
    date_information = models.DateField("Information remise le", null=True, blank=True)
    date_confirmation = models.DateField("Demande confirmée le", null=True, blank=True,
                                         help_text="Point de départ du délai de décision.")
    statut = models.CharField(max_length=12, choices=STATUTS, default=INSTRUCTION, editable=False)
    avis_commission = models.CharField("Avis de la commission", max_length=12, choices=AVIS, blank=True, editable=False)
    date_commission = models.DateField("Commission du", null=True, blank=True, editable=False)
    date_decision = models.DateField("Date de la décision", null=True, blank=True, editable=False)
    date_fin = models.DateField("Agrément jusqu'au", null=True, blank=True, editable=False)

    class Meta:
        ordering = ('-date_demande', '-id')
        verbose_name = "Candidature à l'adoption"
        verbose_name_plural = "Candidatures à l'adoption"

    def __str__(self):
        return f"{self.numero} – {self.candidats}"

    @property
    def candidats(self):
        un = f"{self.prenom} {self.nom.upper()}"
        return f"{un} et {self.prenom_2} {self.nom_2.upper()}" if self.nom_2 else un


class EtapeCandidature(Etape):
    TYPES = [('REUNION', "Réunion d'information"), ('PREPARATION', "Préparation des candidats"),
             ('SOCIALE', "Évaluation sociale"), ('PSYCHOLOGIQUE', "Évaluation psychologique"),
             ('HONORABILITE', "Contrôle d'honorabilité"), ('CONFIRMATION', "Confirmation annuelle du projet"),
             ('ENTRETIEN', "Entretien de la deuxième année"), ('NOTICE', "Révision de la notice"),
             ('RECOURS', "Recours"), ('ARRIVEE', "Arrivée de l'enfant au foyer"), ('AUTRE', "Autre")]
    AUTO = [('DECISION', "Décision")]
    dossier = models.ForeignKey(CandidatureAdoption, on_delete=models.CASCADE, related_name='etapes')
    type_etape = models.CharField("Étape", max_length=15, choices=TYPES + AUTO)

    class Meta(Etape.Meta):
        verbose_name = "Étape (candidature à l'adoption)"
        verbose_name_plural = "Étapes (candidatures à l'adoption)"


# ---------------------------------------------------------------------- pupilles
class Pupille(DossierASE):
    PREFIXE = 'PUP'
    CAS = [('1', "1° Filiation non établie ou inconnue"), ('2', "2° Remis par les personnes ayant qualité pour consentir à l'adoption"),
           ('3', "3° Remis par un seul des deux parents"), ('4', "4° Orphelin, sans tutelle organisée"),
           ('5', "5° Retrait total de l'autorité parentale"), ('6', "6° Délaissement déclaré par le tribunal")]
    STATUTS = [('PROVISOIRE', "Pupille à titre provisoire"), ('ADMIS', "Admis"), ('PLACE', "Placé en vue d'adoption"),
               ('ADOPTE', "Adopté"), ('RESTITUE', "Restitué à sa famille"), ('FIN', "Fin de la tutelle")]
    BADGES = {'PROVISOIRE': 'bg-amber-100 text-amber-800', 'ADMIS': 'bg-blue-100 text-blue-800',
              'PLACE': 'bg-purple-100 text-purple-800', 'ADOPTE': 'bg-green-100 text-green-800'}
    enfant = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.PROTECT, related_name='dossiers_pupille')
    cas = models.CharField("Cas d'admission", max_length=1, choices=CAS)
    date_recueil = models.DateField("Procès-verbal ou décision définitive du", help_text="Point de départ des délais.")
    tuteur = models.CharField("Tuteur (représentant de l'État)", max_length=200, blank=True)
    projet_vie = models.TextField("Projet de vie", blank=True)
    mds = models.ForeignKey('mds.MDS', on_delete=models.PROTECT, null=True, blank=True, related_name='+',
                            verbose_name="MDS qui suit l'enfant")
    statut = models.CharField(max_length=12, choices=STATUTS, default='PROVISOIRE', editable=False)
    date_arrete = models.DateField("Arrêté d'admission du", null=True, blank=True, editable=False)
    candidature = models.ForeignKey(CandidatureAdoption, on_delete=models.PROTECT, null=True, blank=True,
                                    related_name='pupilles', editable=False)
    date_placement = models.DateField("Placé en vue d'adoption le", null=True, blank=True, editable=False)
    date_fin = models.DateField("Fin le", null=True, blank=True, editable=False)

    class Meta:
        ordering = ('-date_recueil', '-id')
        verbose_name = "Pupille de l'État"
        verbose_name_plural = "Pupilles de l'État"

    def __str__(self):
        return f"{self.numero} – {self.enfant.prenom} {self.enfant.nom.upper()}"


class EtapePupille(Etape):
    TYPES = [('NOTIFICATION', "Notification de l'arrêté reçue"), ('INTERET', "Manifestation d'intérêt d'un proche"),
             ('BILAN', "Bilan médical, psychologique et social"), ('CONSEIL', "Conseil de famille"),
             ('AUDITION', "Enfant entendu"), ('ACCORD_CONSEIL', "Accord du conseil de famille à l'adoption"),
             ('ACCORD_ENFANT', "Consentement de l'enfant de plus de 13 ans"), ('AVIS_ADHOC', "Avis de l'administrateur ad hoc (enfant hors d'état de consentir)"),
             ('RECOURS', "Recours"), ('FIN_RECOURS', "Fin du recours (décision définitive)"),
             ('SUIVI', "Suivi du placement en vue d'adoption"), ('AUTRE', "Autre")]
    AUTO = [('DECISION', "Décision")]
    dossier = models.ForeignKey(Pupille, on_delete=models.CASCADE, related_name='etapes')
    type_etape = models.CharField("Étape", max_length=15, choices=TYPES + AUTO)

    class Meta(Etape.Meta):
        verbose_name = "Étape (pupille)"
        verbose_name_plural = "Étapes (pupilles)"
