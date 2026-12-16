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


# core/templatetags/vocabulaire.py
"""Accord en genre avec le vocabulaire du Département.

{{ vocab.structure|genre:"compétente,compétent" }} → « compétente » si le mot est féminin (MDS), « compétent » sinon (CMS).
Chargé partout (réglage « builtins » de cid/settings.py) : pas besoin de {% load %}.
"""

from django import template

register = template.Library()


@register.filter
def genre(terme, formes):
    feminin, _, masculin = str(formes).partition(",")
    return feminin if getattr(terme, "feminin", True) else masculin
