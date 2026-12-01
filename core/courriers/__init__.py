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

# core/courriers/__init__.py
"""
Modèles de courriers : textes modifiables en administration (registre.py), rendus en paragraphes (rendu.py).

Usage dans un service PDF :
    from core.courriers import modele_texte, rendu
    m = modele_texte("AFASE_ACCORD")
    objet = rendu.ligne(m["objet"], valeurs, conditions)
    paragraphes = rendu.paragraphes(m["corps"], valeurs, conditions)
"""
from core.courriers import rendu  # noqa: F401


def modele_texte(code):
    """Textes en vigueur d'un courrier : ceux de l'administration s'ils existent, sinon ceux du registre."""
    from core.courriers.registre import COURRIERS, CHAMPS
    from core.models import ModeleCourrier
    d = COURRIERS[code]
    m = ModeleCourrier.objects.filter(code=code).first()
    if m:
        return {c: getattr(m, c) for c in CHAMPS}
    return {c: d.get(c, "") for c in CHAMPS}
