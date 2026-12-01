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

# AidFi/management/commands/rappels_aides.py
"""Rappels de délais des AFASE (ajournement 15 jours, demande réputée refusée à 2 mois). À lancer chaque jour."""
from django.core.management.base import BaseCommand

from AidFi.services.afase_delais import envoyer_tous_les_rappels


class Command(BaseCommand):
    help = "Envoie les rappels de délais des AFASE (une seule fois chacun)."

    def handle(self, *args, **options):
        n = envoyer_tous_les_rappels()
        self.stdout.write(self.style.SUCCESS(f"{n} rappel(s) envoyé(s)."))
