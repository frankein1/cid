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

# connecteurs/models.py
"""
Situation d'un usager auprès des organismes (CAF/MSA, France Travail), rapatriée
par l'API Particulier. Une ligne par usager et par source, mise à jour à chaque
actualisation ; chaque appel est en plus tracé dans le journal (qui, quand, quoi).

Minimisation des données : on ne garde que l'utile pour l'accompagnement
(droit ouvert, date, montant du QF, catégorie d'inscription), jamais les
adresses ni les coordonnées renvoyées par les organismes.
"""
from django.conf import settings
from django.db import models


SOURCES = [
    ('RSA', "RSA"),
    ('PRIME_ACTIVITE', "Prime d'activité"),
    ('QUOTIENT_FAMILIAL', "Quotient familial CAF / MSA"),
    ('ASF', "Allocation de soutien familial"),
    ('AAH', "Allocation adulte handicapé"),
    ('C2S', "Complémentaire santé solidaire"),
    ('AEEH', "Allocation d'éducation de l'enfant handicapé"),
    ('FRANCE_TRAVAIL', "Inscription France Travail"),
    ('FT_PAIEMENTS', "Paiements France Travail (6 derniers mois)"),
]

STATUTS_APPEL = [
    ('OK', "Information reçue"),
    ('NON_TROUVE', "Personne non trouvée"),
    ('INCOMPLET', "Fiche incomplète"),
    ('ERREUR', "Service indisponible"),
]


class SituationExterne(models.Model):
    beneficiaire = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.CASCADE,
                                     related_name='situations_externes')
    source = models.CharField(max_length=20, choices=SOURCES)
    statut_appel = models.CharField(max_length=12, choices=STATUTS_APPEL)
    resume = models.CharField(max_length=255, help_text="Phrase affichée à l'agent")
    est_beneficiaire = models.BooleanField(null=True, blank=True)
    donnees = models.JSONField(default=dict, blank=True, help_text="Données utiles uniquement (minimisées)")
    date_maj = models.DateTimeField(help_text="Date de dernière mise à jour de l'information")
    maj_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='+')
    environnement = models.CharField(max_length=15, default='bac_a_sable')

    class Meta:
        unique_together = ('beneficiaire', 'source')
        ordering = ['source']
        verbose_name = "Situation externe (API Particulier)"
        verbose_name_plural = "Situations externes (API Particulier)"

    def __str__(self):
        return f"{self.beneficiaire} – {self.get_source_display()} : {self.resume}"


class JournalAppelAPI(models.Model):
    """Traçabilité : chaque consultation d'un organisme par un agent."""
    beneficiaire = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.CASCADE,
                                     related_name='+')
    source = models.CharField(max_length=20, choices=SOURCES)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                    related_name='+')
    date = models.DateTimeField(auto_now_add=True)
    code_http = models.PositiveSmallIntegerField(null=True, blank=True)
    statut_appel = models.CharField(max_length=12, choices=STATUTS_APPEL)
    environnement = models.CharField(max_length=15, default='bac_a_sable')

    class Meta:
        ordering = ['-date']
        verbose_name = "Journal des appels API Particulier"
        verbose_name_plural = "Journal des appels API Particulier"


# -----------------------------------------------------------------------------
# Passerelle RDV Service Public (ANCT) — désactivée tant que RDVSP_ACTIF n'est pas à 1
# -----------------------------------------------------------------------------
class CompteRDVSP(models.Model):
    """Connexion d'un agent CID à son compte RDV Service Public (OAuth2, un jeton par agent)."""
    utilisateur = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                       related_name='compte_rdvsp')
    agent_id = models.CharField(max_length=30, blank=True, help_text="Identifiant de l'agent côté RDV Service Public")
    jeton_acces = models.TextField()
    jeton_renouvellement = models.TextField(blank=True)
    expire_le = models.DateTimeField()
    date_maj = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Compte RDV Service Public d'un agent"
        verbose_name_plural = "Comptes RDV Service Public des agents"

    def __str__(self):
        return f"{self.utilisateur} (agent RDV-SP {self.agent_id or '?'})"


