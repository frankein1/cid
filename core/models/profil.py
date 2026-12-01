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

# core/models/profil.py

from django.db import models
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
        help_text="Code du profil (ex: MDS_Cadres, DITAS_Direction)"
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

    def __str__(self):
        return self.nom

