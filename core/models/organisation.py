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

# core/models/organisation.py

"""
Organizational models
"""

from django.db import models
from core.mixins import AuditedMixin
from django.contrib.auth import get_user_model


class Service(AuditedMixin):
    """
    Organizational unit (SAPM, SL, SAS)
    """
    
    TYPES_SERVICE = [
        ('CENTRAL', 'Central service'),
        ('SUPPORT', 'Support service'),
        ('TERRITOIRE', 'Territorial service'),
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
        max_length=100,
        choices=[
            ('DITAS', 'DITAS - Direction of Territories and Social Action'),
            ('DEF', 'DEF - Child-Family Direction'),
        ],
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
