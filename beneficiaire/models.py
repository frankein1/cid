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

# beneficiaire/models.py
"""
Modèles pour l'application bénéficiaire - VERSION RÉSEAU FAMILIAL & CORE
FICHIER 100% CORRIGÉ - Sécurité via a_la_capacite() et UserMDSProfile
"""

from django.db import models
from django.conf import settings
from django.utils import timezone
import random
import string
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.db.models import Q


class ValeurListe(models.Model):
    """
    Listes de valeurs de la fiche usager (reprises de Mon Suivi Social), modifiables en administration :
    on peut renommer, réordonner, désactiver une valeur ou en ajouter, sans toucher au code.
    """
    HEBERGEMENT, MOBILITE, CSP, ETUDES, PROTECTION, ORIENTATION = (
        'HEBERGEMENT', 'MOBILITE', 'CSP', 'ETUDES', 'PROTECTION', 'ORIENTATION')
    LISTES = [(HEBERGEMENT, "Mode d'hébergement"), (MOBILITE, "Mobilité"),
              (CSP, "Catégorie socio-professionnelle"), (ETUDES, "Niveau d'études"),
              (PROTECTION, "Mesure de protection"), (ORIENTATION, "Origine de l'orientation")]
    liste = models.CharField(max_length=12, choices=LISTES)
    libelle = models.CharField(max_length=120)
    ordre = models.PositiveSmallIntegerField(default=0)
    actif = models.BooleanField(default=True, help_text="Décoché : n'est plus proposée, reste affichée là où elle est déjà choisie")

    class Meta:
        ordering = ['liste', 'ordre', 'libelle']
        unique_together = ('liste', 'libelle')
        verbose_name = "Valeur de liste (fiche usager)"
        verbose_name_plural = "Listes de valeurs (fiche usager)"

    def __str__(self):
        return self.libelle


class BeneficiaireManager(models.Manager):
    """
    Gestionnaire par défaut : les dossiers ARCHIVÉS (RGPD) sont masqués partout dans CID
    (recherches, listes, fiches, agenda…). Seule la page d'archivage les voit, via Beneficiaire.tous.
    """
    def get_queryset(self):
        return super().get_queryset().exclude(statut='ARCHIVE')


