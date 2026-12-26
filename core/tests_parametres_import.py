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


# core/tests_parametres_import.py
"""Import général des paramètres (CSV), arrondissements de Paris, Lyon et Marseille, et absence de données
propres à un Département dans le code."""

import subprocess
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase

from core import parametres_import as P
from core.identite import identite, oublier_identite
from core.models import IdentiteDepartement
from core.utils import arrondissements

RACINE = Path(__file__).resolve().parents[1]


class ImportGeneralTests(TestCase):
    def setUp(self):
        oublier_identite()

    def test_export_puis_import(self):
        texte = P.exporter()
        self.assertTrue(texte.startswith("﻿modele;champ;valeur;libelle"))
        self.assertIn("IdentiteDepartement;tribunaux;", texte)
        self.assertIn("ParametresAides;", texte)
        csv = ("modele;champ;valeur;libelle\n"
               "IdentiteDepartement;nom;Département de Test;\n"
               "IdentiteDepartement;code;04;\n"
               'IdentiteDepartement;tribunaux;"Tribunal judiciaire de Ville Centre\nTribunal judiciaire de Bourg-Littoral";\n'
               "IdentiteDepartement;adresse_ars;1 rue de l'Exemple 04000 Ville Centre;\n")
        self.assertEqual(P.importer(csv.encode("utf-8")), 4)
        oublier_identite()
        self.assertEqual(identite().code, "04")
        self.assertEqual(identite().tribunaux, ("Tribunal judiciaire de Ville Centre",
                                                 "Tribunal judiciaire de Bourg-Littoral"))
        self.assertEqual(identite().adresse_ars, "1 rue de l'Exemple 04000 Ville Centre")
        self.assertEqual(IdentiteDepartement.objects.count(), 1)

    def test_tout_ou_rien(self):
        csv = "modele;champ;valeur\nIdentiteDepartement;nom;Nouveau nom\nIdentiteDepartement;inconnu;1\n"
        with self.assertRaisesMessage(P.ErreurImport, "Ligne 3"):
            P.importer(csv)
        self.assertFalse(IdentiteDepartement.objects.exists())
        with self.assertRaisesMessage(P.ErreurImport, "modèle inconnu"):
            P.importer("modele;champ;valeur\nUser;password;x\n")
        with self.assertRaisesMessage(P.ErreurImport, "invalide"):
            P.importer("modele;champ;valeur\nIdentiteDepartement;courriel_support;pas-un-courriel\n")

    def test_page_d_administration(self):
        admin = get_user_model().objects.create_superuser(username="admin-test", password="x-Test-12345!",
                                                          email="admin@example.com")
        self.client.force_login(admin)
        self.assertEqual(self.client.get("/admin/core/importgeneralparametres/").status_code, 200)
        r = self.client.get("/admin/core/importgeneralparametres/parametres.csv")
        self.assertEqual(r.status_code, 200)
        fichier = SimpleUploadedFile("p.csv", "modele;champ;valeur\nIdentiteDepartement;code;2A\n".encode())
        r = self.client.post("/admin/core/importgeneralparametres/", {"fichier": fichier})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(identite().code, "2A")

    def test_page_refusee_sans_droit(self):
        agent = get_user_model().objects.create_user(username="agent-test", password="x-Test-12345!", is_staff=True)
        self.client.force_login(agent)
        self.assertEqual(self.client.get("/admin/core/importgeneralparametres/parametres.csv").status_code, 403)


class ArrondissementsTests(SimpleTestCase):
    def test_paris_lyon_marseille(self):
        self.assertEqual(arrondissements.arrondissement("75116"), ("PARIS", 16))
        self.assertEqual(arrondissements.arrondissement("69003"), ("LYON", 3))
        self.assertEqual(arrondissements.arrondissement("13001"), ("MARSEILLE", 1))
        self.assertIsNone(arrondissements.arrondissement("69100"))
        self.assertIn("69383", arrondissements.cles("69003"))
        self.assertIn("75116", arrondissements.cles("75116"))
        self.assertIn("13201", arrondissements.cles("13001"))


class AucuneDonneeLocaleTests(SimpleTestCase):
    """Garde-fou : le code ne doit plus citer le Département d'origine de CID."""
    MOTS = ["CD13", "Bouches-du-Rh", "DITAS", "M'Square", "Port-de-Bouc", "Martigues", "GENESIS", "logoCD13", "D13-",
            "Plateforme 13", "PLATEFORME_13", "Draille"]

    def test_aucune_mention(self):
        try:
            sortie = subprocess.run(
                ["git", "grep", "-n", "-i", "-I", *sum((["-e", m] for m in self.MOTS), []), "--",
                 "*.py", "*.html", "*.md", ":!*/migrations/*",
                 ":!core/tests_parametres_import.py"],
                cwd=RACINE, capture_output=True, text=True, timeout=30)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            self.skipTest("git indisponible")
        if sortie.returncode not in (0, 1):
            self.skipTest("pas de dépôt git")
        self.assertEqual(sortie.stdout, "")
