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

# core/management/commands/init_referentiels.py
"""
Référentiels de base remplis par des migrations : types de danger des IP, motifs d'accord et de refus des AFASE.
Une migration ne repasse jamais : si la base a été vidée (flush, remise à zéro, nouvelle base avec les tables déjà
créées), ces listes restaient vides, et le jeu de démonstration échouait (« Précisez le ou les types de danger »).
Lancée par « install » à chaque démarrage : ne crée que les lignes manquantes, ne modifie jamais l'existant.
"""
import importlib

from django.apps import apps
from django.core.management.base import BaseCommand

REMPLISSAGES = [
    ("protection_enfance.migrations.0003_dangers_et_adultes_existants", "types_danger", "protection_enfance.TypeDanger"),
    ("AidFi.migrations.0014_referentiel_aide_decision", "motifs", "AidFi.ReferentielMotifAFASE"),
    ("AidFi.migrations.0015_delais_notifications", "motifs_refus", "AidFi.MotifRefusAFASE"),
]


class Command(BaseCommand):
    help = "Complète les référentiels de base (types de danger, motifs AFASE) s'ils ont été vidés"

    def handle(self, *args, **options):
        for module, fonction, modele in REMPLISSAGES:
            m = apps.get_model(modele)
            avant = m.objects.count()
            getattr(importlib.import_module(module), fonction)(apps, None)
            self.stdout.write(f"✅ {m._meta.verbose_name_plural} : {m.objects.count() - avant} ajouté(s), "
                              f"{m.objects.count()} au total")
