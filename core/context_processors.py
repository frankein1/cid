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

# core/context_processors.py
"""Identité et vocabulaire du Département (Administration) disponibles dans tous les gabarits."""

from django.conf import settings
from django.utils.functional import SimpleLazyObject

from core.identite import identite as lire_identite
from core.vocabulaire import vocab as lire_vocabulaire


def identite(request):
    # lue seulement si le gabarit s'en sert
    return {"identite": SimpleLazyObject(lire_identite)}


def vocabulaire(request):
    # {{ vocab.structure }}, {{ vocab.structure.le }}… (voir core/vocabulaire.py)
    return {"vocab": SimpleLazyObject(lire_vocabulaire)}


def demonstration(request):
    # bandeau « données fictives » (variable d'environnement CID_DEMO, voir templates/base.html)
    return {"instance_demo": settings.CID_DEMO}
