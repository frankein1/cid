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

from django.core.management.base import BaseCommand
from ged.models import DocumentVersion
from ged.storage import SeaweedFSStorage


class Command(BaseCommand):
    help = "Nettoyage SeaweedFS (fichiers GED orphelins)"

    def handle(self, *args, **options):
        storage = SeaweedFSStorage()

        used_ids = set(
            DocumentVersion.objects.values_list("seaweedfs_id", flat=True)
        )

        try:
            all_ids = storage.list_all_file_ids()
        except NotImplementedError:
            self.stderr.write(
                "list_all_file_ids non implémenté côté SeaweedFS"
            )
            return

        for fid in all_ids - used_ids:
            storage.delete(fid)
            self.stdout.write(f"Supprimé : {fid}")
