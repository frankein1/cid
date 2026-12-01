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

# planning/apps.py - VERSION CORRIGÉE SANS RUNTIMEWARNING

from django.apps import AppConfig

class PlanningConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'planning'
    verbose_name = 'Planning et rendez-vous'
    
    def ready(self):
        """
        Initialisation de l'application.
        ✅ CORRIGÉ : Pas de requête SQL ici, uniquement l'import des signaux
        """
        # Import des signaux (sans requête SQL)
        try:
            import planning.signals
        except ImportError:
            pass
        
        # ✅ NOTE : L'initialisation de la configuration se fait maintenant via :
        # python manage.py shell
        # >>> from planning.init_planning_config import init_planning_config
        # >>> init_planning_config()
        #
        # Ou directement depuis une vue/admin après les migrations
