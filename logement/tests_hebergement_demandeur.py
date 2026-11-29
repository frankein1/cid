# =============================================================================
# © AGPL3 - CID - Developpeur : Frederic COTTA
# Assistance technique: l'IA
# Interdiction de réutilisation commerciale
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
