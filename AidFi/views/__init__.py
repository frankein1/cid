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
