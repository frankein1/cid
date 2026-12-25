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

# AidFi/tests_decision_afase.py
"""Motif d'une décision AFASE : obligatoire pour un refus ou un ajournement, commentaire facultatif pour un accord."""
from django.test import TestCase

from AidFi.forms.f_afase import DecisionAFASEForm


class MotifDecisionTests(TestCase):
    def form(self, type_decision, **donnees):
        return DecisionAFASEForm({"type_decision": type_decision, "code_decision": "1", "montant_accorde": "100",
                                  "duree_accordee": "1", **donnees})

    def test_accord_sans_motif(self):
        self.assertTrue(self.form("ACCORD").is_valid())

    def test_accord_avec_commentaire_coche(self):
        f = self.form("ACCORD", ajouter_commentaire="on", motivation="Cantine du trimestre")
        self.assertTrue(f.is_valid(), f.errors)
        self.assertEqual(f.save(commit=False).motivation, "Cantine du trimestre")

    def test_accord_case_cochee_mais_vide(self):
        self.assertTrue(self.form("ACCORD", ajouter_commentaire="on").is_valid())

    def test_accord_case_non_cochee_texte_masque_ignore(self):
        f = self.form("ACCORD", motivation="Ancien ajournement")
        self.assertTrue(f.is_valid(), f.errors)
        self.assertEqual(f.save(commit=False).motivation, "")

    def test_refus_et_ajournement_exigent_un_motif(self):
        for type_decision in ("REFUS", "AJO"):
            with self.subTest(type_decision):
                self.assertIn("motivation", self.form(type_decision, motivation="  ").errors)
                self.assertTrue(self.form(type_decision, motivation="Pièce manquante").is_valid())
