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
