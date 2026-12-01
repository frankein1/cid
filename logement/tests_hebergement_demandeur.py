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
