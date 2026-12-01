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

# core/middleware_mot_de_passe.py
"""Après une réinitialisation, l'agent doit changer son mot de passe avant d'utiliser CID."""
from django.shortcuts import redirect
from django.urls import reverse

LIBRES = ("/logout/", "/static/", "/media/", "/aide/", "/identite/")


class ChangementMotDePasseObligatoire:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated and getattr(user, "force_change_password", False):
            page = reverse("core:changer_mot_de_passe")
            if request.path != page and not request.path.startswith(LIBRES):
                return redirect(page)
        return self.get_response(request)
