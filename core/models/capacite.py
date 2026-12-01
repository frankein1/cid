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

#core/models/capacite.py

from django.db import models


class Capacite(models.Model):
    """
    Capacité métier atomique.
    Une capacité représente une action fonctionnelle possible,
    indépendante du périmètre (MDS, direction, global).
    """

    code = models.CharField(
        max_length=100,
        unique=True,
        help_text="Code technique stable (snake_case)"
    )

    nom = models.CharField(
        max_length=150,
        help_text="Nom lisible (interface / admin)"
    )

    description = models.TextField(blank=True)

    actif = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Capacité"
        verbose_name_plural = "Capacités"
        ordering = ["code"]

    def __str__(self):
        return self.nom
