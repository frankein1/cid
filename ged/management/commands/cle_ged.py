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
# ged/management/commands/cle_ged.py
"""
Tire au hasard une clé maîtresse pour le chiffrement de la GED (32 octets, en base64), à recopier dans la
variable d'environnement GED_CLE_MAITRESSE du serveur. La clé n'est enregistrée nulle part par CID.

    python manage.py cle_ged
"""
import base64
import os

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Génère une clé maîtresse pour GED_CLE_MAITRESSE (chiffrement de la GED)."

    def handle(self, *args, **opts):
        self.stdout.write(base64.b64encode(os.urandom(32)).decode())
        self.stderr.write("⚠️ Recopiez-la dans GED_CLE_MAITRESSE et SAUVEGARDEZ-LA hors de CID : "
                          "sans elle, les fichiers chiffrés sont définitivement illisibles.")
