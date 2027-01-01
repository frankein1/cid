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
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db.models.signals import m2m_changed
from django.test import TestCase
from django.utils import timezone

from core import agents_import as A
from core.missions import MISSIONS
from core.models import Profil, Service, VocabulaireTerritoire
from core.vocabulaire import oublier_vocabulaire
from mds.models import MDS, UserMDSProfile

User = get_user_model()
URL = "/admin/core/user/importer/"
TITRES = "matricule;nom;prenom;courriel;mds;profils\n"


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("init_profils", verbosity=0, stdout=open("/dev/null", "w"))
        for _, code, libelle in MISSIONS:
            Profil.objects.get_or_create(code=code, defaults={"nom": libelle})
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
    def test_la_limite_ne_compte_que_les_agents_a_ecrire(self):
        self.importer("1;A;B;;;\n2;C;D;;;\n")
        bilan = A.importer(TITRES + "1;A;B;;;\n2;C;D;;;\n3;E;F;;;\n", self.admin, limite=1)
        self.assertEqual((bilan["creation"], bilan["inchange"]), (1, 2))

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

    def test_service(self):
        for code in ("DEF", "DAS"):
            Service.objects.create(code=code, nom=code)
        t = "matricule;nom;prenom;service\n"
        A.importer(t + "1;A;B;def\n", self.admin)
        self.assertEqual(A.importer(t + "1;;;\n", self.admin)["inchange"], 1)
        self.assertEqual(User.objects.get(matricule="1").service_principal.code, "DEF")
        A.importer(t + "1;;;DAS\n", self.admin)
        self.assertEqual(User.objects.get(matricule="1").service_principal.code, "DAS")
        self.assertIn("service inconnu", A.analyser(t + "1;;;XX\n", self.admin)[0]["erreurs"][0])

    def test_export_reimporte_ne_change_rien(self):
        u = self.agent("A1", "ADOPTION", MISSIONS[0][1], first_name="Agathe", last_name="=1+1", email="a1@example.com")
        UserMDSProfile.objects.create(user=u, mds=self.mds1, principale=True)
        texte = A.exporter()
        self.assertIn("A1;'=1+1;Agathe;a1@example.com;MDSTEST1;;ADOPTION;1;0;", texte)
        self.assertNotIn("ADM;", texte)
        self.assertEqual(A.importer(texte.encode("utf-8"), self.admin), {"creation": 0, "modification": 0, "inchange": 1, "erreur": 0})


class MissionsTests(Base):
    """Une colonne par mission : 1 la donne, 0 la retire, vide ne change rien."""
    T = "matricule;nom;prenom;profils;ip;aed\n"

    def codes(self, matricule):
        return set(User.objects.get(matricule=matricule).profils.values_list("code", flat=True))

    def test_donner_et_retirer(self):
        A.importer(self.T + "1;A;B;MDS_AGENTS_SOCIAUX;1;0\n2;C;D;MDS_AGENTS_SOCIAUX;;oui\n", self.admin)
        self.assertEqual(self.codes("1"), {"MDS_AGENTS_SOCIAUX", "MISSION_IP"})
        self.assertEqual(self.codes("2"), {"MDS_AGENTS_SOCIAUX", "MISSION_AED"})
        bilan = A.importer(self.T + "1;;;;0;1\n2;;;;;\n", self.admin)
        self.assertEqual((bilan["modification"], bilan["inchange"]), (1, 1))
        self.assertEqual(self.codes("1"), {"MDS_AGENTS_SOCIAUX", "MISSION_AED"})
        self.assertEqual(self.codes("2"), {"MDS_AGENTS_SOCIAUX", "MISSION_AED"})

    def test_refus(self):
        for ligne, attendu in [("1;A;B;;2;\n", "ip : mettre 1 ou 0"), ("1;A;B;MISSION_IP;0;\n", "ip : 0, alors que")]:
            self.assertIn(attendu, " ".join(A.analyser(self.T + ligne, self.admin)[0]["erreurs"]))
        sans_droit = self.agent("X1")
        Profil.objects.filter(code="MISSION_AED").update(actif=False)
        self.assertIn("mission désactivée ou absente", " ".join(A.analyser(self.T + "1;A;B;;;1\n", self.admin)[0]["erreurs"]))
        with patch.object(User, "profils_attribuables", return_value=Profil.objects.none()):
            self.assertIn("vous ne pouvez pas changer la mission",
                          " ".join(A.analyser(self.T + "1;A;B;;1;\n", sans_droit)[0]["erreurs"]))


class MissionParDefautTests(Base):
    """Un profil peut donner une mission par défaut (cadre de MDS) : un 0 dans le fichier l'emporte, un vide la laisse."""
    def test_zero_l_emporte(self):
        mission = Profil.objects.get(code="MISSION_AV_PILOTE")
        cadre = Profil.objects.get(code="MDS_RESPONSABLE")

        def donner(sender, instance, action, pk_set, **kwargs):
            if action == "post_add" and cadre.pk in pk_set:
                instance.profils.add(mission)
        m2m_changed.connect(donner, sender=User.profils.through)
        self.addCleanup(m2m_changed.disconnect, donner, sender=User.profils.through)
        A.importer("matricule;nom;prenom;profils;adultes_vulnerables_pilote\n"
                   "1;A;B;MDS_RESPONSABLE;0\n2;C;D;MDS_RESPONSABLE;\n", self.admin)
        self.assertFalse(User.objects.get(matricule="1").profils.filter(pk=mission.pk).exists())
        self.assertTrue(User.objects.get(matricule="2").profils.filter(pk=mission.pk).exists())


class TitresTests(Base):
    def test_la_colonne_suit_le_vocabulaire_du_departement(self):
        VocabulaireTerritoire.objects.create(structure="Maison de la Solidarité", structure_feminin=True)
        self.addCleanup(oublier_vocabulaire)
        self.assertIn("courriel;maison de la solidarite;service;profils;ip;aed;", A.modele())
        for n, titre in enumerate(["Maison de la solidarité", "mds", "CMS"]):
            A.importer(f"Matricule;Nom;Prénom;{titre}\nV{n};A;B;MDSTEST1\n", self.admin)
            self.assertEqual(User.objects.get(matricule=f"V{n}").mds_principale, self.mds1)
        with self.assertRaises(A.ErreurImport):                    # deux colonnes pour la même chose
            A.analyser("matricule;nom;prenom;mds;cms\n1;A;B;MDSTEST1;\n", self.admin)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(URL), "maison de la solidarite")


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
                        TITRES + "1;A;B;;;;ADOPTION\n", "matricule;nom;prenom;\n1;A;B;x\n", "",
                        TITRES + "".join(f"Z{n};A;B;;;\n" for n in range(A.MAX_LIGNES + 1))):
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
        self.assertContains(r, "MDS : code inconnu")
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
