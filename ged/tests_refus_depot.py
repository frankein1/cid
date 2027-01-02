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


"""Si SeaweedFS ne répond pas, le dépôt est refusé : rien n'est écrit ailleurs, et l'agent est prévenu."""
import os
import tempfile
from datetime import date
from io import StringIO
from unittest import mock

import requests
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from AidFi.models import TypeAide
from AidFi.models.m_afase import DecisionAFASE, DemandeAFASE
from AidFi.models.m_referentiel import ReferentielMotifAFASE
from beneficiaire.models import Beneficiaire
from core.models import Profil, User
from ged.models import DocumentGED, DocumentType
from ged.storage import SeaweedFSStorage, StockageIndisponible
from logement.models import SaisineCOPP
from mds.models import MDS, UserMDSProfile
from messagerie.models import Message

PDF = b"%PDF-1.4 document fictif"
REFUS = "le stockage des documents ne répond pas"
DOSSIER = tempfile.mkdtemp(prefix="ged_refus_")


class _EnPanne:
    """Réglages de production (ni pCloud, ni Render, ni stockage temporaire), avec un SeaweedFS arrêté."""
    def setUp(self):
        super().setUp()
        reglages = override_settings(GED_STOCKAGE_TEMPORAIRE=False, GED_DOSSIER_TEMPORAIRE=DOSSIER,
                                     SEAWEEDFS_MASTER_URL="http://127.0.0.1:1", SEAWEEDFS_VOLUME_URL="http://127.0.0.1:1")
        reglages.enable()
        self.addCleanup(reglages.disable)
        env = {k: v for k, v in os.environ.items() if k != "RENDER" and not k.startswith("PCLOUD_")}
        p = mock.patch.dict(os.environ, env, clear=True)
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        self.assertEqual(os.listdir(DOSSIER), [])          # jamais de copie dans le stockage temporaire
        super().tearDown()


class StockageTests(_EnPanne, SimpleTestCase):
    def deposer(self):
        return SeaweedFSStorage().save("essai.pdf", ContentFile(PDF, name="essai.pdf"))

    def test_serveur_arrete(self):
        with self.assertRaises(StockageIndisponible):
            self.deposer()

    def test_reponses_inattendues(self):
        """Le serveur maître répond, mais sans identifiant (disque plein), ou l'envoi du fichier échoue."""
        sans_fid = mock.Mock(json=lambda: {"error": "No free volumes left!"})
        avec_fid = mock.Mock(json=lambda: {"fid": "1,ab"})
        echec = mock.Mock()
        echec.raise_for_status.side_effect = requests.HTTPError("500")
        with mock.patch("ged.storage.requests.get", return_value=sans_fid), self.assertRaises(StockageIndisponible):
            self.deposer()
        with mock.patch("ged.storage.requests.get", return_value=avec_fid), \
                mock.patch("ged.storage.requests.post", return_value=echec), self.assertRaises(StockageIndisponible):
            self.deposer()