class LienUsagerRDVSP(models.Model):
    """Correspondance entre un usager CID et son identifiant usager côté RDV Service Public."""
    beneficiaire = models.OneToOneField('beneficiaire.Beneficiaire', on_delete=models.CASCADE,
                                        related_name='lien_rdvsp')
    usager_rdvsp_id = models.CharField(max_length=30)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Lien usager ↔ RDV Service Public"
        verbose_name_plural = "Liens usagers ↔ RDV Service Public"

    def __str__(self):
        return f"{self.beneficiaire} → usager RDV-SP {self.usager_rdvsp_id}"


class AppelRDVSP(models.Model):
    """Traçabilité de chaque appel à RDV Service Public (qui, quand, pour quel usager, résultat)."""
    ACTIONS = [
        ('CONNEXION', "Connexion de l'agent"),
        ('PLAN_RDV', "Préparation d'un rendez-vous"),
        ('LISTE_RDV', "Lecture des rendez-vous"),
        ('STATUT_RDV', "Mise à jour du statut d'un rendez-vous"),
        ('SYNCHRO', "Synchronisation de l'agenda"),
        ('AVIS', "Avis reçu de RDV-Solidarités"),
    ]
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                    related_name='+')
    beneficiaire = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.CASCADE, null=True,
                                     blank=True, related_name='+')
    action = models.CharField(max_length=12, choices=ACTIONS)
    code_http = models.PositiveSmallIntegerField(null=True, blank=True)
    reussi = models.BooleanField(default=False)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']
        verbose_name = "Journal des appels RDV Service Public"
        verbose_name_plural = "Journal des appels RDV Service Public"


# -----------------------------------------------------------------------------
# Synchronisation des agendas CID → RDV-Solidarités (étape 1) — connecteurs/rdvsp_synchro.py
# CID est l'agenda maître : il publie ses demi-journées de réception, bloque ce qui est pris chez lui,
# et reçoit les RDV pris en ligne. Rien ne se passe tant que la passerelle n'est pas activée.
# -----------------------------------------------------------------------------
def prefixe_references():
    """
    Préfixe des références CID envoyées à RDV-Solidarités (lieux, motifs, permanences). RDV-Solidarités refuse
    une référence déjà utilisée par la même application : chaque serveur CID (démo, production…) qui partage
    les mêmes identifiants OAuth doit avoir son propre préfixe (variable RDVSP_PREFIXE, défaut « cid »).
    """
    import os
    return os.environ.get("RDVSP_PREFIXE", "").strip() or "cid"


class ParametresRDVSP(models.Model):
    """Réglages de la synchronisation (une seule ligne)."""
    compte_synchro = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
        help_text="Compte CID qui synchronise (relié une fois à RDV-Solidarités ; administrateur de l'espace "
                  "départemental côté RDV-Solidarités)")
    service_sp_id = models.PositiveIntegerField(null=True, blank=True,
                                                help_text="Identifiant du service « social » côté RDV-Solidarités")
    semaines_publication = models.PositiveSmallIntegerField(default=8, help_text="Durée de chaque publication")
    derniere_synchro = models.DateTimeField(null=True, blank=True)
    # Étape 2 : invitations mensuelles (« 1er lundi du mois » est un repère, à fixer par la direction / la DSI)
    JOURS = [(0, "lundi"), (1, "mardi"), (2, "mercredi"), (3, "jeudi"), (4, "vendredi")]
    jour_preparation = models.PositiveSmallIntegerField(
        choices=JOURS, default=0, help_text="Les listes sont préparées le 1er de ces jours du mois")
    jours_avant_envoi = models.PositiveSmallIntegerField(
        default=1, help_text="Délai laissé aux référents pour décocher (1 = le lendemain)")
    heure_envoi = models.TimeField(default="18:00", help_text="Sans validation, la liste part telle quelle à cette heure")

    class Meta:
        verbose_name = "Réglages RDV-Solidarités"
        verbose_name_plural = "Réglages RDV-Solidarités"

    def __str__(self):
        return "Réglages RDV-Solidarités"

    @classmethod
    def get(cls):
        return cls.objects.get_or_create(pk=1)[0]


