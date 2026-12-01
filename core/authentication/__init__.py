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
