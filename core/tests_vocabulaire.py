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


# core/tests_vocabulaire.py
"""Vocabulaire du Département (MDS ou CMS, UAGAF ou service de contrôle…) et arrondissements de Paris, Lyon, Marseille."""

from django.contrib.auth import get_user_model
from django.template import Context, Template
from django.test import SimpleTestCase, TestCase

from core.context_processors import vocabulaire
from core.models import VocabulaireTerritoire
from core.utils.arrondissements import arrondissement
from core.vocabulaire import DEFAUT, Terme, oublier_vocabulaire, vocab


class TermeTests(SimpleTestCase):
    def test_feminin(self):
        t = Terme("MDS", True)
        self.assertEqual((t.le, t.du, t.au, t.un, t.ce, t.aucun), (
            "la MDS", "de la MDS", "à la MDS", "une MDS", "cette MDS", "aucune MDS"))
        self.assertEqual((t.Le, t.Tout_le), ("La MDS", "Toute la MDS"))

    def test_masculin(self):
        t = Terme("CMS", False)
        self.assertEqual((t.le, t.du, t.au, t.un, t.ce, t.aucun), (
            "le CMS", "du CMS", "au CMS", "un CMS", "ce CMS", "aucun CMS"))
        self.assertEqual(t.e, "")

    def test_elision(self):
        t = Terme("EDS", False)
        self.assertEqual((t.le, t.du, t.au, t.ce), ("l'EDS", "de l'EDS", "à l'EDS", "cet EDS"))
        self.assertEqual(Terme("UAGAF", True).au, "à l'UAGAF")

    def test_gabarit(self):
        gabarit = Template('{{ vocab.structure }}|{{ vocab.structure.du }}|{{ vocab.structure|genre:"choisie,choisi" }}')
        rendu = lambda v: gabarit.render(Context({"vocab": v}))  # noqa: E731
        self.assertEqual(rendu(DEFAUT), "MDS|de la MDS|choisie")
        cms = DEFAUT.__class__(**{**DEFAUT.__dict__, "structure": Terme("CMS", False)})
        self.assertEqual(rendu(cms), "CMS|du CMS|choisi")


class VocabulaireFicheTests(TestCase):
    def setUp(self):
        oublier_vocabulaire()

    def test_sans_fiche_valeurs_neutres(self):
        v = vocab()
        self.assertEqual(str(v.structure), "MDS")
        self.assertEqual(v.controle.le, "le service de contrôle des aides")

    def test_fiche_enregistree(self):
        VocabulaireTerritoire.objects.create(structure="CDAS", structure_feminin=False, controle="UAGAF",
                                             controle_feminin=True)
        v = vocab()   # l'enregistrement a vidé le cache
        self.assertEqual(v.structure.du, "du CDAS")
        self.assertEqual(v.controle.au, "à l'UAGAF")
        self.assertEqual(VocabulaireTerritoire.objects.get().pk, 1)

    def test_processeur_de_contexte(self):
        VocabulaireTerritoire.objects.create(structure="CMS", structure_feminin=False)
        self.assertEqual(vocabulaire(None)["vocab"].structure.le, "le CMS")

    def test_ecran_admin(self):
        admin = get_user_model().objects.create_superuser("admin_vocab", password="Mot-de-passe-1")
        self.client.force_login(admin)
        r = self.client.get("/admin/core/vocabulaireterritoire/", follow=True)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Nom court des structures de proximité")


class ArrondissementsTests(SimpleTestCase):
    def test_trois_villes(self):
        self.assertEqual(arrondissement("13001").insee, "13201")
        self.assertEqual(arrondissement("75116").numero, 16)
        self.assertEqual(arrondissement("75020").insee, "75120")
        self.assertEqual(arrondissement("69003").insee, "69383")
        self.assertIsNone(arrondissement("69100"))   # Villeurbanne
        self.assertIsNone(arrondissement("13100"))   # Aix-en-Provence

    def test_libelles(self):
        self.assertIn("LYON 3E", arrondissement("69003").libelles())

    def test_secteur_mds_par_arrondissement(self):
        from mds.models import MDS
        self.assertTrue(MDS(communes=["Paris 16e"]).couvre("75116", "Paris"))
        self.assertFalse(MDS(communes=["Paris 16e"]).couvre("75015", "Paris"))
        self.assertTrue(MDS(communes=["Lyon 3e"]).couvre("69003", "Lyon"))
        self.assertTrue(MDS(communes=["Marseille 1er"]).couvre("13001", "Marseille"))
        self.assertFalse(MDS(communes=["Lyon"]).couvre("69003", "Lyon"))   # ville entière : arrondissement attendu

    def test_operateur_asell_par_arrondissement(self):
        from types import SimpleNamespace
        from logement.services.asell_operateurs import couvre
        op = SimpleNamespace(territoire="3ème et 7ème arrondissements de Lyon")
        self.assertTrue(couvre(op, "69007", "Lyon"))
        self.assertFalse(couvre(op, "69001", "Lyon"))
        self.assertFalse(couvre(op, "13003", "Marseille"))
        self.assertTrue(couvre(SimpleNamespace(territoire="Paris"), "75011", "Paris"))
