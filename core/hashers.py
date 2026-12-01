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

# core/hashers.py
"""
Hachage des mots de passe : SEL + POIVRE.

- Le SEL (grain de sable) : Django en ajoute déjà un, aléatoire et différent
  pour chaque mot de passe, stocké avec le hachage. Rien à faire.
- Le POIVRE : un secret commun, stocké HORS de la base (variable
  d'environnement PASSWORD_PEPPER sur Render). Si la base alwaysdata fuitait
  seule, les hachages seraient inutilisables sans ce secret.

Activation : uniquement si PASSWORD_PEPPER est défini (voir settings.py).
Les anciens mots de passe restent valides : Django les re-hache avec le
poivre automatiquement à la prochaine connexion de chaque utilisateur.

⚠️ Ne JAMAIS perdre ni modifier PASSWORD_PEPPER une fois activé :
tous les mots de passe déjà poivrés deviendraient invalides.
"""

import hmac
import hashlib
import os

from django.contrib.auth.hashers import PBKDF2PasswordHasher


class PBKDF2PoivreHasher(PBKDF2PasswordHasher):
    algorithm = "pbkdf2_sha256_poivre"

    @staticmethod
    def _poivrer(password):
        poivre = os.environ.get("PASSWORD_PEPPER", "")
        if not poivre:
            raise RuntimeError("PASSWORD_PEPPER absent : impossible de vérifier un mot de passe poivré.")
        # HMAC : mélange le mot de passe et le poivre sans limite de longueur
        return hmac.new(poivre.encode(), password.encode(), hashlib.sha256).hexdigest()

    def encode(self, password, salt, iterations=None):
        return super().encode(self._poivrer(password), salt, iterations)

    def verify(self, password, encoded):
        algorithm, iterations, salt, _ = encoded.split("$", 3)
        attendu = self.encode(password, salt, int(iterations))
        return hmac.compare_digest(encoded.encode(), attendu.encode())
