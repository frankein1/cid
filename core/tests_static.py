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
# core/tests_static.py
"""Les fichiers statiques sont servis hors DEBUG (WhiteNoise)."""
from django.test import SimpleTestCase, override_settings


@override_settings(DEBUG=False)
class StaticHorsDebugTests(SimpleTestCase):
    def test_logo_profil_servi(self):
        reponse = self.client.get('/static/img/logo-profil.svg')
        self.assertEqual(reponse.status_code, 200)

    def test_script_menu_servi(self):
        reponse = self.client.get('/static/js/menu_profil.js')
        self.assertEqual(reponse.status_code, 200)
