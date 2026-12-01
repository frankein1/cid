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
