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

# logement/tests_hebergement_demandeur.py
"""Hébergement d'urgence : le demandeur est toujours un adulte. Données fictives."""
from datetime import date, timedelta
from types import SimpleNamespace

from django.test import SimpleTestCase
from django.utils import timezone

from logement.services import hebergement as H


def _personne(annees):
    naissance = timezone.localdate() - timedelta(days=365 * annees + 2)
    return SimpleNamespace(date_naissance=naissance)


class OuvrirDemandeurTests(SimpleTestCase):
    def test_adulte_est_mineur_faux(self):
        self.assertFalse(H.est_mineur(_personne(40)))

    def test_enfant_est_mineur(self):
        self.assertTrue(H.est_mineur(_personne(12)))

    def test_sans_date_de_naissance_pas_mineur(self):
        self.assertFalse(H.est_mineur(SimpleNamespace(date_naissance=None)))

    def test_ouvrir_depuis_enfant_refuse(self):
        with self.assertRaises(ValueError) as contexte:
            H.ouvrir(_personne(8), user=None)
        self.assertIn("fiche du parent", str(contexte.exception))
