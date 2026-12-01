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
# AidFi/management/commands/rappels_aides.py
"""Rappels de délais des AFASE (ajournement 15 jours, demande réputée refusée à 2 mois). À lancer chaque jour."""
from django.core.management.base import BaseCommand

from AidFi.services.afase_delais import envoyer_tous_les_rappels


class Command(BaseCommand):
    help = "Envoie les rappels de délais des AFASE (une seule fois chacun)."

    def handle(self, *args, **options):
        n = envoyer_tous_les_rappels()
        self.stdout.write(self.style.SUCCESS(f"{n} rappel(s) envoyé(s)."))
