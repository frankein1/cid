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
