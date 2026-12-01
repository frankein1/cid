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

# messagerie/models.py - VERSION CORRIGÉE

from django.db import models
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from core.models import User
from core.mixins import AuditedMixin  # ← Seulement celui-ci
from ged.models import DocumentGED


# Prise de message usager : listes validées le 14/11 (voir docs/PRISE_MESSAGE.md)
MODE_CONTACT_CHOICES = [
    ('COURRIER', 'Courrier'),
    ('ACCUEIL_PHYSIQUE', 'Accueil physique'),
    ('TELEPHONE', 'Téléphone'),
    ('COURRIEL', 'Courriel'),
]
ISSUE_CHOICES = [
    ('COURRIER', 'Courrier'),
    ('REPONDEUR', 'Répondeur'),
    ('INJOIGNABLE', 'Injoignable'),
    ('ENTRETIEN_PRESENTIEL', 'Entretien en présentiel'),
    ('ENTRETIEN_TELEPHONIQUE', 'Entretien téléphonique'),
    ('COURRIEL', 'Courriel'),
]
# Motifs de contact : plusieurs cases possibles. Chaque nouveau module ajoute les siens.
MOTIFS_CONTACT = [
    ('LOGEMENT', 'Logement'),
    ('INSERTION', 'Insertion'),
    ('AIDE_FINANCIERE', 'Aide financière'),
    ('ADULTE_VULNERABLE', 'Adulte vulnérable'),
    ('BUDGET_CESF', 'Budget (CESF)'),
    ('REAFFECTATION', 'Réaffectation'),
    ('AUTRE', 'Autre'),
]


DECISION_REAFFECTATION_CHOICES = [
    ('ACCEPTEE', 'Demande acceptée : transfert effectué'),
    ('REFUSEE', 'Demande refusée'),
]


