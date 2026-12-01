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

# AidFi/tests_secours_adultes.py
"""Secours aux adultes (RDAS 6-5) : âge, enfant au foyer, plafond annuel, paramètres manquants. Données fictives."""
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase

from AidFi.services import secours_adultes as sa


def _personne(naissance):
    return SimpleNamespace(pk=id(naissance), date_naissance=naissance)


def _params(**kw):
    base = dict(secours_age_minimum=21, secours_montant_urgence=Decimal("46"),
                secours_plafond_annuel=Decimal("200"))
    base.update(kw)
    return SimpleNamespace(**base)


class AgeTests(SimpleTestCase):
    def test_age_le_jour_de_l_anniversaire(self):
        p = _personne(date(2005, 12, 1))
        self.assertEqual(sa.age_a(p, date(2026, 12, 1)), 21)
        self.assertEqual(sa.age_a(p, date(2026, 11, 30)), 20)


class EligibiliteTests(SimpleTestCase):
    def test_moins_de_21_ans_refuse(self):
        b = _personne(date(2006, 1, 1))
        with mock.patch.object(sa.ParametresAides, 'actuels', return_value=_params()), \
                mock.patch.object(sa, 'enfants_au_foyer', return_value=[]):
            ok, motif = sa.eligibilite(b, date(2026, 12, 1))
        self.assertFalse(ok)
        self.assertIn("moins de 21 ans", motif)

    def test_isole_de_21_ans_eligible(self):
        b = _personne(date(1990, 1, 1))
        with mock.patch.object(sa.ParametresAides, 'actuels', return_value=_params()), \
                mock.patch.object(sa, 'enfants_au_foyer', return_value=[]):
            self.assertEqual(sa.eligibilite(b, date(2026, 12, 1)), (True, ""))

    def test_enfant_de_moins_de_21_ans_au_foyer_refuse(self):
        b = _personne(date(1980, 1, 1))
        enfant = _personne(date(2012, 6, 1))
        with mock.patch.object(sa.ParametresAides, 'actuels', return_value=_params()), \
                mock.patch.object(sa, 'enfants_au_foyer', return_value=[enfant]):
            ok, motif = sa.eligibilite(b, date(2026, 12, 1))
        self.assertFalse(ok)
        self.assertIn("ménage", motif)


class ControleDemandeTests(SimpleTestCase):
    def _controle(self, montant, params, deja=Decimal("0")):
        b = _personne(date(1980, 1, 1))
        with mock.patch.object(sa.ParametresAides, 'actuels', return_value=params), \
                mock.patch.object(sa, 'enfants_au_foyer', return_value=[]), \
                mock.patch.object(sa, 'total_accorde_annee', return_value=deja):
            return sa.controle_demande(b, Decimal(montant), date(2026, 12, 1))

    def test_parametres_manquants_bloquent(self):
        erreurs = self._controle(46, _params(secours_montant_urgence=None))
        self.assertTrue(any("non paramétré" in e for e in erreurs))

    def test_plafond_annuel_depasse_avec_cumul(self):
        erreurs = self._controle(46, _params(), deja=Decimal("180"))
        self.assertTrue(any("Plafond annuel atteint" in e for e in erreurs))

    def test_demande_dans_le_plafond_sans_erreur(self):
        self.assertEqual(self._controle(46, _params(), deja=Decimal("100")), [])