class MdsRDVSP(models.Model):
    """Une MDS de CID = une organisation de RDV-Solidarités."""
    mds = models.OneToOneField('mds.MDS', on_delete=models.CASCADE, related_name='rdvsp')
    organisation_sp_id = models.PositiveIntegerField(help_text="Identifiant de l'organisation côté RDV-Solidarités")
    en_ligne = models.BooleanField(default=False, help_text="Publier les permanences de cette MDS en ligne")
    lieu_sp_id = models.PositiveIntegerField(null=True, blank=True, editable=False)
    avis_declare = models.BooleanField(default=False, editable=False,
                                       help_text="Adresse de CID déclarée pour les avis automatiques")

    class Meta:
        verbose_name = "MDS dans RDV-Solidarités"
        verbose_name_plural = "MDS dans RDV-Solidarités"

    def __str__(self):
        return f"{self.mds} → organisation {self.organisation_sp_id}"

    @property
    def reference_lieu(self):
        return f"{prefixe_references()}-mds-{self.mds_id}"


class LieuExterneRDVSP(models.Model):
    """
    Lieu de permanence hors MDS (CCAS, mairie, école…) publié dans RDV-Solidarités. Une demi-journée de
    réception « lieu externe » est publiée si son nom de lieu correspond (sans tenir compte des majuscules)
    à l'un de ces lieux : l'usager voit ainsi une vraie adresse.
    """
    mds_sp = models.ForeignKey(MdsRDVSP, on_delete=models.CASCADE, related_name='lieux_externes')
    nom = models.CharField(max_length=100, help_text="Tel que saisi par les agents dans leurs demi-journées")
    adresse = models.CharField(max_length=255, help_text="Adresse complète montrée à l'usager")
    lieu_sp_id = models.PositiveIntegerField(null=True, blank=True, editable=False)

    class Meta:
        unique_together = ('mds_sp', 'nom')
        verbose_name = "Lieu externe publié"
        verbose_name_plural = "Lieux externes publiés"

    def __str__(self):
        return f"{self.nom} ({self.mds_sp.mds})"

    @property
    def reference(self):
        return f"{prefixe_references()}-lieu-{self.pk}"


class MotifRDVSP(models.Model):
    """Motif ouvert à la réservation en ligne (étape 1 : « Renouvellement RSA » seulement)."""
    nom = models.CharField(max_length=100, default="Renouvellement RSA")
    duree_minutes = models.PositiveSmallIntegerField(default=30)
    delai_min_heures = models.PositiveSmallIntegerField(default=48, help_text="Réservation en ligne au plus tard N heures avant")
    delai_max_jours = models.PositiveSmallIntegerField(default=15, help_text="Réservation en ligne au plus tôt N jours avant")
    plafond_demi_journee = models.PositiveSmallIntegerField(
        default=2, help_text="RDV pris en ligne au maximum par demi-journée (l'accueil peut en placer d'autres)")
    sur_invitation = models.BooleanField(default=True, help_text="Réservable seulement par les usagers invités")
    couleur = models.CharField(max_length=7, default="#1e3a8a")
    actif = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Motif ouvert en ligne"
        verbose_name_plural = "Motifs ouverts en ligne"

    def __str__(self):
        return self.nom

    def reference(self, mds_sp, suivi=False):
        return f"{prefixe_references()}-motif-{self.pk}-mds-{mds_sp.mds_id}" + ("-suivi" if suivi else "")


class MotifRDVSPPublie(models.Model):
    motif = models.ForeignKey(MotifRDVSP, on_delete=models.CASCADE, related_name='publications')
    mds_sp = models.ForeignKey(MdsRDVSP, on_delete=models.CASCADE, related_name='motifs')
    motif_sp_id = models.PositiveIntegerField()
    suivi = models.BooleanField(
        default=False, help_text="Version « avec votre référent » (motif de suivi : seuls les créneaux du référent)")

    class Meta:
        unique_together = ('motif', 'mds_sp', 'suivi')


