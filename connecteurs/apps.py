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

# connecteurs/apps.py
from django.apps import AppConfig


class ConnecteursConfig(AppConfig):
    """Liens avec les services de l'État (API Particulier, plus tard ProConnect…)."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'connecteurs'
    verbose_name = "Connecteurs externes"

    def ready(self):
        from . import signaux_rdvsp
        signaux_rdvsp.brancher()
