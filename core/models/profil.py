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

# core/models/profil.py

from django.db import models
from core.missions import PREFIXE
from core.mixins import AuditedMixin
from core.models.capacite import Capacite


class Profil(AuditedMixin):
    """
    Profil RH / fonctionnel.
    Sert uniquement à attribuer des capacités métier.
    """

    code = models.CharField(
        max_length=100,
        unique=True,
        help_text="Code du profil (ex: MDS_Cadres, Direction_Action_Sociale)"
    )

    nom = models.CharField(max_length=150)

    description = models.TextField(blank=True)

    capacites = models.ManyToManyField(
        Capacite,
        blank=True,
        related_name="profils",
        help_text="Capacités accordées par ce profil"
    )

    actif = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Profil"
        verbose_name_plural = "Profils"
        ordering = ["code"]

    @property
    def est_mission(self):
        """Mission confiée agent par agent (core/missions.py), et non un métier."""
        return self.code.startswith(PREFIXE)

    def __str__(self):
        return self.nom