class PlageRDVSP(models.Model):
    """Demi-journée de réception publiée (permanence hebdomadaire, sur une période limitée)."""
    demi_journee = models.ForeignKey('mds.DemiJourneeReception', on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='plages_rdvsp')
    mds = models.ForeignKey('mds.MDS', on_delete=models.CASCADE, related_name='+')
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    jour_semaine = models.PositiveSmallIntegerField()
    heure_debut = models.TimeField()
    heure_fin = models.TimeField()
    premier_jour = models.DateField()
    dernier_jour = models.DateField()
    plage_sp_id = models.PositiveIntegerField()
    lieu_externe = models.ForeignKey(LieuExterneRDVSP, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    neutralisee = models.BooleanField(default=False, help_text="Retirée dans CID : neutralisée par une absence")
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['premier_jour']
        verbose_name = "Permanence publiée"
        verbose_name_plural = "Permanences publiées"

    def __str__(self):
        return f"{self.agent} – {self.premier_jour:%d/%m} → {self.dernier_jour:%d/%m} {self.heure_debut:%H:%M}-{self.heure_fin:%H:%M}"

    def couvre(self, jour, debut=None, fin=None):
        if self.neutralisee or not (self.premier_jour <= jour <= self.dernier_jour) or jour.weekday() != self.jour_semaine:
            return False
        if debut is not None and fin is not None:
            return debut < self.heure_fin and fin > self.heure_debut
        return True


class AbsenceRDVSP(models.Model):
    """Indisponibilité envoyée à RDV-Solidarités : ce qui est pris ou fermé dans CID n'est pas réservable en ligne."""
    CRENEAU, PLAFOND, JOUR_BLOQUE, RETRAIT = 'CRENEAU', 'PLAFOND', 'JOUR_BLOQUE', 'RETRAIT'
    RAISONS = [(CRENEAU, "Créneau pris dans CID"), (PLAFOND, "Plafond de RDV en ligne atteint"),
               (JOUR_BLOQUE, "Jour bloqué dans CID"), (RETRAIT, "Permanence retirée dans CID")]
    raison = models.CharField(max_length=12, choices=RAISONS)
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    date = models.DateField()
    heure_debut = models.TimeField()
    heure_fin = models.TimeField()
    absence_sp_id = models.PositiveIntegerField()
    creneau = models.ForeignKey('planning.CreneauRdv', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    jour_bloque = models.ForeignKey('planning.JourBloque', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    plage = models.ForeignKey(PlageRDVSP, on_delete=models.SET_NULL, null=True, blank=True, related_name='absences')
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Blocage envoyé"
        verbose_name_plural = "Blocages envoyés"


class RdvRDVSP(models.Model):
    """RDV venu de RDV-Solidarités, rattaché à un créneau de l'agenda CID."""
    rdv_sp_id = models.PositiveIntegerField(unique=True)
    creneau = models.OneToOneField('planning.CreneauRdv', on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='rdvsp')
    mds = models.ForeignKey('mds.MDS', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    beneficiaire = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='+')
    usager_sp_id = models.PositiveIntegerField(null=True, blank=True)
    motif = models.CharField(max_length=150, blank=True)
    debut = models.DateTimeField()
    fin = models.DateTimeField()
    cree_par_usager = models.BooleanField(default=False, help_text="Réservé en ligne par l'usager lui-même")
    statut_sp = models.CharField(max_length=20, blank=True)
    annule_le = models.DateTimeField(null=True, blank=True)
    a_rapprocher = models.BooleanField(default=False, help_text="Usager ou agent non retrouvé dans CID")
    date_maj = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-debut']
        verbose_name = "RDV pris dans RDV-Solidarités"
        verbose_name_plural = "RDV pris dans RDV-Solidarités"

    def __str__(self):
        return f"RDV {self.rdv_sp_id} – {self.motif} – {self.debut:%d/%m/%Y %H:%M}"

    @property
    def actif(self):
        return self.statut_sp not in ('excused', 'revoked') and not self.annule_le


class AvisRDVSP(models.Model):
    """Avis automatique reçu de RDV-Solidarités (webhook). Contenu effacé au bout de 30 jours."""
    recu_le = models.DateTimeField(auto_now_add=True)
    modele = models.CharField(max_length=40, blank=True)
    evenement = models.CharField(max_length=20, blank=True)
    objet_sp_id = models.PositiveIntegerField(null=True, blank=True)
    traite = models.BooleanField(default=False)
    erreur = models.CharField(max_length=500, blank=True)
    corps = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-recu_le']
        verbose_name = "Avis reçu de RDV-Solidarités"
        verbose_name_plural = "Avis reçus de RDV-Solidarités"


# -----------------------------------------------------------------------------
# Étape 2 : invitations à réserver en ligne et suspension (connecteurs/rdvsp_invitations.py)
# -----------------------------------------------------------------------------
class ReservationEnLigne(models.Model):
    """Case « Réservation en ligne suspendue » de la fiche usager (décision de l'agent, comme pour la PMI)."""
    beneficiaire = models.OneToOneField('beneficiaire.Beneficiaire', on_delete=models.CASCADE,
                                        related_name='reservation_en_ligne')
    suspendue = models.BooleanField(default=False)
    commentaire = models.CharField(max_length=255, blank=True)
    modifiee_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+')
    modifiee_le = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Réservation en ligne d'un usager"
        verbose_name_plural = "Réservations en ligne des usagers"


class CampagneInvitations(models.Model):
    """Invitations du mois : liste préparée par CID, validée (décochée) par chaque référent, puis envoyée."""
    mois = models.DateField(unique=True, help_text="1er jour du mois")
    preparee_le = models.DateTimeField(auto_now_add=True)
    envoi_prevu = models.DateTimeField()
    envoyee_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-mois']
        verbose_name = "Campagne d'invitations RSA"
        verbose_name_plural = "Campagnes d'invitations RSA"

    def __str__(self):
        return f"Invitations RSA – {self.mois:%m/%Y}"


class InvitationRSA(models.Model):
    COURRIEL, COURRIER = 'COURRIEL', 'COURRIER'
    MODES = [(COURRIEL, "Courriel (courrier joint)"), (COURRIER, "Courrier à imprimer")]
    campagne = models.ForeignKey(CampagneInvitations, on_delete=models.CASCADE, related_name='invitations')
    beneficiaire = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.CASCADE, related_name='+')
    contrat = models.ForeignKey('insertion.ContratInsertion', on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='+')
    referent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='invitations_rsa')
    cochee = models.BooleanField(default=True, help_text="Décochée par le référent : pas d'invitation ce mois-ci")
    validee_le = models.DateTimeField(null=True, blank=True)
    envoyee_le = models.DateTimeField(null=True, blank=True)
    mode = models.CharField(max_length=10, choices=MODES, blank=True)
    lien = models.URLField(max_length=500, blank=True, help_text="Lien personnel de réservation")
    courriel_reel = models.BooleanField(default=False, help_text="Expédié par un vrai serveur de courriel")
    erreur = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ['beneficiaire__nom', 'beneficiaire__prenom']
        unique_together = ('campagne', 'beneficiaire')
        verbose_name = "Invitation RSA"
        verbose_name_plural = "Invitations RSA"


# =============================================================================
# data·inclusion : offre d'insertion du territoire (fichiers ouverts, Licence Ouverte 2.0)
# =============================================================================
class ServiceInclusion(models.Model):
    """Un service d'insertion du référentiel national data·inclusion, importé pour les départements choisis.
    Données publiques sur des structures (aucune donnée sur les usagers)."""
    di_id = models.CharField("Identifiant data·inclusion", max_length=255, unique=True)
    source = models.CharField(max_length=60)
    structure_id = models.CharField(max_length=255, blank=True)
    structure_nom = models.CharField("Structure", max_length=255, blank=True)
    structure_siret = models.CharField(max_length=14, blank=True)
    nom = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    type = models.CharField(max_length=40, blank=True)
    thematiques = models.JSONField(default=list, blank=True)
    publics = models.JSONField(default=list, blank=True)
    frais = models.CharField(max_length=20, blank=True)
    modes_accueil = models.JSONField(default=list, blank=True)
    conditions_acces = models.TextField(blank=True)
    adresse = models.CharField(max_length=255, blank=True)
    code_postal = models.CharField(max_length=5, blank=True)
    commune = models.CharField(max_length=100, blank=True)
    code_insee = models.CharField(max_length=5, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    telephone = models.CharField(max_length=40, blank=True)
    courriel = models.CharField(max_length=255, blank=True)
    horaires_accueil = models.TextField(blank=True)
    lien_source = models.URLField(max_length=2083, blank=True)
    lien_mobilisation = models.URLField(max_length=2083, blank=True)
    zone_eligibilite = models.JSONField(default=list, blank=True)
    date_maj = models.DateField(null=True, blank=True)
    importe_le = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Service d'insertion (data·inclusion)"
        verbose_name_plural = "Services d'insertion (data·inclusion)"
        indexes = [models.Index(fields=['code_postal']), models.Index(fields=['commune'])]

    def __str__(self):
        return f"{self.nom} – {self.structure_nom}" if self.structure_nom else self.nom

    @property
    def categories(self):
        return sorted({t.split('--')[0] for t in self.thematiques or []})


class ImportInclusion(models.Model):
    """Trace de chaque mise à jour depuis data·inclusion."""
    debut = models.DateTimeField(auto_now_add=True)
    fin = models.DateTimeField(null=True, blank=True)
    departements = models.CharField(max_length=100)
    structures = models.PositiveIntegerField(default=0)
    services = models.PositiveIntegerField(default=0)
    retires = models.PositiveIntegerField(default=0)
    erreur = models.TextField(blank=True)
    lance_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')

    class Meta:
        ordering = ['-debut']
        verbose_name = "Mise à jour data·inclusion"
        verbose_name_plural = "Mises à jour data·inclusion"

    @property
    def en_cours(self):
        return self.fin is None


# =============================================================================
# Écarts entre la CAF et la fiche, montants relevés sur l'accès partenaire CAF
# =============================================================================
class EcartSituation(models.Model):
    """Trace d'un écart constaté entre un organisme et la fiche CID. Les données de l'organisme ne sont PAS
    enregistrées : seulement la nature de l'écart, sa date, qui l'a vu et qui l'a réglé."""
    NATURES = [('ENFANT_INCONNU', "Enfant rattaché chez l'organisme, absent du foyer dans CID"),
               ('ENFANT_NON_DECLARE', "Enfant du foyer dans CID, non rattaché chez l'organisme"),
               ('ADRESSE', "Adresse différente")]
    beneficiaire = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.CASCADE, related_name='ecarts_situation')
    source = models.CharField(max_length=20, choices=SOURCES)
    nature = models.CharField(max_length=20, choices=NATURES)
    detail = models.CharField(max_length=255, blank=True, help_text="Sans nom ni donnée de l'organisme")
    signale_le = models.DateTimeField(auto_now_add=True)
    signale_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+')
    regle_le = models.DateTimeField(null=True, blank=True)
    regle_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='+')
    commentaire = models.CharField("Comment l'écart a été réglé", max_length=255, blank=True)

    class Meta:
        ordering = ['-signale_le']
        verbose_name = "Écart CAF / fiche"
        verbose_name_plural = "Écarts CAF / fiche"

    @property
    def ouvert(self):
        return self.regle_le is None


