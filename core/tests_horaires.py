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

# core/tests_horaires.py
"""Saisie 24 h : lecture des heures et dates, pas de 10 minutes. Données fictives."""
from datetime import date, time

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from django.utils import timezone

from core.horaires import lire_date_heure, lire_heure, lire_jour, verifier_pas_de_dix


class LectureHorairesTests(SimpleTestCase):
    def test_heure_24h(self):
        self.assertEqual(lire_heure("09:30"), time(9, 30))
        self.assertEqual(lire_heure("23:50"), time(23, 50))

    def test_heure_invalide(self):
        self.assertIsNone(lire_heure("2h01"))
        self.assertIsNone(lire_heure("25:00"))
        self.assertIsNone(lire_heure("10:60"))
        self.assertIsNone(lire_heure(""))

    def test_date_heure_jj_mm_aaaa(self):
        moment = lire_date_heure("01/12/2026 14:10")
        self.assertEqual(timezone.localtime(moment).date(), date(2026, 12, 1))
        self.assertEqual(timezone.localtime(moment).time(), time(14, 10))

    def test_date_heure_iso_accepte(self):
        self.assertIsNotNone(lire_date_heure("2026-12-01T14:10"))

    def test_date_heure_invalide(self):
        self.assertIsNone(lire_date_heure("31/02/2026 10:00"))
        self.assertIsNone(lire_date_heure(""))

    def test_jour_iso(self):
        self.assertEqual(lire_jour("2026-12-01"), date(2026, 12, 1))
        self.assertIsNone(lire_jour(""))

    def test_pas_de_dix_minutes(self):
        self.assertEqual(verifier_pas_de_dix(time(10, 40)), time(10, 40))
        with self.assertRaises(ValidationError):
            verifier_pas_de_dix(time(10, 5))


class SaisieSansSeparateursTests(SimpleTestCase):
    def test_heure_sans_deux_points(self):
        self.assertEqual(lire_heure("1500"), time(15, 0))
        self.assertEqual(lire_heure("0930"), time(9, 30))

    def test_date_sans_barres(self):
        moment = lire_date_heure("17112000 1500")
        self.assertEqual(timezone.localtime(moment).date(), date(2000, 11, 17))
        self.assertEqual(timezone.localtime(moment).hour, 15)

    def test_date_sans_barres_ni_heure_refusee(self):
        self.assertIsNone(lire_date_heure("17112000"))
