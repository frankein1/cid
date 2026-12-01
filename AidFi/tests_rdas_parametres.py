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

# AidFi/tests_rdas_parametres.py
"""Règles RDAS 2025 en paramètres : coupures CAP, composition, import CSV, durée MASP. Données fictives."""
import os
import tempfile
from datetime import date
from io import StringIO
from types import SimpleNamespace
from unittest import mock

from django.core.management import call_command
from django.test import TestCase

from AidFi.models.m_referentiel import ParametresAides
from AidFi.services import cap as svc_cap


class CompositionCAPTests(TestCase):
    def _titres(self, stock):
        """stock : {valeur: nombre de titres disponibles}."""
        def disponibles(mds):
            class Filtre:
                def filter(self, valeur):
                    return [SimpleNamespace(valeur=valeur, numero=f"{valeur}-{i}")
                            for i in range(stock.get(valeur, 0))]
            return Filtre()
        return disponibles

    def test_composition_en_coupures_de_10(self):
        ParametresAides.objects.create(cap_coupures="10")
        with mock.patch.object(svc_cap, 'titres_disponibles', self._titres({10: 10})):
            titres = svc_cap.proposer_composition(None, 50)
        self.assertEqual(len(titres), 5)
        self.assertTrue(all(t.valeur == 10 for t in titres))

    def test_composition_impossible_si_stock_insuffisant(self):
        ParametresAides.objects.create(cap_coupures="10")
        with mock.patch.object(svc_cap, 'titres_disponibles', self._titres({10: 2})):
            self.assertIsNone(svc_cap.proposer_composition(None, 50))

    def test_montant_non_multiple_de_la_coupure_refuse(self):
        ParametresAides.objects.create(cap_coupures="10")
        with mock.patch.object(svc_cap, 'titres_disponibles', self._titres({10: 10})):
            self.assertIsNone(svc_cap.proposer_composition(None, 45))


class ImportParametresTests(TestCase):
    def test_import_csv_remplit_les_parametres(self):
        contenu = "modele;champ;valeur\nParametresAides;secours_montant_urgence;46\nParametresAides;cap_coupures;10\n"
        with tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(contenu)
            chemin = f.name
        try:
            out = StringIO()
            call_command('importer_parametres', chemin, stdout=out)
        finally:
            os.unlink(chemin)
        p = ParametresAides.actuels()
        self.assertEqual(str(p.secours_montant_urgence), "46.00")
        self.assertEqual(p.cap_coupures, "10")

    def test_champ_inconnu_refuse_sans_rien_ecrire(self):
        from django.core.management.base import CommandError
        with tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("modele;champ;valeur\nParametresAides;inexistant;3\n")
            chemin = f.name
        try:
            with self.assertRaises(CommandError):
                call_command('importer_parametres', chemin, stdout=StringIO())
        finally:
            os.unlink(chemin)


class MaspDureeEtAgeTests(TestCase):
    def _form(self, naissance, debut, echeance):
        from adultevul.forms import MaspForm
        return MaspForm(data={'niveau': 'I', 'date_naissance': naissance, 'date_debut': debut,
                              'date_echeance': echeance, 'referent_nom': "", 'referent_qualite': "", 'notes': ""})

    def test_moins_de_18_ans_refuse(self):
        f = self._form("2010-01-01", "2026-12-01", "2027-06-01")
        self.assertFalse(f.is_valid())
        self.assertIn('date_naissance', f.errors)

    def test_duree_sous_6_mois_refusee(self):
        f = self._form("1980-01-01", "2026-12-01", "2027-03-01")
        self.assertFalse(f.is_valid())
        self.assertIn('date_echeance', f.errors)

    def test_duree_valide(self):
        f = self._form("1980-01-01", "2026-12-01", "2027-12-01")
        self.assertTrue(f.is_valid(), f.errors)
