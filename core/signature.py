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