class Beneficiaire(models.Model):
    STATUT_CHOICES = [
        ('ACTIF', 'Actif'),
        ('INACTIF', 'Inactif'),
        ('SORTI', 'Sorti'),
        ('DECEDE', 'Décédé'),
        ('ARCHIVE', 'Archivé'),
    ]

    MOTIF_SORTIE_CHOICES = [
        ('SEPARATION', 'Séparation'),
        ('DIVORCE', 'Divorce'),
        ('DECES', 'Décès'),
        ('DEMENAGEMENT', 'Déménagement'),
        ('PLACEMENT', 'Placement'),
        ('MAJORITE', 'Majorité'),
        ('FIN_DROITS', 'Fin de droits'),
        ('AUTRE', 'Autre'),
    ]

    # Identification
    code_interne = models.CharField(max_length=20, unique=True, blank=True, null=True)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='ACTIF')
    
    marital_status = models.CharField(
        max_length=50,
        choices=[
            ('CELIBATAIRE', 'Célibataire'),
            ('MARIE', 'Marié(e)'),
            ('PACSE', 'Pacsé(e)'),
            ('CONCUBINAGE', 'En concubinage'),
            ('DIVORCE', 'Divorcé(e)'),
            ('VEUF', 'Veuf/Veuve'),
            ('SEPARE', 'Séparé(e)'),
        ],
        blank=True, null=True, verbose_name="Situation familiale"
    )

    # État civil
    civilite = models.CharField(max_length=5, choices=[('M.', 'M.'), ('MME', 'Mme')])
    nom = models.CharField(max_length=30)
    prenom = models.CharField(max_length=30)
    nom_naissance = models.CharField(max_length=30, blank=True)
    date_naissance = models.DateField()
    lieu_naissance = models.CharField(max_length=50, blank=True)
    # Codes officiels (COG INSEE) exigés par l'API Particulier pour identifier la personne
    code_insee_naissance = models.CharField(
        max_length=5, blank=True, verbose_name="Code INSEE commune de naissance",
        help_text="Code INSEE de la commune, ex. 75056 pour Paris ; vide si né(e) à l'étranger")
    code_pays_naissance = models.CharField(
        max_length=5, blank=True, default='99100', verbose_name="Code INSEE pays de naissance",
        help_text="99100 = France")
    
    # Situation personnelle / sociale (PDF AFASE)
    
    SITUATION_CHOICES = [
        ('SCOLARISE', 'Scolarisé'),
        ('ETUDIANT', 'Étudiant'),
        ('ACTIF', 'En activité'),
        ('CHOMAGE', 'Sans emploi / chômage'),
        ('RSA', 'Bénéficiaire RSA'),
        ('HANDICAP', 'Situation de handicap'),
        ('SANS_ACTIVITE', 'Sans activité'),
    ]

    situation = models.CharField(
        max_length=25,
        choices=SITUATION_CHOICES,
        blank=True,
        verbose_name="Situation actuelle"
    )

    # Administratif
    nir = models.CharField(max_length=15, blank=True)
    numero_caf = models.CharField(max_length=10, blank=True)
    numero_france_travail = models.CharField(max_length=20, blank=True, null=True)
    numero_fiscal = models.CharField(max_length=20, blank=True, null=True)
    # Points d'attention, visibles par tous les agents qui ouvrent la fiche (bandeau en haut)
    personne_vulnerable = models.BooleanField("Personne vulnérable", default=False)
    rupture_familiale = models.BooleanField("Rupture familiale", default=False)
    vff = models.BooleanField("VFF (violences faites aux femmes)", default=False)

    numero_dossier_pmi = models.CharField(
        "N° de dossier PMI", max_length=50, blank=True,
        help_text="Numéro du dossier dans le logiciel de la PMI. Le suivi médical reste dans ce logiciel : "
                  "CID n'en garde aucun contenu.")
    numero_dossier_ase = models.CharField(max_length=50, blank=True, null=True, verbose_name="N° de dossier ASE", help_text="Numéro du dossier dans le logiciel de protection de l'enfance du Département")

    # Contact
    adresse = models.TextField()
    code_postal = models.CharField(max_length=5)
    ville = models.CharField(max_length=100)
    telephone_mobile = models.CharField(max_length=20, blank=True)
    telephone_fixe = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    # Consentement de l'usager (RGPD) : sans cette case cochée, CID n'envoie aucun rappel de rendez-vous.
    accepte_rappels_courriel = models.BooleanField(
        "Accepte les rappels de rendez-vous par courriel", default=False,
        help_text="À cocher seulement si l'usager l'a demandé ou accepté. Il peut changer d'avis à tout moment.")

    # Rattachement structurel
    mds = models.ForeignKey('mds.MDS', on_delete=models.SET_NULL, null=True, related_name='beneficiaires')
    referent_mds = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='beneficiaires_suivis')

    # Sortie et décès
    date_entree = models.DateField(null=True, blank=True)
    date_sortie = models.DateField(null=True, blank=True)
    motif_sortie = models.CharField(max_length=50, choices=MOTIF_SORTIE_CHOICES, null=True, blank=True)
    detail_sortie = models.TextField(blank=True, null=True)
    est_decede = models.BooleanField(default=False)
    date_deces = models.DateField(null=True, blank=True)

    # Situation sociale (listes de valeurs modifiables en administration)
    mode_hebergement = models.ForeignKey(ValeurListe, on_delete=models.PROTECT, null=True, blank=True, related_name='+',
        limit_choices_to={'liste': 'HEBERGEMENT'}, verbose_name="Mode d'hébergement")
    mobilites = models.ManyToManyField(ValeurListe, blank=True, related_name='+',
        limit_choices_to={'liste': 'MOBILITE'}, verbose_name="Mobilité")
    categorie_socio_pro = models.ForeignKey(ValeurListe, on_delete=models.PROTECT, null=True, blank=True, related_name='+',
        limit_choices_to={'liste': 'CSP'}, verbose_name="Catégorie socio-professionnelle")
    niveau_etudes = models.ForeignKey(ValeurListe, on_delete=models.PROTECT, null=True, blank=True, related_name='+',
        limit_choices_to={'liste': 'ETUDES'}, verbose_name="Niveau d'études")
    mesure_protection = models.ForeignKey(ValeurListe, on_delete=models.PROTECT, null=True, blank=True, related_name='+',
        limit_choices_to={'liste': 'PROTECTION'}, verbose_name="Mesure de protection")
    origine_orientation = models.ForeignKey(ValeurListe, on_delete=models.PROTECT, null=True, blank=True, related_name='+',
        limit_choices_to={'liste': 'ORIENTATION'}, verbose_name="Origine de l'orientation")
    aidant = models.BooleanField("Aidant (s'occupe d'un proche)", default=False)

    # Archivage RGPD (beneficiaire/archivage.py) : dossier masqué et en lecture seule
    date_archivage = models.DateTimeField(null=True, blank=True)
    archive_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='+')
    motif_archivage = models.CharField(max_length=20, blank=True)
    statut_avant_archivage = models.CharField(max_length=20, blank=True)

    objects = BeneficiaireManager()   # sans les dossiers archivés (défaut)
    tous = models.Manager()           # y compris les dossiers archivés

    # Tracking
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='beneficiaires_crees')

    # Clés de recherche (annuaire des usagers) : calculées à l'enregistrement, jamais saisies ni affichées
    nom_phonetique = models.CharField(max_length=40, blank=True, editable=False, db_index=True)
    nom_naissance_phonetique = models.CharField(max_length=40, blank=True, editable=False, db_index=True)
    ville_cle = models.CharField(max_length=120, blank=True, editable=False, db_index=True)
    adresse_cle = models.TextField(blank=True, editable=False)
    prenom_phonetique = models.CharField(max_length=40, blank=True, editable=False, db_index=True)
    telephone_mobile_cle = models.CharField(max_length=9, blank=True, editable=False, db_index=True)
    telephone_fixe_cle = models.CharField(max_length=9, blank=True, editable=False, db_index=True)




    class Meta:
        verbose_name = "Bénéficiaire"
        ordering = ['nom', 'prenom']
        indexes = [
            models.Index(fields=['nom', 'prenom']),
            models.Index(fields=['code_interne']),
        ]

    def __str__(self):
        return f"{self.nom.upper()} {self.prenom} ({self.code_interne})"

    def calculer_cles_recherche(self):
        from core.phonetique import chiffres, cle
        self.nom_phonetique, self.prenom_phonetique = cle(self.nom), cle(self.prenom)
        self.nom_naissance_phonetique = cle(self.nom_naissance)
        from core.phonetique import norme
        self.ville_cle, self.adresse_cle = norme(self.ville), norme(self.adresse)
        self.telephone_mobile_cle, self.telephone_fixe_cle = chiffres(self.telephone_mobile), chiffres(self.telephone_fixe)

    def save(self, *args, **kwargs):
        self.calculer_cles_recherche()
        if kwargs.get('update_fields') is not None:
            kwargs['update_fields'] = set(kwargs['update_fields']) | {
                'nom_phonetique', 'nom_naissance_phonetique', 'prenom_phonetique', 'telephone_mobile_cle',
                'telephone_fixe_cle', 'ville_cle', 'adresse_cle'}
        super().save(*args, **kwargs)

    @property
    def documents_ged(self):
        """Tous les documents GED de ce bénéficiaire"""
        from ged.models import DocumentGED
        from django.contrib.contenttypes.models import ContentType
        ct = ContentType.objects.get_for_model(self)
        return DocumentGED.objects.filter(
            content_type=ct, object_id=self.id
        ).distinct()
    
    @property    
    def liens_familiaux(self):
        """Tous les liens (initiés ou reçus) de ce bénéficiaire"""
        return LienFamilial.objects.filter(
            Q(personne_a=self) | Q(personne_b=self)
        ).select_related('personne_a', 'personne_b')
        
    @property
    def enfants(self):
        """Retourne les bénéficiaires liés comme 'ENFANT' via les liens familiaux."""
        from beneficiaire.models import LienFamilial, Beneficiaire
        liens = LienFamilial.objects.filter(
            type_lien="ENFANT"
        ).filter(
            models.Q(personne_a=self) | models.Q(personne_b=self)
        )

        ids = []
        for lien in liens:
            if lien.personne_a_id != self.id:
                ids.append(lien.personne_a_id)
            if lien.personne_b_id != self.id:
                ids.append(lien.personne_b_id)

        return Beneficiaire.objects.filter(id__in=ids)


    def peut_etre_vu_par(self, user):
        """
        CORE : capacité 'peut_voir' + barrière territoriale (MDS).
        Un simple rattachement à une MDS, sans capacité, ne donne accès à rien.
        """
        if not user.is_authenticated:
            return False
        if user.a_la_capacite('peut_administrer'):   # inclut le superuser
            return True
        if not user.a_la_capacite('peut_voir'):
            return False

        if self.mds_id:
            return user.a_acces_mds(self.mds)

        # Usager sans MDS : visible si un membre de sa famille est suivi dans une MDS de l'agent
        from mds.models import UserMDSProfile
        mds_ids = UserMDSProfile.objects.filter(user=user, actif=True).values_list('mds_id', flat=True)
        return LienFamilial.objects.filter(
            Q(personne_a=self, personne_b__mds_id__in=mds_ids) |
            Q(personne_b=self, personne_a__mds_id__in=mds_ids)
        ).exists()

    # Libellé vu depuis l'autre bout du lien (lien enregistré dans un seul sens)
    LIBELLES_INVERSES = {
        'ENFANT': 'Parent (Père/Mère)',
        'PARENT': 'Enfant',
        'CONJOINT': 'Conjoint / Concubin',
        'PLACEMENT': "Personne accueillie / placée",
        'TUTEUR': 'Personne protégée (tutelle / curatelle)',
        'TIERS': 'Personne confiée',
        'AUTRE': 'Autre lien',
    }

    def reseau_familial(self, inclure_sortis=False):
        """
        Membres liés à cet usager, UNE ligne par personne, vus depuis l'usager.

        Les liens sont enregistrés dans les deux sens (A→B « Enfant » et B→A « Parent ») :
        on garde le lien qui part de l'usager (libellé direct) ; à défaut, on inverse
        le libellé du lien qui arrive vers lui.
        """
        liens = LienFamilial.objects.filter(
            Q(personne_a=self) | Q(personne_b=self)
        ).select_related('personne_a', 'personne_b').order_by('id')

        membres = {}
        for lien in liens:
            direct = (lien.personne_a_id == self.pk)
            autre = lien.personne_b if direct else lien.personne_a
            if autre is None or autre.pk == self.pk:
                continue
            if autre.statut == 'ARCHIVE' or (not inclure_sortis and autre.statut in ('SORTI', 'DECEDE')):
                continue
            # Priorité au lien direct (libellé exact)
            if autre.pk in membres and not direct:
                continue
            membres[autre.pk] = {
                'personne': autre,
                'lien': lien,
                'libelle': lien.get_type_lien_display() if direct
                           else self.LIBELLES_INVERSES.get(lien.type_lien, lien.get_type_lien_display()),
                'type_lien': lien.type_lien if direct else {'ENFANT': 'PARENT', 'PARENT': 'ENFANT'}.get(lien.type_lien, lien.type_lien),
                'vit_au_foyer': lien.vit_au_foyer,
                'est_responsable_legal': lien.est_responsable_legal,
            }

        ordre = {'CONJOINT': 0, 'PARENT': 1, 'ENFANT': 2}
        return sorted(
            membres.values(),
            key=lambda m: (ordre.get(m['type_lien'], 3),
                           m['personne'].date_naissance or timezone.now().date())
        )

    def peut_etre_consulte_par(self, user):
        """
        Consultation RESTREINTE (toutes MDS) : identité, coordonnées, référent, famille.
        Jamais les documents, aides ou messages.
        """
        return user.is_authenticated and user.a_la_capacite('peut_consulter_tous_usagers')

    def niveau_acces(self, user):
        """'complet' (MDS de l'usager), 'restreint' (consultation transversale) ou None."""
        if self.peut_etre_vu_par(user):
            return 'complet'
        if self.peut_etre_consulte_par(user):
            return 'restreint'
        return None

    def peut_etre_modifie_par(self, user):
        """✅ CORRIGÉ CORE : peut_creer + même MDS"""
        if self.statut == 'ARCHIVE':   # dossier archivé (RGPD) : lecture seule
            return False
        if user.is_superuser or user.a_la_capacite('peut_administrer'):
            return True
        return (user.a_la_capacite('peut_creer') and self.peut_etre_vu_par(user))

