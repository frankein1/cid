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

# AidFi/views/__init__.py - UNIFIE TOUTES LES VUES

from .v_afase import (
    afase_creer_ou_modifier,
    afase_detail,
    afase_evaluation,
    afase_decision,
    afase_previsualisation,
    ajouter_document_afase,
    afase_pdf,
)

# Alias pour compatibilité (si tu ne l'as pas mis dans v_afase.py)
# afase_creer = afase_creer_ou_modifier  # ← à décommenter si besoin

from .v_regie import (
    regie_urgence_create,
    regie_detail,
)

from .v_cap import (
    cap_creer,
    cap_detail,
)

from .v_cadre import (
    dashboard_cadre,
)
