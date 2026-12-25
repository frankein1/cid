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

# core/models/m_service_local.py
"""
Services et prestataires propres au territoire (Département, métropole ou autre collectivité).

Le nom d'une plateforme téléphonique ou d'un foyer change d'un territoire à l'autre : il se saisit en administration,
il n'est jamais écrit dans le code. Un territoire peut en avoir plusieurs pour un même usage, ou aucun (les écrans
gardent alors un libellé général). Pour ajouter un usage : l'inscrire dans USAGES et le lire avec ServiceLocal.pour().
"""

from django.db import models


class ServiceLocal(models.Model):
    PLATEFORME, MERE_ENFANT = 'PLATEFORME', 'MERE_ENFANT'
    USAGES = [(PLATEFORME, "Plateforme d'accueil ou d'écoute des usagers (Relation usager)"),
              (MERE_ENFANT, "Accueil mère-enfants : MECS, foyer (Hébergement d'urgence)")]
    usage = models.CharField("Utilisé pour", max_length=12, choices=USAGES)
    nom = models.CharField("Nom du service ou du prestataire", max_length=150,
                           help_text="Tel que les agents doivent le lire à l'écran et sur les documents.")
    ordre = models.PositiveSmallIntegerField(default=0)
    actif = models.BooleanField(
        default=True, help_text="Décoché : n'est plus proposé, reste affiché là où il est déjà choisi.")

    class Meta:
        verbose_name = "Service ou prestataire local"
        verbose_name_plural = "Services et prestataires locaux"
        ordering = ['usage', 'ordre', 'nom']
        constraints = [models.UniqueConstraint(fields=['usage', 'nom'], name='service_local_unique')]

    def __str__(self):
        return self.nom

    @classmethod
    def pour(cls, usage):
        """Services proposés aux agents pour cet usage."""
        return cls.objects.filter(usage=usage, actif=True)
