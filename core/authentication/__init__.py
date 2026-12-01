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

# core/authentication/__init__.py
# Centralisation des exports pour le module authentication

from .middleware import AuditMiddleware, ServiceSelectorMiddleware
from .backends import CD13LocalBackend
from .decorators import (
    # Décorateurs de base
    capacite_requise,
    superuser_required,
    
    # Raccourcis explicites définis dans decorators.py
    peut_creer,
    peut_valider,
    peut_decider,
    peut_gerer_finance,
)

__all__ = [
    # Middleware
    'AuditMiddleware',
    'ServiceSelectorMiddleware',
    
    # Backends
    'CD13LocalBackend',
    
    # Décorateurs (Intelligence Métier CID basés sur les capacités)
    'capacite_requise',
    'superuser_required',
    'peut_creer',
    'peut_valider',
    'peut_decider',
    'peut_gerer_finance',
]
