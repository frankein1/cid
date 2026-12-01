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

# core/utilisateur_courant.py
"""
Mémorise l'utilisateur connecté pendant une requête, pour que les modèles
(AuditedMixin) puissent remplir 'cree_par' et 'modifie_par' sans que chaque
vue ait à le faire.

- CurrentUserMiddleware : à déclarer dans settings.MIDDLEWARE,
  APRÈS AuthenticationMiddleware.
- get_utilisateur_courant() : renvoie l'utilisateur connecté, ou None
  (scripts, commandes init2/install, tâches sans requête).

contextvars : chaque requête a sa propre valeur, même si le serveur
en traite plusieurs en parallèle.
"""

from contextvars import ContextVar

_utilisateur = ContextVar('cid_utilisateur_courant', default=None)


def get_utilisateur_courant():
    user = _utilisateur.get()
    if user is not None and getattr(user, 'is_authenticated', False):
        return user
    return None


class CurrentUserMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        jeton = _utilisateur.set(getattr(request, 'user', None))
        try:
            return self.get_response(request)
        finally:
            _utilisateur.reset(jeton)  # rien ne « fuit » vers la requête suivante
