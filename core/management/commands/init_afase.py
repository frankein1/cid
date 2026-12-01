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

# core/management/commands/init_afase.py
from django.core.management.base import BaseCommand
from django.contrib.contenttypes.models import ContentType
from AidFi.models.m_afase import DemandeAFASE

class Command(BaseCommand):
    help = "Initialise AFASE : ContentTypes + permissions spécifiques"

    def handle(self, *args, **options):
        self.stdout.write("🚀 Initialisation AFASE...")

        # 1. Créer ContentTypes pour AFASE
        ct_demande = ContentType.objects.get_for_model(DemandeAFASE)
        self.stdout.write(self.style.SUCCESS(f"  ✓ ContentType DemandeAFASE: {ct_demande}"))

        # 2. Permissions par défaut déjà créées par Django
        perms = ContentType.objects.get_for_model(DemandeAFASE).permission_set.all()
        self.stdout.write(self.style.SUCCESS(f"  ✓ {perms.count()} permissions AFASE prêtes"))

        self.stdout.write(self.style.SUCCESS("✅ AFASE prête pour les profils !"))
