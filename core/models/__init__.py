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

# core/models/__init__.py
"""
Modèles CORE - Point d'entrée centralisé
"""

# Modèles de base
from .user import User, CustomUserManager
from .profil import Profil
from .capacite import Capacite
from .organisation import Service
from .configuration import Configuration
from .audit import AuditLog
from .modele_courrier import ModeleCourrier
from .conservation import DureeConservation

# Export explicite pour star imports
__all__ = [
    # Users
    'User',
    'CustomUserManager',
    
    # Sécurité
    'Profil',
    'Capacite',
    
    # Structure
    'Service',
    
    # Configuration
    'Configuration',
    
    # Audit
    'AuditLog',
    'ModeleCourrier',
    'DureeConservation',
    'IdentiteProConnect',
]
from .proconnect import IdentiteProConnect  # noqa: E402,F401
