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

# core/tests_agents_import.py
"""Import des agents par CSV (Administration → Utilisateurs → Importer des agents)."""

from datetime import timedelta
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from core import agents_import as A
from core.models import Profil
from mds.models import MDS, UserMDSProfile

User = get_user_model()
URL = "/admin/core/user/importer/"
TITRES = "matricule;nom;prenom;courriel;mds;profils\n"


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("init_profils", verbosity=0, stdout=open("/dev/null", "w"))
        cls.admin = User.objects.create_superuser(username="admin-test", password="x-Test-12345!", matricule="ADM")
        cls.mds1, cls.mds2 = [MDS.objects.create(code_mds=c, nom=c, adresse="1 rue A", code_postal="13813",
                                                 ville="Adminville") for c in ("MDSTEST1", "MDSTEST2")]

    def importer(self, lignes, auteur=None):
        return A.importer((TITRES + lignes).encode("utf-8"), auteur or self.admin)

    def erreurs(self, lignes, auteur=None):
        return " / ".join(e for ligne in A.analyser(TITRES + lignes, auteur or self.admin) for e in ligne["erreurs"])

    def agent(self, matricule, *profils, **champs):
        u = User.objects.create_user(username=matricule.lower(), matricule=matricule, **champs)
        u.profils.set(Profil.objects.filter(code__in=profils))
        return u


class CreationTests(Base):
    def test_compte_complet(self):
        bilan = self.importer("0123;EXEMPLE;Agathe;Agathe@example.com;mdstest2|MDSTEST1;MDS_RESPONSABLE|service adoption\n")
        self.assertEqual(bilan["creation"], 1)
        u = User.objects.get(matricule="0123")
        self.assertEqual((u.username, u.last_name, u.first_name, u.email), ("0123", "EXEMPLE", "Agathe", "agathe@example.com"))
        self.assertEqual(u.email_professionnel, "agathe@example.com")
        self.assertEqual(set(u.profils.values_list("code", flat=True)), {"MDS_RESPONSABLE", "ADOPTION"})
        self.assertEqual(u.mds_principale, self.mds2)
        self.assertEqual(u.profils_mds.filter(principale=True).count(), 1)
        self.assertTrue(u.profils_mds.get(mds=self.mds1).peut_gerer_utilisateurs)      # cadre : gestionnaire local
        self.assertFalse(u.has_usable_password())
        self.assertTrue(u.force_change_password)
        self.assertFalse(u.is_staff or u.is_superuser)
        self.assertEqual(u.cree_par, self.admin)

    def test_fichier_excel_windows(self):
        A.importer((TITRES + "1;FICTIF;Gisèle;;;\n").encode("cp1252"), self.admin)
        self.assertEqual(User.objects.get(matricule="1").first_name, "Gisèle")

    def test_jeu_de_demonstration(self):
        self.agent("AS3_MDS1", "MDS_AGENTS_SOCIAUX")
        fichier = Path(A.__file__).parent / "parametres" / "demo_agents_fictifs.csv"
        bilan = A.importer(fichier.read_bytes(), self.admin)
        self.assertEqual((bilan["creation"], bilan["modification"]), (7, 1))
        self.assertTrue(User.objects.get(matricule="DEMO-1005").a_la_capacite("af_gerer"))
        self.assertTrue(User.objects.get(matricule="DEMO-1006").a_la_capacite("adoption_gerer"))
        self.assertEqual(A.importer(fichier.read_bytes(), self.admin)["inchange"], 8)       # rejouable


class ComplementTests(Base):
    def test_ajoute_sans_rien_retirer(self):
        u = self.agent("A1", "MDS_AGENTS_SOCIAUX", first_name="Agathe", last_name="EXEMPLE", email="a1@example.com")
        UserMDSProfile.objects.create(user=u, mds=self.mds1, principale=True)
        self.assertEqual(self.importer("a1;;;;MDSTEST2;ADOPTION\n")["modification"], 1)
        u = User.objects.get(pk=u.pk)
        self.assertEqual((u.first_name, u.email), ("Agathe", "a1@example.com"))
        self.assertEqual(set(u.profils.values_list("code", flat=True)), {"MDS_AGENTS_SOCIAUX", "ADOPTION"})
        self.assertEqual(u.mds_principale, self.mds1)
        self.assertEqual(u.profils_mds.filter(actif=True).count(), 2)

    def test_agent_de_retour_repart_sans_ses_anciens_droits(self):
        u = self.agent("A1", "MDS_AGENTS_SOCIAUX")
        UserMDSProfile.objects.create(user=u, mds=self.mds1, actif=False, peut_gerer_utilisateurs=True,
                                      date_fin=timezone.localdate() - timedelta(days=30), fonction="DIRECTEUR")
        self.importer("A1;;;;MDSTEST1;\n")
        p = u.profils_mds.get(mds=self.mds1)
        self.assertTrue(p.est_actif and p.principale)
        self.assertFalse(p.peut_gerer_utilisateurs or p.fonction)

    def test_export_reimporte_ne_change_rien(self):
        u = self.agent("A1", "ADOPTION", first_name="Agathe", last_name="=1+1", email="a1@example.com")
        UserMDSProfile.objects.create(user=u, mds=self.mds1, principale=True)
        texte = A.exporter()
        self.assertIn("A1;'=1+1;Agathe;a1@example.com;MDSTEST1;ADOPTION", texte)
        self.assertNotIn("ADM;", texte)
        self.assertEqual(A.importer(texte.encode("utf-8"), self.admin), {"creation": 0, "modification": 0, "inchange": 1, "erreur": 0})


