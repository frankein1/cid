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