class PrestationRelevee(models.Model):
    """Montant d'une prestation relevé par un agent sur l'accès partenaire CAF (saisie facultative)."""
    PRESTATIONS = [
        ('RSA', "RSA", 'rsa'), ('PRIME_ACTIVITE', "Prime d'activité", 'prime_activite'),
        ('AL', "Aides au logement (AL, APL, ALS, ALF)", 'logement'), ('AF', "Allocations familiales", 'familiales'),
        ('CF', "Complément familial", 'complement_familial'), ('ASF', "Allocation de soutien familial", 'asf'),
        ('PAJE', "PAJE (allocation de base, prime à la naissance, mode de garde)", 'paje'),
        ('PREPARE', "PreParE", 'prepare'), ('AAH', "AAH et complément", 'aah'), ('AEEH', "AEEH et complément", 'aeeh'),
        ('PCH', "PCH (versée par le Département, pas par la CAF)", 'pch'),
        ('AUTRE', "Autre prestation (à préciser dans le budget)", 'autres_prestations'),
    ]
    beneficiaire = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.CASCADE, related_name='prestations_relevees')
    prestation = models.CharField(max_length=20, choices=[(c, l) for c, l, _ in PRESTATIONS])
    montant = models.DecimalField("Montant mensuel", max_digits=9, decimal_places=2)
    date_releve = models.DateField("Relevé le")
    saisi_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+')
    saisi_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_releve', '-saisi_le']
        verbose_name = "Prestation relevée (accès partenaire CAF)"
        verbose_name_plural = "Prestations relevées (accès partenaire CAF)"

    @classmethod
    def rubrique_budget(cls, code):
        return next((r for c, _, r in cls.PRESTATIONS if c == code), 'autres_prestations')


