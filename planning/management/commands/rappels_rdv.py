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

# planning/management/commands/rappels_rdv.py
"""Rappels de rendez-vous aux usagers par courriel. À lancer une fois par jour (tâche planifiée)."""
from datetime import date

from django.core.management.base import BaseCommand

from planning.rappels import JOURS_AVANT, envoi_actif, envoyer_rappels


class Command(BaseCommand):
    help = f"Envoie les rappels des rendez-vous prévus dans {JOURS_AVANT} jours (usagers ayant accepté)."

    def add_arguments(self, parser):
        parser.add_argument("--jour", help="Date des rendez-vous à rappeler (AAAA-MM-JJ), pour un essai")

    def handle(self, *args, **options):
        if not envoi_actif():
            self.stdout.write(self.style.WARNING("Aucun serveur de courriel configuré : aucun rappel envoyé."))
            return
        jour = date.fromisoformat(options["jour"]) if options["jour"] else None
        n = envoyer_rappels(jour)
        self.stdout.write(self.style.SUCCESS(f"{n} rappel(s) envoyé(s)."))
