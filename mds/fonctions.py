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