# =============================================================================
# Passerelle rdv-insertion (GIP Plateforme de l'inclusion) — connecteurs/rdv_insertion.py
# Désactivée par défaut. Réception des avis signés (RDV, invitations) et, si le Département le décide,
# invitation des allocataires depuis le parcours RSA. Pas de suivi social côté rdv-insertion : CID reste la
# référence pour le dossier, rdv-insertion pour les convocations d'orientation et d'accompagnement.
# =============================================================================
class ParametresRdvInsertion(models.Model):
    """Réglages de la passerelle rdv-insertion (une seule ligne). Les secrets restent dans l'environnement."""
    DEMO, PRODUCTION = 'DEMO', 'PRODUCTION'
    ENVIRONNEMENTS = [(DEMO, "Démonstration (demo.rdv-insertion.fr)"), (PRODUCTION, "Production (www.rdv-insertion.fr)")]
    CATEGORIES = [('rsa_orientation', "RSA orientation"), ('rsa_accompagnement', "RSA accompagnement")]

    actif = models.BooleanField(
        "Recevoir les avis de rdv-insertion", default=False,
        help_text="RDV et invitations envoyés par rdv-insertion, rattachés aux usagers de CID")
    invitations_actives = models.BooleanField(
        "Inviter depuis CID", default=False,
        help_text="Bouton « Inviter via rdv-insertion » dans le parcours RSA : envoie l'identité et les coordonnées "
                  "de l'usager à rdv-insertion, qui l'invite par SMS et courriel à prendre RDV")
    environnement = models.CharField(max_length=12, choices=ENVIRONNEMENTS, default=DEMO)
    numero_departement = models.CharField(
        max_length=3, blank=True, help_text="Numéro du Département dans rdv-insertion (ex. 26), pour lire ses organisations")
    organisation_defaut = models.PositiveIntegerField(
        null=True, blank=True,
        help_text="Identifiant RDV-Solidarités de l'organisation où inviter, si la structure de l'usager n'en a pas")
    categorie_defaut = models.CharField(max_length=40, choices=CATEGORIES, default='rsa_orientation')
    transmettre_code_interne = models.BooleanField(
        default=True, help_text="Envoyer le code CID comme « identifiant interne au Département » : "
                                "les avis reviennent alors rattachés sans doute possible")

    class Meta:
        verbose_name = "Réglages rdv-insertion"
        verbose_name_plural = "Réglages rdv-insertion"

    def __str__(self):
        return "Réglages rdv-insertion"

    @classmethod
    def get(cls):
        return cls.objects.get_or_create(pk=1)[0]


