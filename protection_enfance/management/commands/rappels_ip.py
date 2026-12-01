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

# protection_enfance/management/commands/rappels_ip.py
"""Envoie les rappels IP (point intermédiaire, échéance dépassée). Les listes IP le font aussi à l'ouverture."""
from django.core.management.base import BaseCommand

from protection_enfance.services.ip_circuit import envoyer_rappels


class Command(BaseCommand):
    help = "Rappels des IP : point intermédiaire atteint, délai de 3 mois dépassé"

    def handle(self, *args, **options):
        n = envoyer_rappels()
        self.stdout.write(self.style.SUCCESS(f"{n} rappel(s) envoyé(s)."))