class LienFamilial(models.Model):
    TYPE_LIEN_CHOICES = [
        ('PARENT', 'Parent (Père/Mère)'),
        ('ENFANT', 'Enfant'),
        ('CONJOINT', 'Conjoint / Concubin'),
        ('PLACEMENT', 'Famille d\'accueil / Placement'),
        ('TUTEUR', 'Tuteur / Curateur'),
        ('TIERS', 'Tiers de confiance'),
        ('AUTRE', 'Autre lien'),
    ]

    personne_a = models.ForeignKey(
        Beneficiaire, 
        on_delete=models.CASCADE, 
        related_name='liens_inities',
        blank=True, null=True
    )
    personne_b = models.ForeignKey(
        Beneficiaire, 
        on_delete=models.CASCADE, 
        related_name='liens_recus',
        blank=True, null=True
    )
    
    type_lien = models.CharField(max_length=20, choices=TYPE_LIEN_CHOICES)
    vit_au_foyer = models.BooleanField(default=True, help_text="L'individu réside-t-il physiquement avec cette personne ?")
    est_responsable_legal = models.BooleanField(default=False)
    
    date_debut = models.DateField(default=timezone.now)
    date_fin = models.DateField(null=True, blank=True)
    commentaire = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = "Lien familial"
        verbose_name_plural = "Liens familiaux"
        unique_together = ('personne_a', 'personne_b', 'type_lien')
        indexes = [models.Index(fields=['personne_a', 'personne_b'])]

    def __str__(self):
        return f"{self.personne_a} ↔ {self.personne_b} ({self.get_type_lien_display()})"

