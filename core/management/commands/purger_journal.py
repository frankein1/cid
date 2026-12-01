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
