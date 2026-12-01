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