class EcransTests(_EnPanne, TestCase):
    def setUp(self):
        super().setUp()
        for cmd in ("init_capacites", "init_profils", "seed_document_types"):
            call_command(cmd, stdout=StringIO())
        self.mds = MDS.objects.create(code_mds="RD1", nom="MDS ESSAI", adresse="1 rue A", code_postal="13815",
                                      ville="Bourg-Littoral")
        self.ts, self.collegue = self.agent("amina", "MDS_AGENTS_SOCIAUX"), self.agent("bastien", "MDS_AGENTS_SOCIAUX")
        self.cadre = self.agent("hugo", "MDS_RESPONSABLE")
        self.b = Beneficiaire.objects.create(code_interne="RD-1", civilite="MME", nom="ESSAI", prenom="Clara",
                                             date_naissance=date(1990, 1, 1), adresse="3 rue C", code_postal="13815",
                                             ville="Bourg-Littoral", mds=self.mds)

    def agent(self, login, profil):
        u = User.objects.create_user(login, password="x", matricule=login.upper())
        u.profils.add(Profil.objects.get(code=profil))
        UserMDSProfile.objects.create(user=u, mds=self.mds, actif=True, principale=True)
        return u

    def poster(self, user, url, donnees):
        c = Client(HTTP_HOST="localhost")
        c.force_login(user)
        return c.post(url, donnees, follow=True)

    def fichier(self):
        return SimpleUploadedFile("piece.pdf", PDF, content_type="application/pdf")

    def afase(self, statut="DEPOSEE"):
        type_aide, _ = TypeAide.objects.get_or_create(code="AFASE", defaults={"nom": "AFASE"})
        ReferentielMotifAFASE.objects.get_or_create(code="5", defaults={"libelle": "Frais de cantine"})
        return DemandeAFASE.objects.create(beneficiaire=self.b, demandeur=self.b, type_aide=type_aide, montant_sollicite=100,
                                           duree_demande=1, motif_envisage="5", statut=statut, cree_par=self.ts)

    def test_depot_sur_la_fiche(self):
        t = DocumentType.objects.filter(actif=True, extensions_autorisees__contains=["pdf"]).first()
        r = self.poster(self.ts, "/ged/beneficiaires/RD-1/upload/", {
            "file": self.fichier(), "titre": "Pièce", "type_document": t.pk, "confidentialite": "RESTREINT"})
        self.assertContains(r, REFUS)
        self.assertFalse(DocumentGED.objects.exists())

    def test_message_et_reponse(self):
        r = self.poster(self.ts, "/messagerie/nouveau/", {
            "destinataire": self.collegue.pk, "objet": "O", "contenu": "C", "nouveaux_fichiers": self.fichier()})
        self.assertContains(r, "Message non envoyé")
        self.assertContains(r, REFUS)
        self.assertFalse(Message.objects.exists())
        m = Message.objects.create(expediteur=self.collegue, destinataire=self.ts, objet="Q", contenu="?", cree_par=self.collegue)
        r = self.poster(self.ts, f"/messagerie/repondre/{m.pk}/", {"contenu": "R", "nouveaux_fichiers": self.fichier()})
        self.assertContains(r, "Réponse non envoyée")
        self.assertEqual(Message.objects.count(), 1)
        self.assertFalse(DocumentGED.objects.exists())

    def test_decision_afase_annulee(self):
        """Sans le PDF archivé, la décision n'est pas enregistrée ; le formulaire revient rempli."""
        d = self.afase()
        r = self.poster(self.cadre, reverse("AidFi:afase_decision", args=[d.pk]), {
            "type_decision": "ACCORD", "code_decision": "5", "montant_accorde": "100", "duree_accordee": "1"})
        self.assertContains(r, "Décision non enregistrée")
        d.refresh_from_db()
        self.assertEqual(d.statut, "DEPOSEE")
        self.assertFalse(DecisionAFASE.objects.exists())
        self.assertFalse(DocumentGED.objects.exists())

    def test_piece_afase(self):
        d = self.afase("EN_INSTRUCTION")
        t = DocumentType.objects.filter(actif=True, extensions_autorisees__contains=["pdf"]).first()
        r = self.poster(self.ts, reverse("AidFi:afase_ajouter_document", args=[d.pk]), {
            "file": self.fichier(), "titre": "Pièce", "type_document": t.pk, "confidentialite": "RESTREINT", "type_piece": "RIB"})
        self.assertContains(r, REFUS)
        self.assertFalse(DocumentGED.objects.exists())

    def test_saisine_gardee_sans_la_piece(self):
        s = SaisineCOPP.objects.create(beneficiaire=self.b, mds=self.mds, cree_par=self.ts)
        r = self.poster(self.ts, f"/logement/copp/{s.pk}/modifier/", {
            "rapport_social": "Rapport fictif.", "type_piece": ["CI"], "nouvelles_pieces": [self.fichier()]})
        self.assertContains(r, REFUS)
        s.refresh_from_db()
        self.assertEqual(s.rapport_social, "Rapport fictif.")
        self.assertFalse(DocumentGED.objects.exists())
