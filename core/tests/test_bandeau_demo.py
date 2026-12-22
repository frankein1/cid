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

# core/tests/test_bandeau_demo.py
"""Bandeau « données fictives » : seulement sur une instance de démonstration (CID_DEMO)."""
from django.test import TestCase, override_settings

from core.models import User


class BandeauDemoTests(TestCase):
    @override_settings(CID_DEMO=True)
    def test_affiche_sur_la_connexion_et_l_accueil(self):
        self.assertContains(self.client.get("/login/"), 'id="bandeau-demo"')
        self.client.force_login(User.objects.create_superuser(
            username="admin_essai", password="essai-Local-2026", email="essai@example.com", matricule="ESSAI"))
        self.assertContains(self.client.get("/"), "Ne saisissez aucune donnée réelle")

    @override_settings(CID_DEMO=False)
    def test_absent_ailleurs(self):
        self.assertNotContains(self.client.get("/login/"), 'id="bandeau-demo"')