class MdsRdvInsertion(models.Model):
    """Une structure de CID = une organisation de rdv-insertion (identifiée par son numéro RDV-Solidarités)."""
    mds = models.OneToOneField('mds.MDS', on_delete=models.CASCADE, related_name='rdv_insertion')
    organisation_id = models.PositiveIntegerField(help_text="rdv_solidarites_organisation_id de l'organisation")

    class Meta:
        verbose_name = "Structure dans rdv-insertion"
        verbose_name_plural = "Structures dans rdv-insertion"

    def __str__(self):
        return f"{self.mds} → organisation {self.organisation_id}"


class LienUsagerRdvInsertion(models.Model):
    """Correspondance usager CID ↔ usager rdv-insertion, posée à l'invitation ou au premier rapprochement."""
    beneficiaire = models.OneToOneField('beneficiaire.Beneficiaire', on_delete=models.CASCADE,
                                        related_name='lien_rdv_insertion')
    usager_id = models.PositiveIntegerField(unique=True, help_text="Identifiant de l'usager dans rdv-insertion")
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Lien usager ↔ rdv-insertion"
        verbose_name_plural = "Liens usagers ↔ rdv-insertion"

    def __str__(self):
        return f"{self.beneficiaire} → usager rdv-insertion {self.usager_id}"


STATUTS_PARTICIPATION_RDVI = [
    ('unknown', "À venir / à renseigner"), ('seen', "Venu"), ('excused', "Excusé"),
    ('revoked', "Annulé"), ('noshow', "Absent"),
]


class _RapprochementRdvi(models.Model):
    """Partie commune : l'usager côté rdv-insertion et son rattachement (ou non) à une fiche CID."""
    beneficiaire = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.CASCADE, null=True, blank=True,
                                     related_name='+')
    usager_id = models.PositiveIntegerField(null=True, blank=True)
    usager = models.JSONField(default=dict, blank=True,
                              help_text="Nom, prénom, date de naissance tels que reçus (pour le rapprochement)")
    a_rapprocher = models.BooleanField(default=False, help_text="Usager non retrouvé dans CID (ou plusieurs fiches)")
    categorie = models.CharField(max_length=40, blank=True)
    categorie_nom = models.CharField(max_length=100, blank=True)
    date_maj = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    @property
    def usager_libelle(self):
        u = self.usager or {}
        return f"{(u.get('last_name') or '').upper()} {u.get('first_name') or ''}".strip() or f"usager {self.usager_id}"


