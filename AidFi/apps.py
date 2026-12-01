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

# AidFi/apps.py

from django.apps import AppConfig


class AidFiConfig(AppConfig):
    name = 'AidFi'
    verbose_name = "Aides financières"

    def ready(self):
        # Sans cette ligne, AidFi/signals.py n'est jamais chargé :
        # le suivi des statuts ne s'enregistrerait pas.
        from . import signals  # noqa: F401
