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

# core/views/identite.py
"""Logo du Département déposé en administration : servi au site (pied de page, page de connexion)."""

from django.http import Http404, HttpResponse
from django.views.decorators.http import require_GET

from core.identite import identite


@require_GET
def logo_departement(request):
    # public : la page de connexion l'affiche avant toute identification
    fiche = identite()
    if not fiche.logo:
        raise Http404("Aucun logo déposé")
    reponse = HttpResponse(fiche.logo, content_type=fiche.type_logo or "image/png")
    reponse["Cache-Control"] = "public, max-age=300"
    reponse["X-Content-Type-Options"] = "nosniff"
    return reponse
