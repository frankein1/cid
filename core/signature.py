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
# core/signature.py
"""Utilitaires communs pour afficher une validation nominative dans CID."""


def initiales_utilisateur(user):
    """Retourne jusqu'à deux initiales stables à partir du prénom et du nom."""
    if not user:
        return ""
    prenom = (getattr(user, "first_name", "") or "").strip()
    nom = (getattr(user, "last_name", "") or "").strip()
    initiales = "".join(part[0] for part in (prenom, nom) if part)
    if not initiales:
        identifiant = (getattr(user, "username", "") or "").strip()
        initiales = identifiant[:2]
    return initiales.upper()[:8]


def libelle_signature(user):
    """Affiche une signature d'agent lisible, selon le modèle AFASE : initiale + nom."""
    if not user:
        return "Non renseigné"
    prenom = (getattr(user, "first_name", "") or "").strip()
    nom = (getattr(user, "last_name", "") or "").strip()
    if not nom:
        return (getattr(user, "username", "") or "").strip() or "Non renseigné"
    initiale = f"{prenom[0].upper()}." if prenom else ""
    return " ".join(part for part in (initiale, nom) if part)
