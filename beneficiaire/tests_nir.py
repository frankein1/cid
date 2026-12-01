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
