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

# core/context_processors.py
"""Identité du Département (nom, direction, support) disponible dans tous les gabarits."""

from django.conf import settings


def identite(request):
    return {
        "CID_DEPARTEMENT_NOM": settings.CID_DEPARTEMENT_NOM,
        "CID_DEPARTEMENT_DIRECTION": settings.CID_DEPARTEMENT_DIRECTION,
        "CID_SUPPORT_EMAIL": settings.CID_SUPPORT_EMAIL,
    }
