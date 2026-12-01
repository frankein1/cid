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
# AidFi/templatetags/budget_afase.py
from django import template

register = template.Library()


@register.simple_tag
def valeur_budget(grille, prefixe, code, colonne):
    """Valeur d'une case du budget : grille[f"{prefixe}__{code}__{colonne}"] (vide si 0)."""
    v = (grille or {}).get(f"{prefixe}__{code}__{colonne}", "")
    try:
        return "" if colonne != 'precision' and float(v or 0) == 0 else v
    except (TypeError, ValueError):
        return v
