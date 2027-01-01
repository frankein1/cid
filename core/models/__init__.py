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
from .identite import ClasseurDepartement, IdentiteDepartement, ImportGeneralParametres
from .m_vocabulaire import VocabulaireTerritoire
from .m_service_local import ServiceLocal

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
    'IdentiteDepartement',
    'ImportGeneralParametres',
    'ClasseurDepartement',
    'VocabulaireTerritoire',
    'ServiceLocal',
    'IdentiteProConnect',
]
from .proconnect import IdentiteProConnect  # noqa: E402,F401
