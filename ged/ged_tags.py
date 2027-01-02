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
    Modifier / supprimer un document déjà affiché à l'agent (règles : ged/droits.py).
    """
    if not user or not user.is_authenticated:
        return False

    from ged.droits import peut_gerer
    return peut_gerer(user, document, deja_lu=True)


# Les filtres de capacités (a_la_capacite, peut, peut_agir) sont centralisés
# dans core/templatetags/capacites.py : {% load capacites ged_tags %}
