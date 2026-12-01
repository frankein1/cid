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
