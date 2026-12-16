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


# core/tests_plafonds.py
"""Moteur commun « plafonds et fréquence » (core/plafonds.py)."""

from datetime import date
from decimal import Decimal

from django.test import SimpleTestCase

from core.plafonds import Regle, controler, mois_avant, reste_disponible

JOUR = date(2026, 12, 16)


class PlafondsTests(SimpleTestCase):
    def test_mois_avant(self):
        self.assertEqual(mois_avant(date(2026, 3, 31), 1), date(2026, 2, 28))
        self.assertEqual(mois_avant(JOUR, 24), date(2024, 12, 16))

    def test_plafond_et_minimum(self):
        r = Regle("Vêture", plafond=Decimal(230), minimum=Decimal(50))
        self.assertEqual(controler(r, "200", aujourd_hui=JOUR), [])
        self.assertIn("maximum de 230 €", controler(r, "250", aujourd_hui=JOUR)[0])
        self.assertIn("sous 50 €", controler(r, "30", aujourd_hui=JOUR)[0])

    def test_delai_entre_deux_aides(self):
        r = Regle("Énergie", delai_entre_mois=12)
        self.assertTrue(controler(r, 100, [(date(2026, 3, 1), 200)], JOUR))
        self.assertEqual(controler(r, 100, [(date(2025, 11, 1), 200)], JOUR), [])

    def test_cumul_glissant(self):
        r = Regle("Maintien", cumul_max=Decimal(3000), cumul_periode_mois=24)
        historique = [(date(2025, 6, 1), 2500), (date(2023, 1, 1), 2000)]   # la seconde sort de la période
        self.assertIn("3 000 €", controler(r, 600, historique, JOUR)[0])
        self.assertEqual(controler(r, 500, historique, JOUR), [])
        self.assertEqual(reste_disponible(r, historique, JOUR), Decimal(500))
