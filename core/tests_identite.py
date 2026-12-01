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

# core/tests_identite.py
"""Identité du Département : valeurs neutres par défaut, fiche d'administration, logo sur le site et les PDF."""

import io

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from PIL import Image
from pypdf import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas as rl_canvas

from core.admin_identite import IdentiteDepartementForm
from core.identite import identite, oublier_identite
from core.models import IdentiteDepartement
from core.pdf_identite import dessiner_logo


def _png():
    tampon = io.BytesIO()
    Image.new("RGB", (40, 20), (14, 58, 102)).save(tampon, format="PNG")
    return tampon.getvalue()


def _texte_pdf_avec_logo():
    tampon = io.BytesIO()
    c = rl_canvas.Canvas(tampon, pagesize=A4)
    dessiner_logo(c, 40, 760, 140, 45)
    c.showPage()
    c.save()
    return PdfReader(io.BytesIO(tampon.getvalue())).pages[0].extract_text()


class IdentiteDepartementTests(TestCase):
    def setUp(self):
        oublier_identite()

    def tearDown(self):
        oublier_identite()

    def test_valeurs_neutres_par_defaut(self):
        fiche = identite()
        self.assertEqual(fiche.nom, "Département d…")
        self.assertEqual(fiche.direction, "Direction de l'action sociale")
        self.assertFalse(fiche.a_un_logo)

    def test_fiche_d_administration_prioritaire(self):
        IdentiteDepartement.objects.create(nom="Département de Test", code="84")
        self.assertEqual(identite().nom, "Département de Test")
        self.assertEqual(identite().code, "84")
        self.assertEqual(IdentiteDepartement.objects.get().pk, 1)

    def test_une_seule_fiche(self):
        IdentiteDepartement(nom="A").save()
        IdentiteDepartement(nom="B").save()
        self.assertEqual(IdentiteDepartement.objects.count(), 1)
        self.assertEqual(identite().nom, "B")

    def test_formulaire_depose_puis_retire_le_logo(self):
        form = IdentiteDepartementForm(data={"nom": "Département de Test"},
                                       files={"fichier_logo": SimpleUploadedFile("logo.png", _png(), "image/png")})
        self.assertTrue(form.is_valid(), form.errors)
        fiche = form.save()
        self.assertTrue(identite().a_un_logo)
        form = IdentiteDepartementForm(data={"nom": "Département de Test", "retirer_logo": "on"}, instance=fiche)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.assertFalse(identite().a_un_logo)

    def test_logo_servi_seulement_s_il_existe(self):
        self.assertEqual(self.client.get("/identite/logo/").status_code, 404)
        IdentiteDepartement.objects.create(nom="Département de Test", logo=_png(), type_logo="image/png")
        reponse = self.client.get("/identite/logo/")
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse["Content-Type"], "image/png")

    def test_pdf_espace_logo_puis_logo(self):
        self.assertIn("Espace logo", _texte_pdf_avec_logo())
        IdentiteDepartement.objects.create(logo=_png(), type_logo="image/png")
        self.assertNotIn("Espace logo", _texte_pdf_avec_logo())

    def test_page_de_connexion_et_pied_de_page(self):
        IdentiteDepartement.objects.create(nom="Département de Test", courriel_support="support@exemple.fr",
                                           logo=_png(), type_logo="image/png")
        page = self.client.get("/login/").content.decode()
        self.assertIn("Département de Test", page)
        self.assertIn("support@exemple.fr", page)
        self.assertIn("/identite/logo/", page)

    def test_administration_ouvre_la_fiche(self):
        admin = get_user_model().objects.create_superuser("admin_identite", password="Mot-de-passe-1")
        self.client.force_login(admin)
        reponse = self.client.get("/admin/core/identitedepartement/")
        self.assertEqual(reponse.status_code, 302)
        self.assertTrue(reponse["Location"].endswith("/admin/core/identitedepartement/add/"))
