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
