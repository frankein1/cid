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
