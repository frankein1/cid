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

# core/remise_a_zero.py

# core/management/commands/remise_a_zero_nocturne.py
"""
Remise à zéro de la base de démonstration, sans interface web : prévue pour une tâche planifiée Render (cron, 23h).

Même opération que la console « Remise à zéro totale » (core/remise_a_zero.py), donc même paramétrage conservé.
Garde-fou : ne fait rien si la variable CID_REMISE_A_ZERO_TOTALE n'est pas exactement à « 1 ».
DÉMONSTRATION UNIQUEMENT : à supprimer avant la mise en service, avec core/remise_a_zero.py.
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Remise à zéro quotidienne de la base de démonstration (tâche planifiée Render)."

    def handle(self, *args, **options):
        from core import remise_a_zero as raz
        if not raz.autorisee():
            self.stdout.write("Remise à zéro non lancée : CID_REMISE_A_ZERO_TOTALE n'est pas à 1.")
            return
        if raz.en_cours():
            self.stdout.write("Remise à zéro non lancée : une remise à zéro est déjà en cours.")
            return
        self.stdout.write("Remise à zéro totale : démarrage.")
        try:
            raz._remise_a_zero(lambda texte: self.stdout.write(texte))
        except Exception as e:
            self.stderr.write(f"Échec de la remise à zéro : {e}")
            raise
        self.stdout.write("Remise à zéro terminée.")
