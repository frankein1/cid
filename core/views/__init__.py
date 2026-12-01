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

# core/views/__init__.py

"""
Exports des vues pour l'application core
Permet d'accéder aux vues via core.views.nom_vue
"""

from .main import dashboard, parametres, accueil
from .profile import mon_profil
from .gubed import trigger_test_user
from .demo import demo_reinitialiser, remise_a_zero_totale
from .aide import aide
from .mot_de_passe import mot_de_passe_oublie, reinitialiser_mot_de_passe, changer_mot_de_passe
# Ne pas exporter ajax_ville_par_cp ici pour éviter la confusion
# Il est importé directement depuis core.views.ajax dans urls.py
