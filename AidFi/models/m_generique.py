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

"""
# AidFi/models/m_generique.py
Modèles GÉNÉRIQUES AidFi
"""
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, FileExtensionValidator
from django.utils import timezone
from django.core.exceptions import ValidationError
import os
import uuid

# --- CONSTANTES ---
STATUT_DEMANDE = [
    ('BROUILLON', 'Brouillon'), ('DEPOSEE', 'Déposée au cadre'), ('EN_INSTRUCTION', 'En instruction'),
    ('VALIDE', 'Validée'), ('ACCORDEE', 'Accordée'), ('REFUSEE', 'Refusée'), ('AJO', 'Ajournée'), ('ANNULEE', 'Annulée'),
    # Circuit CAP (chèques service)
    ('TRANSMISE_PAIERIE', 'Transmise à la paierie'),
    ('REMISE', 'Remise, en attente de clôture'),
    # Circuit AFASE : cadre → UAGAF (contrôle de conformité) → logiciel comptable (finances) → paierie
    ('TRANSMISE_CONTROLE', "Transmise à l'UAGAF"),
    ('PAIEMENT_DEMANDE', 'Paiement demandé (comptabilité)'),
    ('CLOTUREE', 'Clôturée'),
]

# Pièces justificatives obligatoires comptables, exigées avant l'envoi d'une AFASE à l'UAGAF
# (note de service et formulaire de demande)
PIECES_REQUISES_AFASE = [
    ('IDENTITE', "Pièces d'identité du demandeur et des enfants concernés"),
    ('LIVRET_FAMILLE', "Livret de famille ou autre justificatif du lien de filiation (à défaut : attestation CAF ou MSA)"),
    ('RIB', "RIB domicilié en France (FR…) au nom du destinataire de l'aide (demandeur ou tiers)"),
    ('DOMICILE', "Justificatif de domicile de moins de 3 mois (ou attestation d'hébergement + CNI de l'hébergeant)"),
    ('FACTURE_DEVIS', "Justificatif lié à l'objet de la demande (facture, devis : cantine, soins, loisirs…)"),
]
# Pièces acceptées à la place d'une pièce exigée
PIECES_EQUIVALENTES = {
    'LIVRET_FAMILLE': ('LIVRET_FAMILLE', 'ATTESTATION_CAF', 'FILIATION'),
}

# Statuts dans lesquels le travailleur social peut encore modifier la demande
STATUTS_MODIFIABLES = ('BROUILLON', 'EN_INSTRUCTION', 'AJO')

TYPE_PIECE_CHOICES = [
    ('IDENTITE', "Pièce d'identité"), ('LIVRET_FAMILLE', 'Livret de famille'),
    ('ATTESTATION_CAF', 'Attestation CAF ou MSA'),
    ('FILIATION', "Justificatif du lien de filiation / de la charge effective de l'enfant"),
    ('RIB', 'RIB'), ('FACTURE_DEVIS', 'Facture ou devis'), ('DOMICILE', 'Justificatif de domicile'),
    ('RESSOURCES', 'Justificatif de ressources'), ('CHARGES', 'Justificatif de charges'), ('AUTRE', 'Autre document'),
    ('DECISION', 'Decision'),
    ('REMISE_CAP', 'Feuille de remise CAP signée'),
    ('DECISION_RECOURS', 'Décision sur le recours (courrier du Président du Département ou jugement)'),
]

MAX_FILE_MB = getattr(settings, 'AIDFI_MAX_FILE_MB', 5)

# --- FONCTIONS UTILITAIRES ---
def validate_file_size(file):
    if file.size > MAX_FILE_MB * 1024 * 1024:
        raise ValidationError(f"File cannot exceed {MAX_FILE_MB} MB.")

def aide_piece_upload_path(instance, filename):
    ext = filename.split('.')[-1].lower()
    date_str = timezone.now().strftime('%Y_%m_%d')
    random_str = uuid.uuid4().hex[:8]
    base_name = f"{date_str}_{random_str}.{ext}"

    beneficiaire_code = getattr(instance.demande.beneficiaire, 'code_interne', 'UNKNOWN')
    type_aide = (instance.demande.type_aide_code or 'type').lower()
    dossier = f"{type_aide}_{instance.demande.id or 'new'}"

    return os.path.join(
        'pieces_aidfi', type_aide, beneficiaire_code, dossier,
        instance.type_piece.lower(), base_name
    )

# MODÈLES GÉNÉRIQUES
class TypeAide(models.Model):
    code = models.CharField(max_length=50, unique=True)
    nom = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        ordering = ['code']
    def __str__(self): return f"{self.code} - {self.nom}"

class MotifDemande(models.Model):
    code = models.CharField(max_length=20)
    libelle = models.CharField(max_length=300)
    type_aide = models.ForeignKey(TypeAide, on_delete=models.CASCADE, related_name='motifs_demande')
    def __str__(self): return f"{self.type_aide.code} - {self.libelle}"

