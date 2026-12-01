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

import os
from django.core.management.base import BaseCommand
from django.core.management import call_command
from core.models import User


class Command(BaseCommand):
    help = "Installation complète SI-DITAS (migrations, profils, MDS, planning, documents)"

    def add_arguments(self, parser):
        parser.add_argument(
            '--no-input',
            action='store_true',
            help='Désactive les interactions utilisateur',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force la réinstallation même si un flag existe (non utilisé ici)',
        )

    def handle(self, *args, **options):
        no_input = options.get('no_input', False)

        self.stdout.write("\n🚀 INSTALLATION SI-DITAS")
        self.stdout.write("=" * 40)

        # 1. Migrations
        self.stdout.write("\n📦 Migrations...")
        call_command('migrate', interactive=False)

        # 1 bis. Référentiels remplis par les migrations (à compléter si la base a été vidée)
        self.stdout.write("\n🧾 Référentiels de base...")
        call_command('init_referentiels')

        # 2. Profils + capacités + AFASE
        self.stdout.write("\n🔐 Profils et capacités...")
        call_command('init_profils')

        # 3. MDS par défaut
        self.stdout.write("\n🏢 MDS par défaut...")
        call_command('init_mds')

        # 4. Configuration planning
        self.stdout.write("\n📅 Configuration planning...")
        call_command('init_planning_config')

        # 5. Types de documents GED
        self.stdout.write("\n📄 Types de documents...")
        call_command('seed_document_types')

        # 6 bis. Types d'actions d'insertion (module RSA)
        call_command('init_insertion')

        # 6. Superuser (si ADMIN_PASSWORD défini)
        admin_username = os.environ.get('ADMIN_USERNAME', 'admin')
        admin_password = os.environ.get('ADMIN_PASSWORD')
        admin_email = os.environ.get('ADMIN_EMAIL', 'admin@example.com')

        if admin_password:
            self.stdout.write("\n👤 Superuser...")
            if not User.objects.filter(username=admin_username).exists():
                User.objects.create_superuser(
                    username=admin_username,
                    password=admin_password,
                    email=admin_email,
                    matricule="ADMIN_RENDER"
                )
                self.stdout.write(self.style.SUCCESS(f"   ✅ Superuser '{admin_username}' créé"))
            else:
                self.stdout.write(f"   ℹ️ Superuser '{admin_username}' existe déjà")
        elif not no_input:
            self.stdout.write(self.style.WARNING(
                "\n⚠️  ADMIN_PASSWORD non défini, superuser non créé."
            ))

        self.stdout.write(self.style.SUCCESS("\n🎉 Installation terminée."))
