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

# core/models/organisation.py

"""
Organizational models
"""

from django.db import models
from core.mixins import AuditedMixin
from django.contrib.auth import get_user_model


class Service(AuditedMixin):
    """
    Organisation du Département : une direction, ou un service rattaché à une direction ou à un autre service.
    L'arborescence tient dans « service_parent » ; chaque Département saisit la sienne (classeur, administration).
    """
    
    TYPES_SERVICE = [
        ('DIRECTION', 'Direction'),
        ('CENTRAL', 'Service départemental'),
        ('SUPPORT', 'Service support'),
        ('TERRITOIRE', 'Service territorial'),
    ]
    
    code = models.CharField(
        max_length=20,
        unique=True,
    )
    
    nom = models.CharField(max_length=200)
    
    type_service = models.CharField(
        max_length=20,
        choices=TYPES_SERVICE,
        default='CENTRAL',
    )
    
    service_parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='services_enfants',
    )
    
    direction = models.CharField(
        "Direction (ancien champ)",
        max_length=100,
        blank=True,
        help_text="Remplacé par le rattachement à une direction.",
    )
    
    adresse = models.CharField(max_length=255, blank=True)
    contact_email = models.EmailField(max_length=100, blank=True)
    contact_telephone = models.CharField(max_length=20, blank=True)
    
    # Other information
    commentaire = models.TextField(blank=True)
    responsable_designation = models.CharField(max_length=100, blank=True)
    
    # Status
    actif = models.BooleanField(default=True)
    
    # Display order
    ordre = models.PositiveIntegerField(default=0)
    
    class Meta:
        verbose_name = "Direction ou service"
        verbose_name_plural = "Directions et services"
        ordering = ['ordre', 'nom']
        indexes = [
            models.Index(fields=['code']),
            models.Index(fields=['type_service', 'actif']),
        ]
    
    def __str__(self):
        return f"{self.code} - {self.nom}"
    
    def get_agents_actifs(self):
        """Return all active agents in the service"""
        User = get_user_model()
        return User.objects.filter(
            service_principal=self,
            is_active=True
        )
    
    def get_hierarchie(self):
        """Return service hierarchy"""
        hierarchie = [self]
        parent = self.service_parent
        while parent:
            hierarchie.insert(0, parent)
            parent = parent.service_parent
        return hierarchie