class DemandeAide(models.Model):
    beneficiaire = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.CASCADE, related_name='demandes_aide')
    type_aide = models.ForeignKey(TypeAide, on_delete=models.PROTECT, related_name='demandes')
    type_aide_code = models.CharField(max_length=50, blank=True)
    motif_demande = models.ForeignKey(MotifDemande, on_delete=models.PROTECT, null=True, blank=True)
    demandeur = models.ForeignKey('beneficiaire.Beneficiaire',on_delete=models.PROTECT,related_name='demandes_formulees',help_text="Personne ayant formulé la demande (parent, jeune majeur, tuteur, etc.)")
    montant_sollicite = models.DecimalField(max_digits=8, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    statut = models.CharField(max_length=20, choices=STATUT_DEMANDE, default='BROUILLON')
    date_creation = models.DateTimeField(auto_now_add=True)
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    
    evaluation_sociale = models.TextField(blank=True)
    numero_dossier = models.CharField(max_length=100, blank=True)
    
    def get_absolute_url(self):
        """Page du dossier (utilisée par la messagerie : bouton « Ouvrir le dossier »)."""
        from django.urls import reverse
        from AidFi.models.m_afase import DemandeAFASE
        from AidFi.models.m_cap import DemandeCAP
        if isinstance(self, DemandeAFASE) or DemandeAFASE.objects.filter(pk=self.pk).exists():
            return reverse('AidFi:afase_detail', args=[self.pk])
        if isinstance(self, DemandeCAP) or DemandeCAP.objects.filter(pk=self.pk).exists():
            return reverse('AidFi:cap_detail', args=[self.pk])
        return None

    @property
    def mds(self):
        """Territoire de la demande = MDS du bénéficiaire (barrière CORE)."""
        return getattr(self.beneficiaire, 'mds', None)

    @property
    def est_modifiable(self):
        return self.statut in STATUTS_MODIFIABLES

    def statut_badge_classes(self):
        return {"BROUILLON": "bg-gray-200 text-gray-700", "DEPOSEE": "bg-blue-100 text-blue-800",
                "EN_INSTRUCTION": "bg-yellow-100 text-yellow-800", "ACCORDEE": "bg-emerald-100 text-emerald-800",
                "REFUSEE": "bg-red-100 text-red-800", "AJO": "bg-orange-100 text-orange-800",
                "TRANSMISE_PAIERIE": "bg-purple-100 text-purple-800", "REMISE": "bg-amber-100 text-amber-800",
                "TRANSMISE_CONTROLE": "bg-indigo-100 text-indigo-800", "PAIEMENT_DEMANDE": "bg-cyan-100 text-cyan-800",
                "CLOTUREE": "bg-gray-100 text-gray-600"}.get(self.statut, "bg-gray-200 text-gray-700")
    
    def save(self, *args, **kwargs):
        # Si type_aide n'est pas défini, chercher ou créer AFASE par défaut
        if not self.type_aide_id:
            try:
                # Chercher AFASE
                type_aide = TypeAide.objects.get(code='AFASE')
            except TypeAide.DoesNotExist:
                # Créer AFASE si inexistant
                from django.contrib.auth.models import User
                admin_user = User.objects.filter(is_superuser=True).first() or User.objects.first()
                type_aide = TypeAide.objects.create(
                    code='AFASE',
                    nom='Aide Financière ASE',
                    description='Aide financière pour les enfants relevant de l\'ASE',
                    actif=True,
                    cree_par=admin_user,
                )
                # Créer aussi les autres types pour plus tard
                TypeAide.objects.get_or_create(
                    code='REGIE',
                    defaults={
                        'nom': 'Régie d\'urgence',
                        'description': 'Aide financière urgente',
                        'actif': True,
                        'cree_par': admin_user,
                    }
                )
                TypeAide.objects.get_or_create(
                    code='CAP',
                    defaults={
                        'nom': 'Chèque d\'Accompagnement Personnalisé',
                        'description': 'Chèques services',
                        'actif': True,
                        'cree_par': admin_user,
                    }
                )
            
            self.type_aide = type_aide
        
        # Copier le code du type d'aide
        if self.type_aide and not self.type_aide_code:
            self.type_aide_code = self.type_aide.code
        
        super().save(*args, **kwargs)

LIBELLES_STATUT_FR = {
    'NEANT': 'Création', 'BROUILLON': 'Brouillon', 'EN_INSTRUCTION': 'En instruction',
    'DEPOSEE': 'Déposée au cadre', 'VALIDE': 'Validée', 'ACCORDEE': 'Accordée',
    'REFUSEE': 'Refusée', 'AJO': 'Ajournée', 'ANNULEE': 'Annulée',
    'TRANSMISE_PAIERIE': 'Transmise à la paierie', 'REMISE': 'Chèques remis (attente de clôture)',
    'TRANSMISE_CONTROLE': "Transmise à l'UAGAF", 'PAIEMENT_DEMANDE': 'Paiement demandé (comptabilité)',
    'CLOTUREE': 'Clôturée',
}


class SuiviDemande(models.Model):
    demande = models.ForeignKey(DemandeAide, on_delete=models.CASCADE, related_name='suivis')
    statut_precedent = models.CharField(max_length=50)
    statut_nouveau = models.CharField(max_length=50)
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    date_action = models.DateTimeField(auto_now_add=True)

    @property
    def libelle_precedent(self):
        return LIBELLES_STATUT_FR.get(self.statut_precedent, self.statut_precedent)

    @property
    def libelle_nouveau(self):
        return LIBELLES_STATUT_FR.get(self.statut_nouveau, self.statut_nouveau)
    
class PieceJustificative(models.Model):
    demande = models.ForeignKey(DemandeAide, on_delete=models.CASCADE, related_name='pieces_justificatives')
    type_piece = models.CharField(max_length=50, choices=TYPE_PIECE_CHOICES)
    document_ged = models.ForeignKey('ged.DocumentGED', on_delete=models.SET_NULL, null=True, blank=True)
    statut = models.CharField(max_length=15, choices=[('EN_ATTENTE', 'En attente'), ('VALIDE', 'Validé')], default='EN_ATTENTE')

    # ⬇️ NOUVEAUX CHAMPS (optionnels, rétrocompatibles)
    obligatoire = models.BooleanField(default=False, help_text="Document requis pour la validation")
    verifie_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pieces_verifiees',
        help_text="Cadre ayant validé ce document"
    )
    date_verification = models.DateTimeField(null=True, blank=True)
