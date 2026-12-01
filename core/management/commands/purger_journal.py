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

# core/management/commands/purger_journal.py
"""Efface le journal d'activité plus ancien que la durée de conservation (12 mois par défaut,
clé de configuration JOURNAL_DUREE_MOIS). CID le fait aussi tout seul, une fois par jour, à la première connexion."""
from django.core.management.base import BaseCommand

from core import journal


class Command(BaseCommand):
    help = "Purge le journal d'activité au-delà de la durée de conservation"

    def handle(self, *args, **options):
        n = journal.purger()
        self.stdout.write(self.style.SUCCESS(f"✅ Journal d'activité : {n} ligne(s) effacée(s) "
                                             f"(conservation : {journal.duree_conservation_mois()} mois)"))