class Message(AuditedMixin):  # ✅ Seulement AuditedMixin
    """Message 1-à-1 avec copie optionnelle et pièces jointes GED"""
    
    # Participants
    expediteur = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='messages_envoyes'
    )
    
    destinataire = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='messages_recus'
    )
    
    copie = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='messages_en_copie',
        help_text="Cadre ou autre personne en copie"
    )
    
    # Liaison directe au bénéficiaire
    beneficiaire = models.ForeignKey(
        'beneficiaire.Beneficiaire',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='messages',
        help_text="Bénéficiaire concerné par ce message"
    )
    
    # Contenu
    objet = models.CharField(max_length=255)
    contenu = models.TextField()
    
    # Pièces jointes via GED
    pieces_jointes = models.ManyToManyField(
        DocumentGED,
        blank=True,
        related_name='messages_lies',
        help_text="Documents GED attachés au message"
    )
    
    # Lien générique vers un objet métier (optionnel)
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    object_id = models.PositiveIntegerField(null=True, blank=True)
    objet_lie = GenericForeignKey('content_type', 'object_id')
    
    reference = models.CharField(max_length=100, blank=True)
    
    # Fil de conversation
    reponse_a = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reponses'
    )
    
    # Demande de réaffectation (motif REAFFECTATION) : MDS demandeuse, décision du cadre de la MDS d'origine
    mds_demandeuse = models.ForeignKey(
        'mds.MDS', on_delete=models.SET_NULL, null=True, blank=True, related_name='demandes_reaffectation',
        help_text="MDS qui demande la réaffectation de l'usager")
    decision_reaffectation = models.CharField(
        max_length=10, blank=True, choices=DECISION_REAFFECTATION_CHOICES)
    decision_reaffectation_par = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='decisions_reaffectation')
    decision_reaffectation_le = models.DateTimeField(null=True, blank=True)
    motif_refus = models.TextField(blank=True)

    # Métadonnées
    PRIORITE_CHOICES = [
        ('normale', 'Normale'),
        ('importante', 'Importante'),
        ('urgente', 'Urgente'),
    ]
    priorite = models.CharField(
        max_length=20,
        choices=PRIORITE_CHOICES,
        default='normale'
    )
    
    # Prise de message usager (message lié à un bénéficiaire) : mode demandé, motifs, réponse du destinataire
    mode_contact = models.CharField("Mode de contact demandé", max_length=20, choices=MODE_CONTACT_CHOICES,
                                    blank=True, default='')
    motifs_contact = models.JSONField("Motifs de contact", default=list, blank=True)
    issue = models.CharField("Issue de la réponse", max_length=30, choices=ISSUE_CHOICES, blank=True, default='')
    reponse_texte = models.TextField("Réponse", blank=True, default='')
    reponse_le = models.DateTimeField("Réponse effectuée le", null=True, blank=True)
    # Prise de message usager : date à laquelle l'agent doit rappeler (J+3 jours ouvrés par défaut côté formulaire)
    date_rappel = models.DateField(
        "Rappel souhaité avant le", null=True, blank=True,
        help_text="Renseignée pour une prise de message : l'agent doit rappeler l'usager avant cette date.")
    # Motifs approfondis
    MOTIF_CHOICES = [
        # Dossier et suivi
        ('suivi_dossier', 'Suivi de dossier'),
        ('piece_manquante', 'Pièce manquante'),
        ('validation_document', 'Validation de document'),
        ('mise_a_jour_situation', 'Mise à jour situation'),
        
        # Rendez-vous et planning
        ('demande_rdv', 'Demande de rendez-vous'),
        ('modification_rdv', 'Modification de rendez-vous'),
        ('annulation_rdv', 'Annulation de rendez-vous'),
        ('compte_rendu_rdv', 'Compte-rendu de rendez-vous'),
        
        # Bénéficiaire
        ('demande_beneficiaire', 'Demande du bénéficiaire'),
        ('information_beneficiaire', 'Information sur le bénéficiaire'),
        ('changement_situation', 'Changement de situation'),
        ('urgence_sociale', 'Urgence sociale'),
        
        # Financier
        ('question_aide', 'Question sur aide financière'),
        ('justificatif_paiement', 'Justificatif de paiement'),
        ('reclamation_paiement', 'Réclamation de paiement'),
        
        # Coordination
        ('coordination_equipe', 'Coordination équipe'),
        ('transmission_info', 'Transmission d\'information'),
        ('demande_avis', 'Demande d\'avis'),
        ('validation_cadre', 'Validation cadre'),
        
        # Administratif
        ('question_procedure', 'Question sur procédure'),
        ('demande_support', 'Demande de support'),
        ('signalement', 'Signalement'),
        
        # Autre
        ('autre', 'Autre motif'),
    ]
    motif = models.CharField(
        max_length=30,
        choices=MOTIF_CHOICES,
        default='autre',
        help_text="Motif du message"
    )
    
   
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['expediteur', '-created_at']),
            models.Index(fields=['destinataire', '-created_at']),
            models.Index(fields=['copie', '-created_at']),
            models.Index(fields=['beneficiaire', '-created_at']),
            models.Index(fields=['motif']),
        ]
    
    def __str__(self):
        beneficiaire_info = f" - {self.beneficiaire}" if self.beneficiaire else ""
        return f"{self.objet}{beneficiaire_info} - {self.expediteur.username} → {self.destinataire.username}"
    
    @property
    def fil_conversation(self):
        """Retourne le fil complet de conversation"""
        if self.reponse_a:
            racine = self.reponse_a
            while racine.reponse_a:
                racine = racine.reponse_a
            return Message.objects.filter(
                models.Q(id=racine.id) | models.Q(reponse_a=racine)
            ).order_by('created_at')
        return Message.objects.filter(
            models.Q(id=self.id) | models.Q(reponse_a=self)
        ).order_by('created_at')
    
    def nb_non_lus_pour(self, user):
        """Compte les messages non lus dans le fil pour cet utilisateur"""
        messages = self.fil_conversation.filter(
            models.Q(destinataire=user) | models.Q(copie=user)
        )
        return messages.exclude(
            statuts_lecture__utilisateur=user,
            statuts_lecture__lu=True
        ).count()


class StatutLecture(models.Model):
    """Statut de lecture par utilisateur"""
    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name='statuts_lecture'
    )
    utilisateur = models.ForeignKey(User, on_delete=models.CASCADE)
    lu = models.BooleanField(default=False)
    date_lecture = models.DateTimeField(null=True, blank=True)
    
    TYPE_RECEPTION_CHOICES = [
        ('destinataire', 'Destinataire'),
        ('copie', 'Copie'),
    ]
    type_reception = models.CharField(
        max_length=20,
        choices=TYPE_RECEPTION_CHOICES,
        default='destinataire'
    )
    
    class Meta:
        unique_together = ('message', 'utilisateur')
        indexes = [
            models.Index(fields=['utilisateur', 'lu']),
        ]
