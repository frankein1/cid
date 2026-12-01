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
