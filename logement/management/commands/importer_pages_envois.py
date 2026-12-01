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

# logement/management/commands/importer_pages_envois.py
"""Importe le minimum de pages par type de dossier depuis un CSV (séparateur « ; »). Même logique que l'écran
d'import de l'admin (logement.services.envoi.importer_regles)."""
from django.core.management.base import BaseCommand, CommandError

from logement.services.envoi import importer_regles


class Command(BaseCommand):
    help = "Importe le minimum de pages par type de dossier depuis un fichier CSV."

    def add_arguments(self, parser):
        parser.add_argument('fichier', help="Chemin du fichier CSV (séparateur « ; »)")

    def handle(self, *args, **options):
        try:
            with open(options['fichier'], encoding='utf-8-sig', newline='') as f:
                texte = f.read()
        except OSError as e:
            raise CommandError(f"Fichier illisible : {e}")
        try:
            crees, maj = importer_regles(texte)
        except ValueError as e:
            raise CommandError(str(e))
        self.stdout.write(f"{crees} type(s) créé(s), {maj} mis à jour.")
