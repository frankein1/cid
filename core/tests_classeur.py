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

# core/tests_classeur.py
"""Classeur Excel du Département : structures, services, missions, agents (core/classeur.py)."""

import io

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import CommandError, call_command
from django.test import TestCase
from openpyxl import Workbook, load_workbook

from core import classeur as C
from core.agents_import import ErreurImport
from core.missions import MISSIONS
from core.models import Profil, Service
from mds.models import MDS, TypeStructure, UserMDSProfile

User = get_user_model()
URL = "/admin/core/classeurdepartement/"
STRUCTURES = ["code", "nom", "type", "rattachement", "adresse", "code_postal", "ville"]
SERVICES = ["code", "nom", "type", "rattachement"]
AGENTS = ["matricule", "nom", "prenom", "mds", "service", "profils", "ip", "aed"]


def fichier(**onglets):
    """Un classeur .xlsx à partir de listes de lignes (première ligne : les titres)."""
    wb = Workbook()
    wb.remove(wb.active)
    for nom, lignes in onglets.items():
        feuille = wb.create_sheet(nom)
        for ligne in lignes:
            feuille.append(ligne)
    sortie = io.BytesIO()
    wb.save(sortie)
    return sortie.getvalue()


DEPARTEMENT = dict(
    # l'antenne est citée avant la structure dont elle dépend ; code postal saisi comme un nombre
    structures=[STRUCTURES,
                ["ANT1", "Val-Paisible", "Antenne", "CMS1", "2 rue B", 1000, "Val-Paisible"],
                ["CMS1", "Ville Centre", "Centre médico-social", None, "1 rue A", "01000", "Ville Centre"]],
    services=[SERVICES, ["PE", "Protection de l'enfance", "service", "DEF"],
              ["DEF", "Direction enfance famille", "Direction", None]],
    missions=[["mission", "libelle", "active"], ["aed", "Suivre les mesures administratives", 1], ["tisf", None, 0]],
    agents=[AGENTS, [1001, "EXEMPLE", "Agathe", "CMS1", "PE", "MDS_DIRECTION_TERRITOIRE", 0, 1],
            ["0002", "MODELE", "Bruno", "ANT1", None, "MDS_AGENTS_SOCIAUX", True, False]])


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("init_profils", verbosity=0, stdout=io.StringIO())
        for _, code, libelle in MISSIONS:
            Profil.objects.get_or_create(code=code, defaults={"nom": libelle})
        cls.admin = User.objects.create_superuser(username="admin-test", password="x-Test-12345!", matricule="ADM")

    def traiter(self, enregistrer=True, **onglets):
        return {b["onglet"]: b for b in C.traiter(C.lire(fichier(**onglets)), self.admin, enregistrer)}

    def erreurs(self, **onglets):
        return " / ".join(e for b in self.traiter(False, **onglets).values() for l in b["lignes"] for e in l["erreurs"])


class DepartementTests(Base):
    def test_tout_un_departement(self):
        bilan = self.traiter(**DEPARTEMENT)
        self.assertEqual([bilan[o]["resume"]["creation"] for o in ("structures", "services", "agents")], [2, 2, 2])
        cms, antenne = MDS.objects.get(code_mds="CMS1"), MDS.objects.get(code_mds="ANT1")
        self.assertEqual((cms.type_mds, antenne.type_mds, antenne.mds_territoire), ("TERRITOIRE", "PROXIMITE", cms))
        self.assertEqual((cms.libelle_type, antenne.libelle_type, antenne.code_postal),
                         ("Centre médico-social", "Antenne", "01000"))
        self.assertEqual(Service.objects.get(code="PE").service_parent.type_service, "DIRECTION")
        self.assertEqual(Profil.objects.get(code="MISSION_AED").nom, "Suivre les mesures administratives")
        self.assertFalse(Profil.objects.get(code="MISSION_TISF").actif)
        agathe, bruno = User.objects.get(matricule="1001"), User.objects.get(matricule="0002")
        self.assertEqual((agathe.mds_principale, agathe.service_principal.code), (cms, "PE"))
        self.assertTrue(agathe.profils.filter(code="MISSION_AED").exists())
        self.assertEqual(set(bruno.profils.values_list("code", flat=True)), {"MDS_AGENTS_SOCIAUX", "MISSION_IP"})

    def test_apercu_n_enregistre_rien(self):
        apercu = self.traiter(False, **DEPARTEMENT)
        self.assertEqual(apercu["agents"]["resume"], {"creation": 2, "modification": 0, "inchange": 0, "erreur": 0})
        self.assertFalse(MDS.objects.exists() or Service.objects.exists() or TypeStructure.objects.exists())
        self.assertFalse(User.objects.filter(matricule="1001").exists())
        self.assertTrue(Profil.objects.get(code="MISSION_TISF").actif)

    def test_le_classeur_telecharge_ne_change_rien(self):
        self.traiter(**DEPARTEMENT)
        octets = C.exporter()
        self.assertEqual(load_workbook(io.BytesIO(octets)).sheetnames, ["structures", "services", "missions", "agents"])
        for b in C.traiter(C.lire(octets), self.admin, enregistrer=True):
            self.assertEqual(b["resume"]["inchange"], len(b["lignes"]), b)

    def test_classeur_d_un_cid_vide(self):
        self.assertEqual([b["onglet"] for b in C.traiter(C.lire(C.exporter()), self.admin)], ["missions"])