class DocumentBeneficiaireLink(models.Model):
    TYPE_DOCUMENT_CHOICES = [
        ('IDENTITE', "Pièce d'identité"),
        ('DOMICILIATION', 'Justificatif de domicile'),
        ('RESSOURCES', 'Justificatif de ressources'),
        ('AUTRE', 'Autre document'),
    ]

    beneficiaire = models.ForeignKey(Beneficiaire, on_delete=models.CASCADE, related_name='documents')
    document_ged = models.ForeignKey('ged.DocumentGED', on_delete=models.CASCADE)
    type_document = models.CharField(max_length=50, choices=TYPE_DOCUMENT_CHOICES)
    date_creation = models.DateTimeField(auto_now_add=True)
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    valide = models.BooleanField(default=False)

@property
def enfants(self):
    from beneficiaire.models import LienFamilial
    return LienFamilial.objects.filter(
        type_lien="ENFANT"
    ).filter(
        models.Q(personne_b=self) | models.Q(personne_a=self)
    )

@receiver(pre_save, sender=Beneficiaire)
def generate_code_interne(sender, instance, **kwargs):
    if not instance.code_interne:
        prefix = "BEN"
        for _ in range(10):
            random_str = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
            code = f"{prefix}-{random_str}"
            if not Beneficiaire.tous.filter(code_interne=code).exists():
                instance.code_interne = code
                break