class ParticipationRdvInsertion(_RapprochementRdvi):
    """Participation d'un usager à un RDV de rdv-insertion (un RDV collectif = plusieurs lignes)."""
    participation_id = models.PositiveIntegerField(unique=True)
    rdv_id = models.PositiveIntegerField(db_index=True)
    rdv_uuid = models.CharField(max_length=40, blank=True)
    debut = models.DateTimeField()
    duree_minutes = models.PositiveSmallIntegerField(default=30)
    motif = models.CharField(max_length=150, blank=True)
    lieu = models.CharField(max_length=255, blank=True)
    agents = models.CharField(max_length=255, blank=True)
    collectif = models.BooleanField(default=False)
    statut = models.CharField(max_length=10, choices=STATUTS_PARTICIPATION_RDVI, default='unknown')
    pris_par = models.CharField(max_length=20, blank=True, help_text="agent, user (l'usager lui-même), prescripteur")
    annule_le = models.DateTimeField(null=True, blank=True)
    supprime = models.BooleanField(default=False, help_text="RDV supprimé dans rdv-insertion")
    creneau = models.OneToOneField('planning.CreneauRdv', on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='rdv_insertion',
                                   help_text="Rendez-vous inscrit dans l'agenda CID du référent")

    class Meta:
        ordering = ['-debut']
        verbose_name = "RDV rdv-insertion"
        verbose_name_plural = "RDV rdv-insertion"

    def __str__(self):
        return f"{self.categorie_nom or self.motif} – {self.debut:%d/%m/%Y %H:%M} – {self.get_statut_display()}"


class InvitationRdvInsertion(_RapprochementRdvi):
    """Invitation à prendre RDV envoyée par rdv-insertion (SMS, courriel ou courrier)."""
    invitation_id = models.PositiveIntegerField(unique=True)
    format = models.CharField(max_length=10, blank=True)
    envoyee_le = models.DateTimeField(null=True, blank=True)
    expire_le = models.DateTimeField(null=True, blank=True)
    cliquee = models.BooleanField(default=False)
    statut_remise = models.CharField(max_length=20, blank=True)
    supprimee = models.BooleanField(default=False)

    class Meta:
        ordering = ['-envoyee_le']
        verbose_name = "Invitation rdv-insertion"
        verbose_name_plural = "Invitations rdv-insertion"


class AvisRdvInsertion(models.Model):
    """Avis (webhook) reçu de rdv-insertion. Contenu effacé au bout de 30 jours."""
    recu_le = models.DateTimeField(auto_now_add=True)
    modele = models.CharField(max_length=40, blank=True)
    evenement = models.CharField(max_length=20, blank=True)
    objet_id = models.PositiveIntegerField(null=True, blank=True)
    traite = models.BooleanField(default=False)
    erreur = models.CharField(max_length=500, blank=True)
    corps = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-recu_le']
        verbose_name = "Avis reçu de rdv-insertion"
        verbose_name_plural = "Avis reçus de rdv-insertion"


class AppelRdvInsertion(models.Model):
    """Traçabilité de chaque appel de CID à rdv-insertion (qui, quand, pour quel usager, résultat)."""
    ACTIONS = [('CONNEXION', "Connexion du compte de service"), ('INVITATION', "Invitation d'un usager"),
               ('DEPARTEMENT', "Lecture des organisations"), ('LECTURE_RDV', "Lecture d'un RDV")]
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='+')
    beneficiaire = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.CASCADE, null=True, blank=True,
                                     related_name='+')
    action = models.CharField(max_length=12, choices=ACTIONS)
    code_http = models.PositiveSmallIntegerField(null=True, blank=True)
    reussi = models.BooleanField(default=False)
    message = models.CharField(max_length=300, blank=True)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']
        verbose_name = "Journal des appels rdv-insertion"
        verbose_name_plural = "Journal des appels rdv-insertion"
