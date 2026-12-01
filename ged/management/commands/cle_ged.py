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
