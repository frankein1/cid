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

# planning/models.py

from datetime import time, datetime
from django.db import models, transaction
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db.models import Q

from mds.models import UserMDSProfile, HoraireMDS


class ConfigurationPlanning(models.Model):
    cle = models.CharField(max_length=100, unique=True)
    valeur = models.TextField()
    type_valeur = models.CharField(
        max_length=20,
        choices=[
            ('STRING', 'Chaîne'),
            ('INTEGER', 'Entier'),
            ('BOOLEAN', 'Booléen'),
            ('JSON', 'JSON'),
            ('TIME', 'Heure'),
        ]
    )
    description = models.TextField(blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['cle']

    def __str__(self):
        return f"{self.cle} = {self.valeur}"

    @classmethod
    def get_valeur(cls, cle, default=None):
        try:
            config = cls.objects.get(cle=cle)
            if config.type_valeur == 'INTEGER':
                return int(config.valeur)
            elif config.type_valeur == 'BOOLEAN':
                return config.valeur.lower() in ('true', '1', 'yes', 'oui')
            elif config.type_valeur == 'JSON':
                import json
                return json.loads(config.valeur)
            elif config.type_valeur == 'TIME':
                try:
                    return datetime.strptime(config.valeur, '%H:%M').time()
                except ValueError:
                    return default
            return config.valeur
        except cls.DoesNotExist:
            return default


# -----------------------------------------------------------------------------
# Agenda unifié : un rendez-vous = une NATURE (ce qu'on fait) × un DOMAINE (pour qui)
# -----------------------------------------------------------------------------
NATURES_RDV = [
    ('PERMANENCE', 'Permanence'),
    ('VAD', 'Visite à domicile'),
    ('HORS_PERMANENCE', 'Hors permanence'),
    ('PARTENAIRE', 'Rendez-vous partenaire'),
    ('TELEPHONIQUE', 'Téléphonique'),
    ('REUNION', 'Réunion'),
    ('AUTRE', 'Autre'),
]
DOMAINES_RDV = [
    ('SOCIAL', 'Social'),
    ('IP', 'IP'),
    ('ENFANCE', 'Enfance'),
    ('INSERTION', 'Insertion'),
    ('INSTITUTIONNEL', 'Institutionnel'),
]
# Rendez-vous comptés comme réalisés pour l'agent (une VAD porte close compte : il s'est déplacé)
STATUTS_REALISES = ('VENU_RECU', 'VAD_ABSENT')
STATUTS_ANNULES = ('ANNULE_USAGER', 'REPORT_USAGER', 'ANNULE_MDS', 'REPORT_MDS', 'ABSENT', 'VENU_NON_RECU')

# Ancien champ type_rdv → (nature, domaine)
CORRESPONDANCE_TYPE_RDV = {
    'PERMANENCE': ('PERMANENCE', 'SOCIAL'),
    'IP': ('HORS_PERMANENCE', 'IP'),
    'ENFANCE': ('HORS_PERMANENCE', 'ENFANCE'),
    'HORS_PERMANENCE': ('HORS_PERMANENCE', 'SOCIAL'),
    'TELEPHONIQUE': ('TELEPHONIQUE', 'SOCIAL'),
    'VISITE_DOMICILE': ('VAD', 'SOCIAL'),
    'AUTRE': ('AUTRE', 'SOCIAL'),
}


class CreneauRdv(models.Model):
    TYPE_RDV_CHOICES = [
    ('PERMANENCE', 'Permanence'),
    ('IP', 'Information préoccupante'),
    ('ENFANCE', 'Enfance'),
    ('HORS_PERMANENCE', 'Hors permanence'),
    ('TELEPHONIQUE', 'Téléphonique'),
    ('VISITE_DOMICILE', 'Visite à domicile'),
    ('AUTRE', 'Autre'),
    ]

    STATUT_RDV_CHOICES = [
        ('DISPONIBLE', 'Disponible'),
        ('RESERVE', 'Réservé'),
        ('VENU_RECU', 'Venu et reçu'),
        ('VENU_NON_RECU', 'Venu non reçu'),
        ('ANNULE_USAGER', 'Annulé par usager'),
        ('REPORT_USAGER', 'Reporté par usager'),
        ('ANNULE_MDS', 'Annulé par MDS'),
        ('REPORT_MDS', 'Reporté par MDS'),
        ('ABSENT', 'Absent'),
        ('VAD_ABSENT', 'VAD – usager absent'),
    ]

    date = models.DateField()
    heure_debut = models.TimeField()
    heure_fin = models.TimeField()
    duree_minutes = models.PositiveIntegerField(default=30)

    # Salle : obligatoire pour une permanence, vide pour une VAD, un rendez-vous partenaire…
    salle = models.ForeignKey('mds.MDSReception', on_delete=models.CASCADE, related_name='creneaux',
                              null=True, blank=True)
    # MDS du rendez-vous (déduite de la salle, ou de l'agent pour un rendez-vous hors salle)
    mds = models.ForeignKey('mds.MDS', on_delete=models.SET_NULL, null=True, blank=True, related_name='rdvs')
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='creneaux')
    beneficiaire = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.SET_NULL, null=True, blank=True, related_name='rdvs')

    # 🆕 Accompagnant (personne accompagnant le bénéficiaire)
    accompagnant = models.ForeignKey(
        'beneficiaire.Beneficiaire',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rdvs_accompagnes',
        help_text="Personne accompagnant le bénéficiaire (ex: parent pour un mineur)"
    )

    # 🆕 Co-intervenants (plusieurs agents sociaux sur un même RDV)
    co_intervenants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='rdvs_partages',
        help_text="Autres travailleurs sociaux impliqués"
    )

    MODALITES_RDV = [
        ('MDS', 'En MDS'),
        ('VAD', 'Visite à domicile'),
        ('ECOLE', 'En milieu scolaire'),
        ('AUTRE', 'Autre lieu'),
    ]
    modalite = models.CharField(max_length=10, choices=MODALITES_RDV, default='MDS')
    lieu_precis = models.CharField(max_length=200, blank=True, help_text="Adresse ou précision si autre lieu")

    type_rdv = models.CharField(max_length=20, choices=TYPE_RDV_CHOICES, default='PERMANENCE')  # ancien champ, remplacé par nature + domaine
    nature = models.CharField(max_length=20, choices=NATURES_RDV, default='PERMANENCE')
    domaine = models.CharField(max_length=20, choices=DOMAINES_RDV, default='SOCIAL')
    # Partenaires présents (rendez-vous tripartite : agent + usager + partenaire)
    partenaires = models.ManyToManyField('partenaires.Partenaire', blank=True, related_name='rdvs')
    premiere_fois = models.BooleanField(
        default=False, verbose_name="1er rendez-vous",
        help_text="Premier rendez-vous de la famille avec un agent social de la MDS")
    statut = models.CharField(max_length=20, choices=STATUT_RDV_CHOICES, default='DISPONIBLE')
    description = models.TextField(blank=True)
    notes_internes = models.TextField(blank=True)
    priorite = models.CharField(
        max_length=20,
        choices=[('NORMAL', 'Normal'), ('URGENT', 'Urgent'), ('TRES_URGENT', 'Très urgent')],
        default='NORMAL'
    )

    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='creneaux_crees')
    date_reservation = models.DateTimeField(null=True, blank=True)
    reserve_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='creneaux_reserves')
    # Date d'envoi du rappel à l'usager (planning/rappels.py) : un seul rappel par rendez-vous
    rappel_envoye_le = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ['date', 'heure_debut']
        indexes = [
            models.Index(fields=['date', 'salle']),
            models.Index(fields=['statut', 'date']),
            models.Index(fields=['agent', 'date']),
            models.Index(fields=['beneficiaire', 'date']),
        ]

    def __str__(self):
        return f"{self.date} {self.heure_debut}-{self.heure_fin}"

    def peut_etre_vu_par(self, user):
        if not user.is_authenticated:
            return False
        if user.is_superuser or user.a_la_capacite('peut_administrer'):
            return True
        if user == self.agent or user == self.cree_par:
            return True
        mds_id = self.mds_id or (self.salle.mds_id if self.salle_id else None)
        if mds_id:
            return UserMDSProfile.objects.filter(user=user, mds_id=mds_id, actif=True).exists()
        return False

    def est_participant(self, user):
        return user.pk == self.agent_id or self.co_intervenants.filter(pk=user.pk).exists()

    def voit_le_detail(self, user):
        """
        Motif, usager, domaine : réservés à l'agent, aux co-intervenants et aux cadres de la MDS.
        Les autres agents voient seulement « Occupé » (et la nature, par l'icône).
        """
        if not user.is_authenticated:
            return False
        if user.is_superuser or user.a_la_capacite('peut_administrer'):
            return True
        if self.est_participant(user):
            return True
        if self.nature == 'REUNION' and user.pk == self.cree_par_id:
            return True   # celui qui convoque suit sa réunion
        mds_id = self.mds_id or (self.salle.mds_id if self.salle_id else None)
        return bool(mds_id and user.a_la_capacite('peut_valider')
                    and UserMDSProfile.objects.filter(user=user, mds_id=mds_id, actif=True).exists())

    def peut_gerer_reunion(self, user):
        """Une réunion se gère (réalisée, annulée) par celui qui l'a convoquée ou par un cadre."""
        return self.nature == 'REUNION' and (
            user.pk == self.cree_par_id or user.is_superuser or user.a_la_capacite('peut_valider'))

    @property
    def intitule(self):
        """Première ligne de la description (intitulé d'une réunion)."""
        return (self.description or '').strip().split('\n')[0][:120]

    @property
    def est_realise(self):
        return self.statut in STATUTS_REALISES

    @property
    def lieu_affichage(self):
        if self.salle_id:
            return self.salle.nom
        return self.lieu_precis or self.get_nature_display()

    def peut_etre_modifie_par(self, user):
        if not user.is_authenticated:
            return False
        if user.is_superuser or user.a_la_capacite('peut_administrer') or user.a_la_capacite('peut_valider'):
            return True
        if self.agent == user and self.statut not in {'VENU_RECU', 'VENU_NON_RECU', 'ABSENT'}:
            return True
        return False

    def peut_etre_reserve_par(self, user):
        if not user.is_authenticated or self.statut != 'DISPONIBLE':
            return False
        if user.is_superuser:
            return True
        if not user.a_la_capacite('peut_creer'):
            return False
        if self.salle and self.salle.mds:
            return UserMDSProfile.objects.filter(user=user, mds=self.salle.mds, actif=True).exists()
        return False

    def clean(self):
        errors = {}
        if self.heure_debut and self.heure_fin:
            if self.heure_debut >= self.heure_fin:
                errors['heure_fin'] = "L'heure de fin doit être postérieure à l'heure de début."
            if self.heure_debut < time(9, 0):
                errors['heure_debut'] = "Le premier rendez-vous commence à 09h00."
            if self.heure_fin > time(17, 0):
                errors['heure_fin'] = "La MDS ferme à 17h00."
            if self.heure_debut > time(16, 30):
                errors['heure_debut'] = "Le dernier rendez-vous débute à 16h30."
        if self.date and self.date < timezone.now().date():
            errors['date'] = "La date ne peut pas être dans le passé."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.mds_id is None:
            if self.salle_id and self.salle.mds_id:
                self.mds_id = self.salle.mds_id
            elif self.agent_id:
                self.mds = getattr(self.agent, 'mds_principale', None)
        if self._state.adding and self.nature == 'PERMANENCE' and self.type_rdv != 'PERMANENCE':
            self.nature, self.domaine = CORRESPONDANCE_TYPE_RDV.get(self.type_rdv, ('AUTRE', 'SOCIAL'))
        if self.heure_debut and self.heure_fin:
            debut = self.heure_debut.hour * 60 + self.heure_debut.minute
            fin = self.heure_fin.hour * 60 + self.heure_fin.minute
            self.duree_minutes = max(0, fin - debut)
        super().save(*args, **kwargs)

    def is_disponible(self):
        from planning.utils import est_jour_ferie
        if est_jour_ferie(self.date):
            return False
        if JourBloque.objects.filter(
            Q(date=self.date),
            Q(salle=self.salle) | Q(agent=self.agent) | Q(salle__isnull=True, agent__isnull=True)
        ).exists():
            return False
        return self.statut == 'DISPONIBLE'

    def est_passe(self):
        maintenant = timezone.now()
        if self.date < maintenant.date():
            return True
        if self.date == maintenant.date() and self.heure_fin < maintenant.time():
            return True
        return False

    def get_duree_affichage(self):
        heures = self.duree_minutes // 60
        minutes = self.duree_minutes % 60
        return f"{heures}h{minutes:02d}" if heures > 0 else f"{minutes}min"

    @transaction.atomic
    def reserver(self, user, beneficiaire, description=""):
        creneau = CreneauRdv.objects.select_for_update().get(pk=self.pk)
        if not creneau.peut_etre_reserve_par(user):
            raise PermissionError("Réservation interdite.")
        if creneau.statut != 'DISPONIBLE':
            raise ValidationError("Créneau déjà réservé.")
        creneau.statut = 'RESERVE'
        creneau.beneficiaire = beneficiaire
        creneau.description = description
        creneau.reserve_par = user
        creneau.date_reservation = timezone.now()
        creneau.save()
        HistoriqueCreneau.objects.create(
            creneau=creneau, action='RESERVATION',
            utilisateur=user, commentaire="Réservation sécurisée"
        )
        return creneau

    @transaction.atomic
    def annuler(self, user, motif="", par_mds=False):
        if not self.peut_etre_modifie_par(user):
            raise PermissionError("Annulation interdite.")
        ancien_statut = self.statut
        self.statut = 'ANNULE_MDS' if par_mds else 'DISPONIBLE'
        self.beneficiaire = None
        self.reserve_par = None
        self.date_reservation = None
        self.save()
        HistoriqueCreneau.objects.create(
            creneau=self, action='ANNULATION',
            utilisateur=user, commentaire=f"{ancien_statut} → {self.statut} | {motif}"
        )


