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

# core/management/commands/restore_user_profils.py
import json
from django.core.management.base import BaseCommand
from core.models import User, Profil

class Command(BaseCommand):
    help = "Restaure les associations User ↔ Profil après install"

    def handle(self, *args, **options):
        try:
            with open('user_profils_backup.json', 'r') as f:
                backup = json.load(f)
        except FileNotFoundError:
            self.stdout.write(self.style.ERROR("❌ Fichier user_profils_backup.json introuvable"))
            return
        
        restored = 0
        errors = []
        
        for username, profils_codes in backup.items():
            try:
                user = User.objects.get(username=username)
                user.profils.clear()
                
                for code in profils_codes:
                    try:
                        profil = Profil.objects.get(code=code)
                        user.profils.add(profil)
                    except Profil.DoesNotExist:
                        errors.append(f"Profil {code} introuvable pour {username}")
                
                restored += 1
                self.stdout.write(f"✓ {username}")
            
            except User.DoesNotExist:
                errors.append(f"Utilisateur {username} introuvable")
        
        self.stdout.write(self.style.SUCCESS(f"\n✅ {restored} utilisateurs restaurés"))
        
        if errors:
            self.stdout.write(self.style.WARNING(f"\n⚠️  {len(errors)} erreurs :"))
            for err in errors:
                self.stdout.write(f"  - {err}")
