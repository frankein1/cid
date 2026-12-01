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

# mds/fonctions.py

"""Fonction d'un agent telle qu'elle s'écrit sous sa signature (« Directrice de la MDS de territoire … »).

Elle est saisie une fois, sur le rattachement de l'agent à sa MDS (gestion des agents de la MDS), et reprise dans
les courriers et PDF. Rien n'est affiché quand elle n'est pas renseignée."""

from .models import UserMDSProfile


def fonction_de(user, mds=None):
    if not user:
        return ""
    profils = UserMDSProfile.objects.filter(user=user, actif=True).select_related('mds', 'herite_de__mds')
    p = None
    if mds is not None:
        p = profils.filter(mds=mds).first()
    if p is None or not p.intitule:
        p = profils.filter(principale=True).first() or p
    return p.intitule if p else ""


def nom_et_fonction(user, mds=None, separateur=" – "):
    if not user:
        return "-"
    nom = user.get_full_name() or user.username
    f = fonction_de(user, mds)
    return f"{nom}{separateur}{f}" if f else nom