class AccesTests(Base):
    """Les noms de types changent, pas les accès : le CODIR voit les structures rattachées, et seulement elles."""
    def test_encadrement(self):
        self.traiter(structures=DEPARTEMENT["structures"] + [["CMS2", "Autre", "Centre médico-social", None, "x", "01000", "y"]])
        u = User.objects.create_user(username="dir", matricule="DIR")
        p = UserMDSProfile.objects.create(user=u, mds=MDS.objects.get(code_mds="CMS1"), fonction="DIRECTEUR", principale=True)
        self.assertEqual(p.intitule, "Directeur du Centre médico-social Ville Centre")
        self.assertEqual(set(u.profils_mds.values_list("mds__code_mds", flat=True)), {"CMS1", "ANT1"})
        self.traiter(structures=[["code", "rattachement"], ["ANT1", "CMS2"]])
        self.assertEqual(set(u.profils_mds.values_list("mds__code_mds", flat=True)), {"CMS1"})

    def test_intitules_d_origine_inchanges(self):
        mds = MDS.objects.create(code_mds="M1", nom="MDS TEST 01", adresse="a", code_postal="1", ville="v")
        p = UserMDSProfile(mds=mds, fonction="DIRECTEUR")
        self.assertEqual(p.intitule_propose(), "Directeur de la MDS de territoire TEST 01")
        self.traiter(structures=[["code", "type"], ["M1", "Antenne"]])
        mds.refresh_from_db()
        self.assertEqual(mds.type_avec_article, "de l'Antenne")
        self.assertTrue(TypeStructure.objects.get(nom="Antenne").feminin)


class RefusTests(Base):
    def test_tout_ou_rien(self):
        onglets = {**DEPARTEMENT, "agents": [AGENTS, ["1", "A", "B", "INCONNUE", None, None, None, None]]}
        with self.assertRaises(ErreurImport):
            self.traiter(**onglets)
        self.assertFalse(MDS.objects.exists() or Service.objects.exists())

    def test_messages(self):
        s = lambda *l: {"structures": [STRUCTURES, *[[*x, "a", "01000", "v"] for x in l]]}
        v = lambda *l: {"services": [SERVICES, *l]}
        for onglets, attendu in [
            (s(["A", "a", None, "Z"]), "code inconnu « Z »"),
            (s(["A", "a", None, "A"]), "à elle-même"),
            (s(["A", "a", None, None], ["B", "b", None, "A"], ["C", "c", None, "B"]), "un seul niveau"),
            (s(["A", "a", None, None], ["a", "b", None, None]), "déjà présent à la ligne 2"),
            (s(["A", None, None, None]), "nom : "),
            (s(["TROP-LONG-CODE", "a", None, None]), "code : "),
            (v(["A", "a", "bureau", None]), "mettre direction ou service"),
            (v(["A", "a", None, "B"], ["B", "b", None, "A"]), "tournent en rond"),
            ({"missions": [["mission", "libelle"], ["piscine", "Surveiller la piscine"]]}, "demanderait un développement"),
            ({"missions": [["mission", "active"], ["ip", "peut-être"]]}, "mettre 1 ou 0"),
        ]:
            with self.subTest(attendu):
                self.assertIn(attendu, self.erreurs(**onglets))

    def test_fichiers_refuses(self):
        for octets in (b"pas un classeur", fichier(feuille1=[["a"], ["b"]]), fichier(structures=[STRUCTURES]),):
            with self.assertRaises(ErreurImport):
                C.lire(octets)
        with self.assertRaisesMessage(ErreurImport, "Colonne inconnue : couleur"):
            self.traiter(structures=[["code", "couleur"], ["A", "bleu"]])


class PageTests(Base):
    def test_apercu_puis_enregistrement(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(URL + "classeur.xlsx").content[:2], b"PK")
        r = self.client.post(URL, {"fichier": SimpleUploadedFile("c.xlsx", fichier(**DEPARTEMENT))})
        self.assertContains(r, "Enregistrer le classeur")
        self.assertFalse(MDS.objects.exists())
        self.assertContains(self.client.post(URL, {"etape": "enregistrer"}, follow=True), "Classeur enregistré")
        self.assertEqual(MDS.objects.count(), 2)
        self.assertContains(self.client.post(URL, {"etape": "enregistrer"}), "Analyse expirée")

    def test_reservee_au_super_administrateur(self):
        agent = User.objects.create_user(username="a", matricule="A", is_staff=True)
        agent.profils.add(Profil.objects.get(code="SUPER_ADMIN"))
        self.client.force_login(agent)
        for url in (URL, URL + "classeur.xlsx"):
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_commande(self):
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".xlsx") as f:
            f.write(fichier(**DEPARTEMENT))
            f.flush()
            call_command("importer_classeur", f.name, auteur="admin-test", stdout=io.StringIO())
            self.assertFalse(MDS.objects.exists())
            call_command("importer_classeur", f.name, auteur="admin-test", enregistrer=True, stdout=io.StringIO())
            self.assertEqual(MDS.objects.count(), 2)
            with self.assertRaises(CommandError):
                call_command("importer_classeur", f.name, auteur="inconnu", stdout=io.StringIO())
