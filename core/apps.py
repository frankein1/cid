# =============================================================================
# CID - Application web de gestion des dossiers sociaux numériques
# Copyright (c) 2026 Frederic Cotta & Eric Janoyer
# assistance technique : IA
# SPDX-License-identifier : AGPL-3.0-or-later
# ce programme est un logiciel libre tel que défini dans la licence AGPL et distribué dans l'espoir
# qu'il sera utile, mais sans aucune garantie. Il vous appartient donc de souscrire, si vous le souhaitez,
# un contrat de maintenance (auprès du prestataire de votre choix) afin d'en garantir l'installation
# et la disponibilité.
# =============================================================================

# /core/apps.py
from django.apps import AppConfig

class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'
    verbose_name = 'Core - Fondation du système'

    def ready(self):
        # On réactive l'importation des signaux
        import core.signals
        # Missions données d'office avec certains profils (cadres de MDS)
        from django.db.models.signals import m2m_changed
        from core.missions import donner_missions_par_defaut
        from core.models import User
        m2m_changed.connect(donner_missions_par_defaut, sender=User.profils.through, dispatch_uid="missions-par-defaut")
        # Journal d'activité : créations, modifications, suppressions, déconnexions
        from django.contrib.auth.signals import user_logged_in, user_logged_out
        from core import journal
        journal.brancher_signaux()
        user_logged_in.connect(journal.connexion, dispatch_uid="journal-connexion")
        user_logged_out.connect(journal.deconnexion, dispatch_uid="journal-deconnexion")
