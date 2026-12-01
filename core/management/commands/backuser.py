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

# core/management/commands/backup_user_profils.py
import json
from django.core.management.base import BaseCommand
from core.models import User

class Command(BaseCommand):
    help = "Sauvegarde les associations User ↔ Profil avant clean"

    def handle(self, *args, **options):
        backup = {}
        
        for user in User.objects.all():
            profils = list(user.profils.values_list('code', flat=True))
            if profils:
                backup[user.username] = profils
        
        with open('user_profils_backup.json', 'w') as f:
            json.dump(backup, f, indent=2)
        
        self.stdout.write(self.style.SUCCESS(
            f"✅ {len(backup)} utilisateurs sauvegardés dans user_profils_backup.json"
        ))
