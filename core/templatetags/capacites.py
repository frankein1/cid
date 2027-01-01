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
def acces_mesures(user):
    """Aide sociale à l'enfance : inspecteurs, cadres pilotes, référents, accueil familial et adoption."""
    from protection_enfance.models.m_mesure import CAPS_REFERENT
    if not user or not user.is_authenticated:
        return False
    return user.is_superuser or any(user.a_la_capacite(c) for c in ('ip_pief', 'ase_piloter', *CAPS_REFERENT, 'af_gerer',
                                                                    'adoption_gerer'))


@register.filter
def acces_insertion(user):
    """Module RSA – Insertion : agents des MDS, et agents des pôles insertion (qui n'ont accès qu'à ce module)."""
    if not getattr(user, 'is_authenticated', False):
        return False
    from insertion.acces import peut_voir_module
    return peut_voir_module(user)
