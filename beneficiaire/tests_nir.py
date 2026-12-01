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
# beneficiaire/tests_nir.py
"""Numéro de sécurité sociale : 15 caractères, 2A/2B pour la Corse. Données fictives."""
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from beneficiaire.forms import valider_nir


class ValiderNirTests(SimpleTestCase):
    def test_nir_metropole_accepte(self):
        self.assertEqual(valider_nir("185057800412345"), "185057800412345")

    def test_nir_corse_2a_et_2b_acceptes(self):
        self.assertEqual(valider_nir("185052A00412345"), "185052A00412345")
        self.assertEqual(valider_nir("185052b00412345"), "185052B00412345")

    def test_espaces_retires(self):
        self.assertEqual(valider_nir("1 85 05 78 004 123 45"), "185057800412345")

    def test_vide_accepte(self):
        self.assertEqual(valider_nir(""), "")

    def test_trop_long_ou_trop_court_refuse(self):
        for valeur in ("18505780041234567", "1850578004123", "185057800412345A"):
            with self.assertRaises(ValidationError):
                valider_nir(valeur)

    def test_lettres_hors_corse_refusees(self):
        with self.assertRaises(ValidationError):
            valider_nir("185053A00412345")
        with self.assertRaises(ValidationError):
            valider_nir("18505XX00412345")
