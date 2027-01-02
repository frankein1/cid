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

# ged/management/commands/entretien_ged.py
"""Entretien quotidien de la GED, à planifier chaque jour en production : signale les documents qui expirent sous
30 jours et efface du stockage les fichiers dont l'effacement avait échoué (stockage en panne).
CID le fait aussi tout seul, une fois par jour, à la première connexion."""
from django.core.management.base import BaseCommand

from ged.entretien import entretien


class Command(BaseCommand):
    help = "Alertes d'expiration des documents et effacements de fichiers à réessayer."

    def handle(self, *args, **opts):
        alertes, effaces, restants = entretien()
        self.stdout.write(f"{alertes} document(s) signalé(s), {effaces} fichier(s) effacé(s), "
                          f"{restants} fichier(s) encore à effacer.")
