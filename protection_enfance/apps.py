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

# protection_enfance/apps.py
from django.apps import AppConfig

class ProtectionEnfanceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'protection_enfance'
    verbose_name = 'Protection de l\'Enfance'
    
    def ready(self):
        # Importer les signaux si nécessaire
        try:
            import protection_enfance.signals  # noqa
        except ImportError:
            pass