class TransfertMDS(models.Model):
    """Historique des changements de MDS d'un usager (jamais modifié ni supprimé)."""
    beneficiaire = models.ForeignKey(Beneficiaire, on_delete=models.CASCADE, related_name='transferts')
    mds_origine = models.ForeignKey('mds.MDS', on_delete=models.SET_NULL, null=True, related_name='transferts_sortants')
    mds_destination = models.ForeignKey('mds.MDS', on_delete=models.SET_NULL, null=True, related_name='transferts_entrants')
    referent_sortant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='transferts_sortis')
    demande_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='transferts_demandes')
    transfere_avec = models.ForeignKey(
        Beneficiaire, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
        help_text="Usager principal si transféré avec son foyer")
    date_transfert = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_transfert']
        verbose_name = "Transfert de MDS"
        verbose_name_plural = "Transferts de MDS"

    def __str__(self):
        return f"{self.beneficiaire} : {self.mds_origine} → {self.mds_destination}"


class OperationRGPD(models.Model):
    """
    Trace des archivages, désarchivages et effacements (beneficiaire/archivage.py).
    À l'effacement, le lien vers le dossier disparaît : il ne reste qu'une trace anonyme
    (MDS, dates, motif, nombre d'éléments effacés), utile aux statistiques et au contrôle.
    """
    ARCHIVAGE, DESARCHIVAGE, EFFACEMENT = 'ARCHIVAGE', 'DESARCHIVAGE', 'EFFACEMENT'
    ACTIONS = [(ARCHIVAGE, "Archivage"), (DESARCHIVAGE, "Désarchivage"), (EFFACEMENT, "Effacement définitif")]

    beneficiaire = models.ForeignKey(Beneficiaire, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='operations_rgpd')
    action = models.CharField(max_length=15, choices=ACTIONS)
    motif = models.CharField(max_length=20, blank=True)
    commentaire = models.CharField(max_length=255, blank=True)
    mds = models.ForeignKey('mds.MDS', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    derniere_activite = models.DateField(null=True, blank=True)
    elements_effaces = models.JSONField(default=dict, blank=True, help_text="Nombre d'éléments effacés, par type")
    date = models.DateTimeField(auto_now_add=True)
    par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+')

    class Meta:
        ordering = ['-date']
        verbose_name = "Opération RGPD (archivage / effacement)"
        verbose_name_plural = "Opérations RGPD (archivages / effacements)"

    def __str__(self):
        return f"{self.get_action_display()} – {self.date:%d/%m/%Y}"
from .models_budget import BudgetFoyer  # noqa: E402,F401
from .models_journal import EntretienSocial, TypeAccompagnement  # noqa: E402,F401
