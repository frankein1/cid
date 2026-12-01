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

# core/templatetags/capacites.py
from django import template

register = template.Library()

@register.filter(name='peut')  # ✅ Nom plus court et clair
def peut(user, capacite):
    """
    Filtre de template pour vérifier les capacités utilisateur.
    Usage dans un template : {% if user|peut:"creer_dossier" %}
    
    Args:
        user: L'utilisateur à vérifier
        capacite: Le code de la capacité (ex: "peut_creer_dossier")
    
    Returns:
        bool: True si l'utilisateur a la capacité, False sinon
    """
    if not user or not user.is_authenticated:
        return False
    
    return user.a_la_capacite(capacite)

# ✅ Garder l'ancien nom pour compatibilité temporaire
@register.filter(name='a_la_capacite')
def a_la_capacite(user, capacite):
    """DEPRECATED: Utilisez 'peut' à la place"""
    return peut(user, capacite)


@register.simple_tag
def peut_agir(user, obj, action):
    """
    Capacité métier + barrière territoriale (MDS) sur un objet.
    Usage : {% peut_agir user objet 'peut_modifier' as ok %}
    """
    if not user or not user.is_authenticated:
        return False
    return user.peut_agir_sur_objet(obj, action)


@register.filter(name='acces_ip')
def acces_ip(user):
    """Module IP : CRIP, inspecteurs, cadres pilotes et professionnels évaluateurs."""
    if not user or not user.is_authenticated:
        return False
    return user.is_superuser or any(user.a_la_capacite(c) for c in ('ip_crip', 'ip_pief', 'ip_piloter', 'ip_evaluer'))


@register.filter
def acces_insertion(user):
    """Module RSA – Insertion : agents des MDS, et agents des pôles insertion (qui n'ont accès qu'à ce module)."""
    if not getattr(user, 'is_authenticated', False):
        return False
    from insertion.acces import peut_voir_module
    return peut_voir_module(user)
