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

# mds/models.py version core user compatible

from django.db import models
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.db.models.signals import post_save, pre_delete
from django.dispatch import receiver
from core.mixins import AuditedMixin, TimestampedMixin
from datetime import time

User = get_user_model()

# ==========================================================================
# 0. TYPES DE STRUCTURES (le mot de chaque Département)
# ==========================================================================

class TypeStructure(models.Model):
    """Comment le Département appelle ses structures : « Centre médico-social », « antenne », « pôle des solidarités »…
    Ce n'est qu'un nom : qui voit quoi dépend du rattachement d'une structure à une autre (MDS.mds_territoire)."""
    nom = models.CharField("Nom", max_length=80, unique=True, help_text="Ex. « Centre médico-social », « antenne ».")
    feminin = models.BooleanField("Féminin", default=False,
                                  help_text="Coché : « Directeur de la … ». Décoché : « Directeur du … ».")

    class Meta:
        verbose_name = "Type de structure"
        verbose_name_plural = "Types de structures"
        ordering = ["nom"]

    def __str__(self):
        return self.nom


# ==========================================================================
# 1. MODÈLE MDS (Territoire)
# ==========================================================================

class MDS(AuditedMixin):
    """
    Maison Départementale de la Solidarité.
    Point d'ancrage territorial pour la sécurité et les bénéficiaires.
    """

    code_mds = models.CharField(
        max_length=10,
        unique=True,
        help_text="Ex: MDS01, MDS02"
    )
    nom = models.CharField(max_length=200)

    # Localisation
    adresse = models.TextField()
    code_postal = models.CharField(max_length=10)
    ville = models.CharField(max_length=100)
    departement = models.CharField(max_length=100, default="Morbihan")

    # Contact
    telephone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    site_web = models.URLField(blank=True)

    # Gestion
    responsable = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mdss_dirigees',
        help_text="L'utilisateur doit posséder la capacité de validation/encadrement."
    )
    regisseur = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mds_regies',
        help_text="Régisseur des chèques service (CAP), désigné par la direction de la MDS."
    )

    # Statut
    active = models.BooleanField(default=True)
    date_ouverture = models.DateField(null=True, blank=True)
    date_fermeture = models.DateField(null=True, blank=True)

    # Capacité RH
    nb_agents_max = models.PositiveIntegerField(
        default=50,
        validators=[MinValueValidator(1), MaxValueValidator(500)]
    )

    # Coordonnées & Secteur
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    communes = models.JSONField(
        "Secteur", default=list, blank=True,
        help_text="Villes, arrondissements ou codes postaux couverts (ex. « Adminville », « 13813 », « Grande-Cité 3e ») ; "
                  "les codes INSEE sont aussi reconnus. Sert à proposer la MDS d'après une adresse.")
    
    services_proposes = models.JSONField(default=list, blank=True)
    configuration = models.JSONField(default=dict, blank=True)

    # Organisation (Fred, 7/11/2026) : la MDS de territoire a son CODIR (directeur, adjoint enfance, adjoint
    # prévention, médecin PMI, secrétaire générale) ; la MDS de proximité, un cadre et un adjoint de proximité, et
    # dépend d'une MDS de territoire, dont le CODIR voit ses dossiers.
    TERRITOIRE, PROXIMITE = 'TERRITOIRE', 'PROXIMITE'
    TYPES = [(TERRITOIRE, "MDS de territoire"), (PROXIMITE, "MDS de proximité")]
    type_mds = models.CharField("Type de MDS", max_length=10, choices=TYPES, default=TERRITOIRE)
    mds_territoire = models.ForeignKey(
        'self', on_delete=models.PROTECT, null=True, blank=True, related_name='mds_proximite',
        limit_choices_to={'type_mds': 'TERRITOIRE'}, verbose_name="MDS de territoire de rattachement",
        help_text="Pour une MDS de proximité seulement.")
    type_structure = models.ForeignKey(
        TypeStructure, on_delete=models.SET_NULL, null=True, blank=True, related_name='structures',
        verbose_name="Nom du type dans ce Département",
        help_text="Facultatif : remplace « MDS de territoire » ou « MDS de proximité » à l'écran et sur les courriers. "
                  "Ne change pas les accès, qui dépendent du type et du rattachement ci-dessus.")

    class Meta:
        ordering = ['code_mds']
        indexes = [
            models.Index(fields=['code_mds']),
            models.Index(fields=['ville', 'active']),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.type_mds == self.PROXIMITE and not self.mds_territoire_id:
            raise ValidationError({'mds_territoire': "Une MDS de proximité dépend d'une MDS de territoire."})
        if self.type_mds == self.TERRITOIRE:
            self.mds_territoire = None
        if self.mds_territoire_id and self.mds_territoire_id == self.pk:
            raise ValidationError({'mds_territoire': "Une MDS ne peut pas dépendre d'elle-même."})

    @property
    def libelle_type(self):
        if self.type_structure_id:
            return self.type_structure.nom
        return "MDS de territoire" if self.type_mds == self.TERRITOIRE else "MDS de proximité"

    @property
    def type_avec_article(self):
        """« de la MDS de territoire », « du Centre médico-social », « de l'antenne »."""
        from core.vocabulaire import Terme
        return Terme(self.libelle_type, self.type_structure.feminin if self.type_structure_id else True).du

    @staticmethod
    def _norme(texte):
        import re
        import unicodedata
        t = "".join(c for c in unicodedata.normalize("NFD", str(texte or "")) if unicodedata.category(c) != "Mn")
        t = re.sub(r"[^A-Z0-9]+", " ", t.upper()).strip()
        return re.sub(r"\b(ST|STE)\b", lambda m: "SAINT" if m.group(1) == "ST" else "SAINTE", t)

    def couvre(self, code_postal, ville):
        """Le secteur couvre-t-il cette adresse ? Paris, Lyon et Marseille : par arrondissement (69003 = « Lyon 3e »
        = INSEE 69383) ; ailleurs : par ville ou code postal."""
        from core.utils import arrondissements
        cp, v = (code_postal or "").strip(), self._norme(ville)
        cles = {cp, v} - {""}
        arr = arrondissements.cles(cp)
        if arr:                                          # une partie de la ville seulement, pas la ville entière
            cles |= arr
            cles.discard(arrondissements.arrondissement(cp)[0])
        return any(self._norme(c) in cles for c in (self.communes or []))

    @classmethod
    def pour_adresse(cls, code_postal, ville):
        if not (code_postal or ville):
            return []
        return [m for m in cls.objects.filter(active=True).exclude(communes=[]).order_by('type_mds', 'nom')
                if m.couvre(code_postal, ville)]

    def __str__(self):
        return f"{self.code_mds} - {self.nom} ({self.ville})"

    # ----------------------------------------------------------------------
    # LOGIQUE UTILISATEURS (Branchée sur CAPACITÉS)
    # ----------------------------------------------------------------------

    def get_utilisateurs_par_capacite(self, nom_capacite):
        """
        Cherche les utilisateurs actifs de cette MDS possédant une capacité précise.
        CORRECTION : Utilisation d'un dictionnaire de filtre dynamique pour éviter la SyntaxError.
        """
        # 1. On récupère les IDs des agents liés à cette MDS via UserMDSProfile
        ids_utilisateurs = UserMDSProfile.objects.filter(
            mds=self, actif=True
        ).values_list('user_id', flat=True)

        # 2. CORE : capacité portée par un profil actif de l'utilisateur
        return User.objects.filter(
            id__in=ids_utilisateurs,
            is_active=True,
            profils__actif=True,
            profils__capacites__code=nom_capacite,
        ).distinct()

    def get_utilisateurs_actifs(self):
        """Retourne tous les utilisateurs liés à cette MDS (actifs en système et en profil)."""
        ids_utilisateurs = UserMDSProfile.objects.filter(
            mds=self, actif=True
        ).values_list('user_id', flat=True)
        return User.objects.filter(id__in=ids_utilisateurs, is_active=True)

    # ----------------------------------------------------------------------
    # ACTIONS RH
    # ----------------------------------------------------------------------

    def ajouter_utilisateur(self, user, principale=False, peut_gerer=False):
        """Inscrit un utilisateur dans la MDS."""
        profile, created = UserMDSProfile.objects.update_or_create(
            user=user,
            mds=self,
            defaults={
                'principale': principale,
                'peut_gerer_utilisateurs': peut_gerer,
                'actif': True
            }
        )
        return profile

    def retirer_utilisateur(self, user):
        """Désactive le lien entre un utilisateur et la MDS (pas de suppression physique)."""
        return UserMDSProfile.objects.filter(user=user, mds=self).update(actif=False)

    # ----------------------------------------------------------------------
    # MÉTHODES MÉTIER & DISPO
    # ----------------------------------------------------------------------

    def est_ouverte(self):
        """Vérifie l'ouverture selon l'heure locale."""
        maintenant = timezone.localtime()
        jour_actuel = maintenant.weekday()
        horaire = self.horaires.filter(jour=jour_actuel).first()
        if not horaire:
            return False
        return horaire.heure_ouverture <= maintenant.time() <= horaire.heure_fermeture

    def get_capacite_actuelle(self):
        return UserMDSProfile.objects.filter(mds=self, actif=True).count()

    def get_pourcentage_occupation(self):
        if self.nb_agents_max > 0:
            return round((self.get_capacite_actuelle() / self.nb_agents_max) * 100, 1)
        return 0

    # ----------------------------------------------------------------------
    # SÉCURITÉ (Système Unifié)
    # ----------------------------------------------------------------------

    def peut_etre_vue_par(self, user):
        return user.is_authenticated

    def peut_etre_modifiee_par(self, user):
        """
        Une MDS ne peut être modifiée que par un superutilisateur 
        ou un cadre rattaché à CETTE MDS ayant le droit de gestion.
        """
        if user.a_la_capacite('peut_administrer'):  # inclut le superuser
            return True
        return UserMDSProfile.objects.filter(
            user=user, mds=self, peut_gerer_utilisateurs=True, actif=True
        ).exists()

    def peut_gerer_comptes(self, user):
        """
        Gestion des comptes et droits de cette MDS (jamais l'accès aux dossiers) :
        - gestionnaire des accès / administrateur : toutes les MDS
        - gestionnaire local : cadre de CETTE MDS ayant le droit de gestion
        """
        if user.a_la_capacite('peut_gerer_acces'):
            return True
        return UserMDSProfile.objects.filter(
            user=user, mds=self, peut_gerer_utilisateurs=True, actif=True
        ).exists()

    @property
    def coordonnees_completes(self):
        return f"{self.adresse}, {self.code_postal} {self.ville}"


# ==========================================================================
# 2. MODÈLE HORAIRES
# ==========================================================================

class HoraireMDS(TimestampedMixin):
    JOURS_SEMAINE = [(0, 'Lundi'), (1, 'Mardi'), (2, 'Mercredi'), (3, 'Jeudi'), (4, 'Vendredi'), (5, 'Samedi'), (6, 'Dimanche')]

    mds = models.ForeignKey(MDS, on_delete=models.CASCADE, related_name='horaires')
    jour = models.IntegerField(choices=JOURS_SEMAINE)
    heure_ouverture = models.TimeField()
    heure_fermeture = models.TimeField()
    pause_debut = models.TimeField(null=True, blank=True)
    pause_fin = models.TimeField(null=True, blank=True)

    type_jour = models.CharField(
        max_length=20, 
        choices=[('NORMAL', 'Jour normal'), ('FERIE', 'Jour férié'), ('EXCEPTION', 'Exceptionnel')],
        default='NORMAL'
    )

    class Meta:
        ordering = ['mds', 'jour']
        unique_together = ['mds', 'jour']

    def __str__(self):
        return f"{self.mds.code_mds} - {self.get_jour_display()}"


# ==========================================================================
# 3. MODÈLE PROFIL UTILISATEUR MDS (Liaison Pivot)
# ==========================================================================

class UserMDSProfile(AuditedMixin):
    """
    Définit les droits territoriaux d'un utilisateur.
    C'est ici que l'on sait si un agent 'appartient' à une MDS.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='profils_mds')
    mds = models.ForeignKey(MDS, on_delete=models.CASCADE, related_name='profils_utilisateurs')
    
    principale = models.BooleanField(default=False, help_text="MDS de rattachement par défaut")
    peut_gerer_utilisateurs = models.BooleanField(default=False, help_text="Droit d'administration locale (Cadre)")
    peut_voir_statistiques = models.BooleanField(default=False)
    
    actif = models.BooleanField(default=True)
    date_debut = models.DateField(default=timezone.now)
    date_fin = models.DateField(null=True, blank=True)
    
    # Fonction dans cette MDS : choisie dans la liste, et son intitulé tel qu'il apparaît sur les courriers
    DIRECTEUR, ADJOINT_ENFANCE, ADJOINT_PREVENTION = 'DIRECTEUR', 'ADJOINT_ENFANCE', 'ADJOINT_PREVENTION'
    MEDECIN_PMI, SECRETAIRE_GENERAL = 'MEDECIN_PMI', 'SECRETAIRE_GENERAL'
    CADRE_PROXIMITE, ADJOINT_PROXIMITE, AUTRE = 'CADRE_PROXIMITE', 'ADJOINT_PROXIMITE', 'AUTRE'
    FONCTIONS = [
        ('', "—"),
        (DIRECTEUR, "Directeur / directrice (CODIR)"), (ADJOINT_ENFANCE, "Adjoint(e) enfance (CODIR)"),
        (ADJOINT_PREVENTION, "Adjoint(e) prévention (CODIR)"), (MEDECIN_PMI, "Médecin PMI (CODIR)"),
        (SECRETAIRE_GENERAL, "Secrétaire général(e) (CODIR)"),
        (CADRE_PROXIMITE, "Cadre de proximité"), (ADJOINT_PROXIMITE, "Adjoint(e) de proximité"),
        (AUTRE, "Autre (intitulé libre)"),
    ]
    CODIR = {DIRECTEUR, ADJOINT_ENFANCE, ADJOINT_PREVENTION, MEDECIN_PMI, SECRETAIRE_GENERAL}
    FONCTIONS_PROXIMITE = {CADRE_PROXIMITE, ADJOINT_PROXIMITE}
    INTITULES = {DIRECTEUR: "Directeur", ADJOINT_ENFANCE: "Adjoint enfance",
                 ADJOINT_PREVENTION: "Adjoint prévention", MEDECIN_PMI: "Médecin PMI",
                 SECRETAIRE_GENERAL: "Secrétaire général", CADRE_PROXIMITE: "Cadre de proximité",
                 ADJOINT_PROXIMITE: "Adjoint de proximité"}
    fonction = models.CharField("Fonction", max_length=20, choices=FONCTIONS, blank=True)
    role_specifique = models.CharField(
        "Intitulé de la fonction (sur les courriers)", max_length=150, blank=True,
        help_text="Proposé d'après la fonction (ex. « Directrice de la MDS de territoire de Ville Centre ») : "
                  "à corriger (féminin, précision) si besoin.")
    equipe_ip = models.BooleanField(
        "Équipe IP", default=False,
        help_text="Désigné(e) par le cadre pour évaluer les informations préoccupantes : proposé(e) en premier "
                  "pour les binômes. Le cadre peut toujours choisir quelqu'un d'autre.")
    herite_de = models.ForeignKey(
        'self', on_delete=models.CASCADE, null=True, blank=True, related_name='acces_herites',
        help_text="Accès donné automatiquement à un membre du CODIR de la MDS de territoire sur ses MDS de proximité.")
    bureau = models.CharField(max_length=50, blank=True)
    telephone_interne = models.CharField(max_length=20, blank=True)

    class Meta:
        unique_together = ['user', 'mds']
        indexes = [
            models.Index(fields=['user', 'actif']),
            models.Index(fields=['mds', 'actif']),
        ]

    def __str__(self):
        return f"{self.user.username} @ {self.mds.code_mds}"

    def intitule_propose(self):
        debut = self.INTITULES.get(self.fonction)
        if not debut:
            return ""
        nom = self.mds.nom.strip()
        for prefixe in ("MDS", self.mds.libelle_type):        # « Directeur de la MDS … MDS TEST 01 »
            if nom.upper().startswith(prefixe.upper() + " "):
                nom = nom[len(prefixe) + 1:]
        return f"{debut} {self.mds.type_avec_article} {nom}"

    @property
    def intitule(self):
        """Ce qui s'affiche et se signe : l'intitulé saisi, sinon celui de la fonction ; pour un accès hérité,
        la fonction exercée dans la MDS de territoire."""
        if self.herite_de_id:
            return self.herite_de.intitule
        return self.role_specifique or self.intitule_propose()

    def save(self, *args, **kwargs):
        if self.fonction and self.fonction != self.AUTRE and not self.role_specifique:
            self.role_specifique = self.intitule_propose()
        super().save(*args, **kwargs)

    @property
    def est_actif(self):
        if not self.actif:
            return False
        if self.date_fin and self.date_fin < timezone.now().date():
            return False
        return True


# ==========================================================================
# 4. RÉCEPTION ET ACCUEIL
# ==========================================================================

class MDSReception(AuditedMixin):
    """
    Salle de réception d'une MDS.
    
    Les horaires définis ici (horaire_debut/horaire_fin) sont les HORAIRES GLOBAUX
    de disponibilité de la salle, indépendamment des plannings individuels des agents
    (gérés via DemiJourneeReception).
    """
    mds = models.ForeignKey(MDS, on_delete=models.CASCADE, related_name='salles_reception')
    nom = models.CharField(max_length=100)
    type_salle = models.CharField(max_length=20, default='BUREAU')
    capacite = models.PositiveIntegerField(default=1)
    actif = models.BooleanField(default=True)
    horaire_debut = models.TimeField(default='09:00')
    horaire_fin = models.TimeField(default='17:00')
# salle externe
    est_externe = models.BooleanField(default=False)
    mds_origine = models.ForeignKey(
        'MDS', on_delete=models.SET_NULL, null=True, blank=True,
        help_text="MDS qui a créé cette salle externe (filtrage territorial)"
    )

# ✅ NOUVEAUX CHAMPS - Disponibilité par jour de la semaine
    disponible_lundi = models.BooleanField(
        default=True,
        verbose_name="Disponible le lundi",
        help_text="Cocher si la salle est ouverte le lundi"
    )
    disponible_mardi = models.BooleanField(
        default=True,
        verbose_name="Disponible le mardi"
    )
    disponible_mercredi = models.BooleanField(
        default=True,
        verbose_name="Disponible le mercredi"
    )
    disponible_jeudi = models.BooleanField(
        default=True,
        verbose_name="Disponible le jeudi"
    )
    disponible_vendredi = models.BooleanField(
        default=True,
        verbose_name="Disponible le vendredi"
    )
    disponible_samedi = models.BooleanField(
        default=False,
        verbose_name="Disponible le samedi"
    )
    disponible_dimanche = models.BooleanField(
        default=False,
        verbose_name="Disponible le dimanche"
    )

    def __str__(self):
        return f"{self.nom} ({self.mds.code_mds})"
    

class DemiJourneeReception(TimestampedMixin):
    agent = models.ForeignKey(User, on_delete=models.CASCADE, related_name='demi_journees_reception')
    mds = models.ForeignKey(MDS, on_delete=models.CASCADE, related_name='demi_journees_reception')
    jour_semaine = models.IntegerField(choices=HoraireMDS.JOURS_SEMAINE)
    type_demi_journee = models.CharField(max_length=20, choices=[('MATIN', 'Matin'), ('APRES_MIDI', 'Après-midi')])
    # Lieu de la permanence (MDS, externe, etc.)
    type_lieu = models.CharField(max_length=10, choices=[('MDS', 'En MDS'), ('EXTERNE', 'Lieu externe')], default='MDS')
    lieu_externe = models.CharField(max_length=100, blank=True, help_text="Nom du lieu si externe (CCAS, école, etc.)")
    actif = models.BooleanField(default=True)

    # ✅ On enlève les default ici, ils seront gérés dans save()
    heure_debut = models.TimeField(
        verbose_name="Heure de début",
        help_text="Heure de début de la demi-journée (ex: 9h pour le matin, 13h30 pour l'après-midi)"
    )
    heure_fin = models.TimeField(
        verbose_name="Heure de fin",
        help_text="Heure de fin de la demi-journée (ex: 12h pour le matin, 17h pour l'après-midi)"
    )
    
    class Meta:
        unique_together = ['agent', 'mds', 'jour_semaine', 'type_demi_journee']
        verbose_name = "Demi-journée de réception"
        verbose_name_plural = "Demi-journées de réception"
    
    def __str__(self):
        jour_nom = dict(HoraireMDS.JOURS_SEMAINE).get(self.jour_semaine, "Inconnu")
        periode = "Matin" if self.type_demi_journee == 'MATIN' else "Après-midi"
        return f"{self.agent.get_full_name()} - {jour_nom} {periode}"
    
    def save(self, *args, **kwargs):
        """Définir les horaires par défaut selon le type de demi-journée"""
        # Seulement si les horaires ne sont pas déjà définis
        if not self.heure_debut or not self.heure_fin:
            if self.type_demi_journee == 'MATIN':
                self.heure_debut = self.heure_debut or time(9, 0)
                self.heure_fin = self.heure_fin or time(12, 0)
            elif self.type_demi_journee == 'APRES_MIDI':
                self.heure_debut = self.heure_debut or time(13, 30)
                self.heure_fin = self.heure_fin or time(17, 0)
        
        super().save(*args, **kwargs)
    
    def clean(self):
        """Validation des horaires"""
        from django.core.exceptions import ValidationError
        errors = {}
        
        if self.heure_debut >= self.heure_fin:
            errors['heure_fin'] = "L'heure de fin doit être après l'heure de début."
        
        # Validation cohérence matin/après-midi - stricte pour respecter la pause 12h-13h
        if self.type_demi_journee == 'MATIN' and self.heure_fin > time(12, 0):
            errors['heure_fin'] = "Une demi-journée 'Matin' ne peut pas se terminer après 12h (pause obligatoire)."
        
        if self.type_demi_journee == 'APRES_MIDI' and self.heure_debut < time(13, 0):
            errors['heure_debut'] = "Une demi-journée 'Après-midi' ne peut pas commencer avant 13h (pause obligatoire)."
        
        if errors:
            raise ValidationError(errors)


# ==========================================================================
# 5. SIGNAUX (Synchronisation MDS Principale)
# ==========================================================================

@receiver(post_save, sender=UserMDSProfile)
def sync_user_mds_principale(sender, instance, **kwargs):
    """Synchronise le champ mds_principale_id de l'utilisateur"""
    
    # 1. Un seul profil principal par utilisateur
    if instance.principale and instance.est_actif:
        UserMDSProfile.objects.filter(
            user=instance.user, principale=True
        ).exclude(pk=instance.pk).update(principale=False)
    
    # 2. Synchronisation du champ mds_principale_id
    if instance.principale and instance.actif and instance.est_actif:
        # Si ce profil est principal ET actif → on affecte cette MDS
        instance.user.mds_principale_id = instance.mds_id
        instance.user.save(update_fields=['mds_principale_id'])
    else:
        # Si ce profil n'est plus principal ou inactif
        # On retire la MDS principale SEULEMENT si c'était celle-ci
        if instance.user.mds_principale_id == instance.mds_id:
            # Cherche si l'utilisateur a un AUTRE profil principal actif
            autre_profil_principal = UserMDSProfile.objects.filter(
                user=instance.user,
                principale=True,
                actif=True
            ).exclude(pk=instance.pk).first()
            
            if autre_profil_principal:
                # Si oui, on bascule vers cet autre profil
                instance.user.mds_principale_id = autre_profil_principal.mds_id
            else:
                # Sinon, on met à NULL
                instance.user.mds_principale_id = None
            
            instance.user.save(update_fields=['mds_principale_id'])

@receiver(pre_delete, sender=UserMDSProfile)
def clean_user_mds_on_delete(sender, instance, **kwargs):
    """Nettoyage lors de la suppression d'un profil MDS"""
    if instance.user.mds_principale_id == instance.mds_id:
        # On retire la MDS principale
        instance.user.mds_principale_id = None
        instance.user.save(update_fields=['mds_principale_id'])

@receiver(post_save, sender=MDS)
def sync_responsable_mds(sender, instance, **kwargs):
    """Synchronise automatiquement le responsable avec UserMDSProfile"""
    if instance.responsable:
        UserMDSProfile.objects.update_or_create(
            user=instance.responsable,
            mds=instance,
            defaults={
                'peut_gerer_utilisateurs': True,
                'actif': True,
                'principale': False  # ou True si vous voulez
            }
        )
# ==========================================================================
# 6. SIGNAL AUTO-CADRE : peut_gerer_utilisateurs automatique pour les cadres
# ==========================================================================

@receiver(post_save, sender=UserMDSProfile)
def auto_cadre_peut_gerer(sender, instance, **kwargs):
    """
    Auto-attribution : si l'agent est cadre, il peut automatiquement 
    gérer les utilisateurs et voir les statistiques.
    S'exécute à la création ET à chaque modification du profil MDS.
    """
    # Un accès hérité du CODIR ne donne pas la gestion des comptes de la MDS de proximité
    if instance.herite_de_id:
        return
    # CORE : un cadre est un utilisateur ayant la capacité 'peut_valider'
    if instance.user.est_cadre:
        # Mise à jour directe en base pour éviter les boucles infinies
        UserMDSProfile.objects.filter(pk=instance.pk).update(
            peut_gerer_utilisateurs=True,
            peut_voir_statistiques=True
        )
    # Optionnel : retirer les droits si l'utilisateur n'est plus cadre
    # (décommente si besoin)
    # else:
    #     UserMDSProfile.objects.filter(pk=instance.pk).update(
    #         peut_gerer_utilisateurs=False,
    #         peut_voir_statistiques=False
    #     )


# ==========================================================================
# 7. CODIR DE LA MDS DE TERRITOIRE : accès aux MDS de proximité rattachées
# ==========================================================================

def synchroniser_acces_codir(profil):
    """Crée, met à jour ou retire les accès hérités d'un profil sur les MDS de proximité de sa MDS de territoire.
    Un agent déjà rattaché lui-même à la MDS de proximité (médecin PMI sur les deux MDS…) garde son propre profil."""
    if profil.herite_de_id:
        return
    voulu = (profil.fonction in UserMDSProfile.CODIR and profil.mds.type_mds == MDS.TERRITOIRE)
    cibles = set(profil.mds.mds_proximite.values_list('pk', flat=True)) if voulu else set()
    for h in profil.acces_herites.all():
        if h.mds_id not in cibles:
            h.delete()
    for mds_id in cibles:
        direct = UserMDSProfile.objects.filter(user=profil.user, mds_id=mds_id, herite_de__isnull=True).exists()
        if direct:
            continue
        UserMDSProfile.objects.update_or_create(
            user=profil.user, mds_id=mds_id,
            defaults={'herite_de': profil, 'actif': profil.actif, 'date_fin': profil.date_fin, 'principale': False,
                      'fonction': '', 'role_specifique': '', 'peut_gerer_utilisateurs': False,
                      'peut_voir_statistiques': profil.peut_voir_statistiques})


@receiver(post_save, sender=UserMDSProfile)
def acces_codir_profil(sender, instance, **kwargs):
    synchroniser_acces_codir(instance)


@receiver(post_save, sender=MDS)
def acces_codir_mds(sender, instance, **kwargs):
    """Une MDS change de type ou de rattachement : on recalcule les accès du CODIR concerné."""
    UserMDSProfile.objects.filter(mds=instance, herite_de__isnull=False).exclude(
        herite_de__mds_id=instance.mds_territoire_id or 0).delete()
    for territoire in MDS.objects.filter(pk__in=[instance.pk, instance.mds_territoire_id or 0]):
        for p in UserMDSProfile.objects.filter(mds=territoire, herite_de__isnull=True, fonction__in=UserMDSProfile.CODIR):
            synchroniser_acces_codir(p)



# ==========================================================================
# 8. SIGNATURE NUMÉRISÉE D'UN CADRE (visa des dossiers)
# ==========================================================================

class SignatureAgent(models.Model):
    """Image de la signature d'un cadre, apposée avec son visa (initiales et date) sur les dossiers qu'il vise.
    Utilisée seulement une fois « validée » (par la direction, en administration) ; sinon, initiales et date."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='signature_numerisee')
    image = models.BinaryField(editable=False)
    type_image = models.CharField(max_length=20, default='image/png', editable=False)
    validee = models.BooleanField("Usage validé", default=False,
                                  help_text="Cochée par la direction : la signature peut être apposée sur les dossiers.")
    date_depot = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Signature numérisée"
        verbose_name_plural = "Signatures numérisées"

    def __str__(self):
        return f"Signature de {self.user.get_full_name() or self.user.username}"


def initiales(user):
    if not user:
        return ""
    morceaux = [m for m in [user.first_name, user.last_name] if m] or [user.username]
    return "".join(m[0].upper() + "." for m in " ".join(morceaux).replace("-", " ").split())