class RefusTests(Base):
    def test_tout_ou_rien(self):
        with self.assertRaisesMessage(A.ErreurImport, "1 ligne(s) en erreur"):
            self.importer("1;EXEMPLE;Agathe;;;\n2;MODELE;Bruno;;INCONNUE;\n")
        self.assertFalse(User.objects.filter(matricule="1").exists())

    def test_messages(self):
        self.agent("00042", email="pris@example.com")
        for lignes, attendu in [
            (";EXEMPLE;Agathe;;;\n", "matricule manquant"),
            ("1;;Agathe;;;\n", "nom manquant"),
            ("1;A;B;;;\n1;C;D;;;\n", "déjà présent à la ligne 2"),
            ("42;A;B;;;\n", "zéros du début"),
            ("1;A;B;pris@example.com;;\n", "déjà celui d'un autre compte"),
            ("1;A;B;x@example.com;;\n2;C;D;X@example.com;;\n", "courriel déjà présent à la ligne 2"),
            ("1;A;B;pas-un-courriel;;\n", "valide"),
            ("1;A;B;;;Magicien\n", "profil inconnu"),
            ("1234567890123456;A;B;;;\n", "15"),
            ("ADM;A;B;;;\n", "vous ne pouvez pas modifier ce compte"),
        ]:
            with self.subTest(attendu):
                self.assertIn(attendu, self.erreurs(lignes))

    def test_fichier_mal_forme(self):
        for contenu in ("matricule,nom,prenom\n1,A,B\n", "matricule;nom;prenom;is_superuser\n1;A;B;1\n", TITRES,
                        TITRES + "1;A;B;;;;ADOPTION\n", "", TITRES + "1;A;B;;;\n" * (A.MAX_LIGNES + 1)):
            with self.subTest(contenu[:40]), self.assertRaises(A.ErreurImport):
                A.analyser(contenu, self.admin)

    def test_pas_d_elevation_de_droits(self):
        gestionnaire = self.agent("G1", "GESTIONNAIRE_ACCES")
        self.agent("S1", "SUPER_ADMIN")
        self.assertIn("ne pouvez pas attribuer", self.erreurs("1;A;B;;;SUPER_ADMIN\n", gestionnaire))
        self.assertIn("ne pouvez pas modifier", self.erreurs("G1;;;;;ADOPTION\n", gestionnaire))
        self.assertIn("ne pouvez pas modifier", self.erreurs("S1;;;s1@example.com;;\n", gestionnaire))
        self.assertEqual(self.erreurs("1;A;B;;;ADOPTION\n", gestionnaire), "")


class PageTests(Base):
    def deposer(self, lignes):
        return self.client.post(URL, {"fichier": SimpleUploadedFile("a.csv", (TITRES + lignes).encode())})

    def test_apercu_puis_enregistrement(self):
        self.client.force_login(self.admin)
        self.assertContains(self.client.get("/admin/core/user/"), "Importer des agents (CSV)")
        self.assertContains(self.client.get(URL), "MDSTEST1")
        r = self.deposer("1;EXEMPLE;Agathe;;MDSTEST1;ADOPTION\n")
        self.assertContains(r, "Enregistrer ces agents")
        self.assertFalse(User.objects.filter(matricule="1").exists())
        r = self.client.post(URL, {"etape": "enregistrer"}, follow=True)
        self.assertContains(r, "1 compte(s) créé(s)")
        self.assertTrue(User.objects.filter(matricule="1").exists())
        self.assertContains(self.client.post(URL, {"etape": "enregistrer"}), "Analyse expirée")

    def test_erreur_bloque_l_enregistrement(self):
        self.client.force_login(self.admin)
        self.deposer("1;EXEMPLE;Agathe;;;\n")                    # un premier fichier correct, puis un fautif
        r = self.deposer("2;EXEMPLE;Agathe;;INCONNUE;\n")
        self.assertContains(r, "MDS inconnue")
        self.assertNotContains(r, "Enregistrer ces agents")
        self.client.post(URL, {"etape": "enregistrer"})
        self.assertFalse(User.objects.filter(matricule__in=["1", "2"]).exists())

    def test_reservee_a_qui_gere_les_utilisateurs(self):
        agent = self.agent("A1", is_staff=True)
        agent.user_permissions.add(Permission.objects.get(codename="view_user"))
        self.client.force_login(agent)
        for url in (URL, URL + "modele.csv", URL + "agents.csv"):
            self.assertEqual(self.client.get(url).status_code, 403)
        self.assertNotContains(self.client.get("/admin/core/user/"), "Importer des agents")
