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

# connecteurs/management/commands/importer_data_inclusion.py
"""Met à jour l'offre d'insertion du territoire depuis les fichiers ouverts data·inclusion (à planifier chaque mardi :
les fichiers sont republiés le lundi).

    python manage.py importer_data_inclusion              # départements de DATA_INCLUSION_DEPARTEMENTS (par défaut : code de l'Identité du Département)
    python manage.py importer_data_inclusion --departements 13,84
"""
from django.core.management.base import BaseCommand, CommandError

from connecteurs.data_inclusion import departements, importer


class Command(BaseCommand):
    help = "Importe les services d'insertion du territoire depuis data·inclusion (fichiers ouverts)."

    def add_arguments(self, parser):
        parser.add_argument("--departements", default="")

    def handle(self, *args, **opts):
        deps = [d.strip() for d in opts["departements"].split(",") if d.strip()] or departements()
        t = importer(deps)
        if t.erreur:
            raise CommandError(t.erreur)
        self.stdout.write(self.style.SUCCESS(
            f"{t.structures} structures, {t.services} services importés, {t.retires} retirés ({', '.join(deps)})."))
