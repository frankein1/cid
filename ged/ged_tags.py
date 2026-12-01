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

# ged/ged_tags.py

from django import template
from django.contrib.contenttypes.models import ContentType

register = template.Library()

# =========================
# GED
# =========================

@register.inclusion_tag('ged/alerte_badge.html', name='alerte_documents')
def check_ged_alerts(beneficiaire):
    """
    Badge d’alerte GED pour un bénéficiaire.
    """
    from ged.models import DocumentGED

    if not beneficiaire:
        return {'count': 0}

    obj_type = ContentType.objects.get_for_model(beneficiaire)

    count = DocumentGED.objects.filter(
        content_type=obj_type,
        object_id=beneficiaire.id,
        statut='VALIDE',
        notification_envoyee=True,
        alerte_active=True,
    ).count()

    return {'count': count}


@register.filter
def peut_modifier_ged(document, user):
    """
    Règle GED UNIQUE :
    délègue au modèle DocumentGED.
    """
    if not user or not user.is_authenticated:
        return False

    return document.peut_etre_modifie_par(user)


# Les filtres de capacités (a_la_capacite, peut, peut_agir) sont centralisés
# dans core/templatetags/capacites.py : {% load capacites ged_tags %}