class JourBloque(models.Model):
    RAISON_CHOICES = [
        ('FERIE', 'Jour férié'),
        ('FORMATION', 'Formation'),
        ('ABSENCE', 'Absence collective'),
        ('MAINTENANCE', 'Maintenance'),
        ('CONGE', 'Congé'),
        ('AUTRE', 'Autre'),
    ]

    date = models.DateField()
    raison = models.CharField(max_length=20, choices=RAISON_CHOICES)
    raison_detail = models.TextField(blank=True)
    salle = models.ForeignKey('mds.MDSReception', on_delete=models.SET_NULL, null=True, blank=True)
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    heure_debut = models.TimeField(default=time(0, 0))
    heure_fin = models.TimeField(default=time(23, 59))

    class Meta:
        ordering = ['date']
        unique_together = ['date', 'salle', 'agent']

    def __str__(self):
        return f"{self.date} - {self.get_raison_display()}"


class HistoriqueCreneau(models.Model):
    ACTIONS = [
        ('CREATION', 'Création'),
        ('MODIFICATION', 'Modification'),
        ('RESERVATION', 'Réservation'),
        ('ANNULATION', 'Annulation'),
    ]

    creneau = models.ForeignKey(CreneauRdv, on_delete=models.CASCADE, related_name='historique')
    action = models.CharField(max_length=20, choices=ACTIONS)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    date_action = models.DateTimeField(auto_now_add=True)
    commentaire = models.TextField(blank=True)
    anciennes_valeurs = models.JSONField(default=dict, blank=True)
    nouvelles_valeurs = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-date_action']


class PermanenceExterne(models.Model):
    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='permanences_externes_agent'  # ← unique
    )
    salle = models.ForeignKey('mds.MDSReception', on_delete=models.CASCADE)
    jour_semaine = models.IntegerField(choices=HoraireMDS.JOURS_SEMAINE)
    heure_debut = models.TimeField()
    heure_fin = models.TimeField()

    recurrence = models.CharField(
        max_length=20,
        choices=[('HEBDO', 'Hebdomadaire'), ('MENSUEL', 'Mensuel (même semaine)')],
        default='HEBDO'
    )
    actif = models.BooleanField(default=True)
    date_debut = models.DateField(default=timezone.now)
    date_fin = models.DateField(null=True, blank=True)

    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='permanences_externes_crees'  # ← unique
    )
    date_creation = models.DateTimeField(auto_now_add=True)




# Ateliers collectifs (planning/models_ateliers.py)
from .models_ateliers import Atelier, ParticipantAtelier, SeanceAtelier  # noqa: E402,F401

# Référent social : règles, absences longues, astreintes, file du cadre (planning/models_referent.py)
from .models_referent import (AbsenceReferent, Astreinte, DemandeCadre, HistoriqueReferent,  # noqa: E402,F401
                              ParametresReferent)
