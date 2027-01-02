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

# ged/tests_droits.py
"""Règles d'accès aux documents (ged/droits.py) et corrections du 2/1/2027. Personnes et fichiers fictifs."""
import os
import tempfile
from datetime import date, timedelta
from io import StringIO
from unittest import mock

import requests
from django.contrib.contenttypes.models import ContentType
from django.core import mail
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import transaction
from django.test import Client, SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from AidFi.models import TypeAide
from AidFi.models.m_afase import DecisionAFASE, DemandeAFASE
from AidFi.models.m_generique import DemandeAide, PieceJustificative
from adultevul.models import CelluleEvaluation, SituationAdulteVulnerable
from beneficiaire.models import Beneficiaire
from beneficiaire.transfert import transferer
from core.models import Profil, User
from ged.effacement import depot_atomique
from ged.entretien import entretien
from ged.models import DocumentGED, DocumentType, FichierAEffacer, HistoriqueDocument
from ged.storage import SeaweedFSStorage, nom_neutre
from ged.utils import get_documents_for_user
from ged.validation import erreurs_fichier
from mds.models import MDS, UserMDSProfile
from protection_enfance.models import InformationPreoccupante

PDF = b"%PDF-1.4 document fictif"
DOSSIER = tempfile.mkdtemp(prefix="ged_droits_")


class Base:
    def setUp(self):
        super().setUp()
        reglages = override_settings(GED_DOSSIER_TEMPORAIRE=DOSSIER)
        reglages.enable()
        self.addCleanup(reglages.disable)
        for f in os.listdir(DOSSIER):
            os.remove(os.path.join(DOSSIER, f))
        for cmd in ("init_capacites", "init_profils", "seed_document_types"):
            call_command(cmd, stdout=StringIO())
        self.m1, self.m2 = (MDS.objects.create(code_mds=f"GD{i}", nom=f"MDS {i}", adresse="1 rue A", code_postal="13815",
                                               ville="Bourg-Littoral") for i in (1, 2))
        self.referent = self.agent("amina", self.m1)
        self.collegue = self.agent("bastien", self.m1)
        self.cadre = self.agent("chloe", self.m1, "MDS_RESPONSABLE")
        self.autre = self.agent("driss", self.m2)
        self.autre_cadre = self.agent("elsa", self.m2, "MDS_RESPONSABLE")
        self.b = Beneficiaire.objects.create(code_interne="GD-1", civilite="MME", nom="ESSAINOM", prenom="Clara",
                                             date_naissance=date(1990, 1, 1), adresse="3 rue C", code_postal="13815",
                                             ville="Bourg-Littoral", mds=self.m1, referent_mds=self.referent)
        self.type = DocumentType.objects.create(code="GD_PIECE", nom="Pièce", categorie="divers")

    def agent(self, login, mds, profil="MDS_AGENTS_SOCIAUX"):
        u = User.objects.create_user(login, password="x", matricule=login.upper())
        u.profils.add(Profil.objects.get(code=profil))
        UserMDSProfile.objects.create(user=u, mds=mds, actif=True, principale=True)
        return u

    def doc(self, auteur=None, objet=None, titre="Pièce", **champs):
        doc = DocumentGED.objects.create(content_object=objet or self.b, type_document=self.type, titre=titre,
                                         uploaded_by=auteur or self.collegue, **champs)
        doc.add_new_version(buffer=ContentFile(PDF, name="p.pdf"), filename="p.pdf", user=auteur)
        return doc

    def client_de(self, user=None):
        c = Client(HTTP_HOST="localhost")
        if user:
            c.force_login(user)
        return c

    def droits(self, user, doc):
        """(lire, gérer), en vérifiant que la liste de la GED dit la même chose que la fiche du document."""
        user, doc = User.objects.get(pk=user.pk), DocumentGED.objects.get(pk=doc.pk)
        lire = doc.peut_etre_vu_par(user)
        self.assertEqual(get_documents_for_user(user).filter(pk=doc.pk).exists(), lire)
        return lire, doc.peut_etre_modifie_par(user)

    def fichier(self, nom="piece.pdf", contenu=PDF):
        return SimpleUploadedFile(nom, contenu)


class DroitsTests(Base, TestCase):
    def test_structure_de_l_usager(self):
        doc = self.doc(auteur=self.collegue)
        self.assertEqual(self.droits(self.referent, doc), (True, True))
        self.assertEqual(self.droits(self.cadre, doc), (True, True))
        self.assertEqual(self.droits(self.collegue, doc), (True, False))      # déposé, mais pas en charge
        self.assertEqual(self.droits(self.autre, doc), (False, False))
        self.assertEqual(self.droits(self.autre_cadre, doc), (False, False))

    def test_sans_referent_l_auteur_gere(self):
        doc = self.doc(auteur=self.collegue)
        Beneficiaire.objects.update(referent_mds=None)
        self.assertEqual(self.droits(self.collegue, doc), (True, True))
        self.assertEqual(self.droits(self.referent, doc), (True, False))

    def test_changement_de_site(self):
        avant = self.doc(auteur=self.referent)
        transferer(self.b, [], self.m2, self.cadre)
        Beneficiaire.objects.filter(pk=self.b.pk).update(referent_mds=self.autre)
        apres = self.doc(auteur=self.autre)
        for agent in (self.referent, self.collegue, self.cadre):
            self.assertEqual(self.droits(agent, avant), (True, False))        # l'ancien site garde la lecture
            self.assertEqual(self.droits(agent, apres), (False, False))       # pas ce qui arrive ensuite
        for doc in (avant, apres):
            self.assertEqual(self.droits(self.autre, doc), (True, True))      # le nouvel agent hérite de tout
            self.assertEqual(self.droits(self.autre_cadre, doc), (True, True))
        self.assertEqual(self.client_de(self.referent).get("/ged/beneficiaires/GD-1/documents/").status_code, 200)

    def test_agent_nomme_dans_une_ip(self):
        doc = self.doc()
        ip = InformationPreoccupante.objects.create(date_reception_crip=timezone.localdate(), description="Faits fictifs",
                                                    famille=self.b, mds=self.m1, statut="EN_EVALUATION", binome_1=self.autre)
        self.assertEqual(self.droits(self.autre, doc), (True, False))
        self.assertEqual(self.droits(self.autre_cadre, doc), (False, False))  # pas nommé
        InformationPreoccupante.objects.filter(pk=ip.pk).update(statut="CLOTUREE")
        self.assertEqual(self.droits(self.autre, doc), (False, False))        # IP terminée

    def test_suivi_conjoint(self):
        doc = self.doc()
        s = SituationAdulteVulnerable.objects.create(faits="Faits fictifs", personne_nom="ESSAINOM", famille=self.b,
                                                     mds=self.m1, statut="EVALUATION")
        CelluleEvaluation.objects.create(situation=s, date_cellule=timezone.localdate()).referents.add(self.autre)
        self.assertEqual(self.droits(self.autre, doc), (True, False))
        s.delete()
        self.assertEqual(self.droits(self.autre, doc), (False, False))
        doc.agents_autorises.add(self.autre)                                   # nommé sur le document
        self.assertEqual(self.droits(self.autre, doc), (True, False))

    def test_confidentialite(self):
        nominatif = self.doc(auteur=self.collegue, confidentialite="CONFIDENTIEL")
        self.assertEqual(self.droits(self.collegue, nominatif)[0], True)      # l'auteur relit son dépôt
        self.assertEqual(self.droits(self.referent, nominatif), (False, False))
        direction = self.doc(auteur=self.collegue, confidentialite="TRES_CONFIDENTIEL")
        direction.agents_autorises.add(self.autre)
        self.assertEqual(self.droits(self.collegue, direction), (False, False))
        self.assertEqual(self.droits(self.autre, direction), (False, False))
        self.assertEqual(self.droits(self.cadre, direction), (True, True))

    def test_piece_d_ip_et_autre_mds(self):
        ip = InformationPreoccupante.objects.create(date_reception_crip=timezone.localdate(), description="Faits fictifs",
                                                    mds=self.m1, statut="EN_EVALUATION")
        doc = self.doc(auteur=self.cadre, objet=ip, confidentialite="TRES_CONFIDENTIEL")
        for url in ("edit", "delete"):                                         # avant : supprimée par ce cadre
            self.assertEqual(self.client_de(self.autre_cadre).post(f"/ged/documents/{doc.pk}/{url}/").status_code, 403)
        self.assertTrue(DocumentGED.objects.filter(pk=doc.pk).exists())
        self.assertFalse(get_documents_for_user(self.cadre).filter(pk=doc.pk).exists())
        su = User.objects.create_superuser("su", password="x", matricule="SU")
        self.assertEqual(self.client_de(su).get(f"/ged/documents/{doc.pk}/").status_code, 200)

    def test_service_afase(self):
        aide, _ = TypeAide.objects.get_or_create(code="AFASE", defaults={"nom": "AFASE"})
        d = DemandeAFASE.objects.create(beneficiaire=self.b, demandeur=self.b, type_aide=aide, montant_sollicite=100,
                                        duree_demande=1, motif_envisage="5", statut="ACCORDEE", cree_par=self.referent)
        DecisionAFASE.objects.create(demande=d, type_decision="ACCORD", montant_accorde=100, duree_accordee=1,
                                     decide_par=self.cadre, date_transmission_controle=timezone.now())
        from ged.services import stocker_pdf_afase
        pdf = stocker_pdf_afase(d, ContentFile(PDF), self.cadre)
        rib, fausse = self.doc(titre="RIB de Clara"), self.doc(titre="Identité")
        PieceJustificative.objects.create(demande=d, document_ged=rib, type_piece="RIB")
        PieceJustificative.objects.create(demande=d, document_ged=fausse, type_piece="DECISION")   # mal étiquetée
        uagaf = User.objects.create_user("uagaf", password="x", matricule="UAGAF")
        uagaf.profils.add(Profil.objects.get(code="SERVICE_CONTROLE_AFASE"))
        self.assertFalse(pdf.peut_etre_vu_par(uagaf))                          # pas encore transmise
        DemandeAide.objects.filter(pk=d.pk).update(statut="TRANSMISE_CONTROLE")
        self.assertTrue(pdf.peut_etre_vu_par(uagaf))
        self.assertFalse(pdf.peut_etre_modifie_par(uagaf))
        for annexe in (rib, fausse):
            self.assertFalse(annexe.peut_etre_vu_par(uagaf))
            self.assertEqual(self.client_de(uagaf).get(f"/ged/documents/{annexe.pk}/download/").status_code, 403)
        r = self.client_de(uagaf).get(reverse("AidFi:afase_detail", args=[d.pk]))
        self.assertContains(r, "réservée à la MDS", count=2)
        self.assertNotContains(r, "RIB de Clara")
        self.assertContains(r, f"/ged/documents/{pdf.pk}/download/")
        self.assertEqual(self.droits(self.referent, pdf), (True, False))      # décision : seul un cadre la supprime
        self.assertEqual(self.droits(self.cadre, pdf), (True, True))

        # Le mail ne contient que ce PDF, même si une annexe est étiquetée « décision »
        from AidFi.services import afase_circuit as circuit
        with override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                               AFASE_UAGAF_EMAILS=["uagaf@exemple.fr"]):
            circuit._envoyer_dossier(d, self.cadre, "MAIL")
            (envoye,) = mail.outbox
            self.assertEqual([(a[0], a[1]) for a in envoye.attachments], [(f"Décision AFASE - Dossier {d.pk}.pdf", PDF)])
            # PDF illisible ou absent : rien ne part
            with mock.patch.object(SeaweedFSStorage, "open", side_effect=OSError):
                with self.assertRaisesMessage(circuit.CircuitErreur, "illisible"):
                    circuit._envoyer_dossier(d, self.cadre, "MAIL")
            pdf.delete()
            with self.assertRaisesMessage(circuit.CircuitErreur, "absent"):
                circuit._envoyer_dossier(d, self.cadre, "MAIL")
            self.assertEqual(len(mail.outbox), 1)


class EcransTests(Base, TestCase):
    def donnees(self, **champs):
        return {"titre": "Pièce", "type_document": self.type.pk, "confidentialite": "RESTREINT", **champs}

    def test_modifier_et_remplacer_le_fichier(self):
        doc = self.doc()
        c, url = self.client_de(self.referent), f"/ged/documents/{doc.pk}/edit/"
        self.assertContains(c.get(url), "Remplacer le fichier")
        c.post(url, self.donnees(titre="Nouveau titre"))
        doc.refresh_from_db()
        self.assertEqual((doc.titre, doc.versions.count()), ("Nouveau titre", 1))
        c.post(url, self.donnees(file=self.fichier(contenu=PDF + b" NOUVEAU")))
        doc.refresh_from_db()
        contenu = b"".join(c.get(f"/ged/documents/{doc.pk}/download/"))
        self.assertEqual(contenu, PDF + b" NOUVEAU")
        self.assertEqual((doc.versions.count(), doc.taille_octets), (2, len(contenu)))
        r = c.post(url, self.donnees(titre=""))                                # saisie refusée : la page se réaffiche
        self.assertEqual(r.status_code, 200)

    def test_remplacement_refuse_si_le_stockage_est_en_panne(self):
        doc = self.doc()
        with mock.patch.object(SeaweedFSStorage, "_save_temporary", side_effect=OSError):
            r = self.client_de(self.referent).post(f"/ged/documents/{doc.pk}/edit/",
                                                   self.donnees(titre="Autre", file=self.fichier()))
        self.assertContains(r, "rien n&#x27;a été modifié")
        doc.refresh_from_db()
        self.assertEqual((doc.titre, doc.versions.count()), ("Pièce", 1))

    def test_supprimer(self):
        doc = self.doc()
        url = f"/ged/documents/{doc.pk}/delete/"
        self.assertEqual(self.client_de(self.collegue).post(url).status_code, 403)
        c = self.client_de(self.referent)
        self.assertContains(c.get(url), "Supprimer ce document")
        with self.captureOnCommitCallbacks(execute=True):
            r = c.post(url, follow=True)
        self.assertContains(r, "définitivement supprimé")
        self.assertFalse(DocumentGED.objects.exists())
        self.assertEqual(os.listdir(DOSSIER), [])
        h = HistoriqueDocument.objects.get(action="SUPPRESSION")
        self.assertEqual((h.document_titre_archive, h.utilisateur), ("Pièce", self.referent))

    def test_historique_d_un_depot(self):
        self.client_de(self.referent).post("/ged/beneficiaires/GD-1/upload/", self.donnees(file=self.fichier()))
        h = HistoriqueDocument.objects.get()
        self.assertEqual((h.action, h.document_titre_archive), ("CREATION", "Pièce"))

    def test_types_de_documents(self):
        su = User.objects.create_superuser("su", password="x", matricule="SU")
        c = self.client_de(su)
        self.assertContains(c.get("/ged/document-types/"), "GD_PIECE")
        self.assertEqual(c.get("/ged/document-types/create/").status_code, 200)
        url = f"/ged/document-types/{self.type.pk}/edit/"
        self.assertContains(c.get(url), "pdf, jpg, jpeg, png")
        donnees = {"code": "GD_PIECE", "nom": "Pièce", "categorie": "divers", "taille_max_mb": 5, "actif": "on"}
        self.assertContains(c.post(url, {**donnees, "extensions_autorisees": "pdf, exe"}), "jamais acceptées")
        c.post(url, {**donnees, "extensions_autorisees": ".PDF, odt"})
        self.type.refresh_from_db()
        self.assertEqual(self.type.extensions_autorisees, ["pdf", "odt"])
        self.assertEqual(self.client_de(self.cadre).get(url).status_code, 403)

    def test_sans_connexion(self):
        doc = self.doc()
        for url in ("documents/", "beneficiaires/GD-1/upload/", "beneficiaires/GD-1/documents/", "document-types/",
                    "document-types/create/", *(f"documents/{doc.pk}/{x}" for x in ("", "edit/", "delete/", "download/"))):
            r = self.client_de().get(f"/ged/{url}")
            self.assertEqual(r.status_code, 302, url)
            self.assertIn("/login/", r.url)

    def test_nom_de_l_usager_cache_aux_autres_structures(self):
        self.doc()
        for page in ("upload", "documents"):
            r = self.client_de(self.autre).get(f"/ged/beneficiaires/GD-1/{page}/")
            self.assertNotContains(r, "ESSAINOM", status_code=403)

    def test_lecture_pendant_une_panne(self):
        doc = self.doc()
        env = {k: v for k, v in os.environ.items() if k != "RENDER" and not k.startswith("PCLOUD_")}
        with mock.patch.dict(os.environ, env, clear=True), override_settings(
                GED_STOCKAGE_TEMPORAIRE=False, SEAWEEDFS_VOLUME_URL="http://127.0.0.1:1"):
            r = self.client_de(self.referent).get(f"/ged/documents/{doc.pk}/download/", follow=True)
        self.assertContains(r, "momentanément illisible")

    def test_gestionnaire_de_cles_injoignable(self):
        """Le dépôt est refusé avec un message, sans page d'erreur, sur tous les écrans."""
        from logement.models import SaisineCOPP
        from messagerie.models import Message
        m = Message.objects.create(expediteur=self.cadre, destinataire=self.referent, objet="Q", contenu="?",
                                   cree_par=self.cadre)
        s = SaisineCOPP.objects.create(beneficiaire=self.b, mds=self.m1, cree_par=self.referent)
        c = self.client_de(self.referent)
        with mock.patch.dict(os.environ, {"GED_KMS": "openbao", "OPENBAO_ADDR": "http://127.0.0.1:1", "OPENBAO_TOKEN": "t"}):
            for url, donnees in (
                    ("/ged/beneficiaires/GD-1/upload/", self.donnees(file=self.fichier())),
                    (f"/messagerie/repondre/{m.pk}/", {"contenu": "R", "nouveaux_fichiers": self.fichier()}),
                    (f"/logement/copp/{s.pk}/modifier/", {"rapport_social": "R", "type_piece": ["CI"],
                                                          "nouvelles_pieces": [self.fichier()]})):
                self.assertContains(c.post(url, donnees, follow=True), "le chiffrement des documents est indisponible")
        self.assertFalse(DocumentGED.objects.exists())
        self.assertEqual(Message.objects.count(), 1)

    def test_nom_au_telechargement(self):
        self.assertEqual(self.doc(titre="x.pdf").nom_fichier, "x.pdf")
        self.assertEqual(self.doc(titre="Décision").nom_fichier, "Décision.pdf")

    def test_alertes_d_expiration(self):
        proche = self.doc(date_expiration=timezone.localdate() + timedelta(days=10))
        loin = self.doc(date_expiration=timezone.localdate() + timedelta(days=90))
        self.assertEqual(entretien()[0], 1)
        self.assertEqual(entretien()[0], 0)
        proche.refresh_from_db()
        loin.refresh_from_db()
        self.assertEqual((proche.notification_envoyee, loin.notification_envoyee), (True, False))
        self.client_de(self.referent).post(f"/ged/documents/{proche.pk}/edit/", self.donnees(date_expiration="2040-01-01"))
        proche.refresh_from_db()
        self.assertFalse(proche.notification_envoyee)                          # nouvelle échéance : l'alerte repart


class EffacementTests(Base, TransactionTestCase):
    """Base et stockage restent d'accord, même quand l'un des deux échoue."""

    def test_suppression_annulee(self):
        doc = self.doc()
        with self.assertRaises(RuntimeError), transaction.atomic():
            doc.delete()
            raise RuntimeError
        self.assertEqual(len(os.listdir(DOSSIER)), 1)
        self.assertFalse(FichierAEffacer.objects.exists())

    def test_suppression_pendant_une_panne(self):
        doc = self.doc()
        with mock.patch.object(SeaweedFSStorage, "delete", return_value=False):
            doc.delete()
            self.assertEqual(FichierAEffacer.objects.get().essais, 1)
            self.assertEqual(entretien()[1:], (0, 1))
        self.assertEqual(len(os.listdir(DOSSIER)), 1)
        sortie = StringIO()
        call_command("entretien_ged", stdout=sortie)                           # le stockage est revenu
        self.assertIn("1 fichier(s) effacé(s), 0 fichier(s) encore à effacer", sortie.getvalue())
        self.assertEqual(os.listdir(DOSSIER), [])

    def test_depot_annule(self):
        with self.assertRaises(RuntimeError), depot_atomique():
            self.doc()
            DocumentGED.create_from_buffer(buffer=ContentFile(PDF, name="x.pdf"), filename="x.pdf", content_object=self.b,
                                           type_document=self.type)
            raise RuntimeError
        with self.assertRaises(Exception):                                     # extension trop longue pour la base
            DocumentGED.create_from_buffer(buffer=ContentFile(PDF, name="x"), filename="x.extensiontroplongue",
                                           content_object=self.b, type_document=self.type)
        self.assertEqual(os.listdir(DOSSIER), [])
        self.assertFalse(DocumentGED.objects.exists())


class StockageTests(SimpleTestCase):
    def test_nom_neutre(self):
        self.assertEqual(nom_neutre("CNI_DURAND_Clara.PDF"), "document.pdf")
        self.assertEqual(nom_neutre("sans extension"), "document")
        self.assertEqual(nom_neutre("a.durand-clara"), "document")
        s = SeaweedFSStorage()
        s.use_pcloud = s.use_temporary = False
        with mock.patch("ged.storage.requests.get", return_value=mock.Mock(json=lambda: {"fid": "1,ab"})), \
                mock.patch("ged.storage.requests.post") as envoi:
            s.save("CNI_DURAND_Clara.pdf", ContentFile(PDF))
        self.assertEqual(envoi.call_args.kwargs["files"]["file"][0], "document.pdf")

    def test_reponses_a_une_suppression(self):
        s = SeaweedFSStorage()
        s.use_pcloud = s.use_temporary = False
        for code, attendu in ((202, True), (404, True), (500, False)):
            with mock.patch("ged.storage.requests.delete", return_value=mock.Mock(status_code=code)):
                self.assertIs(s.delete("1,ab"), attendu)
        with mock.patch("ged.storage.requests.delete", side_effect=requests.ConnectionError):
            self.assertIs(s.delete("1,ab"), False)

    def test_contenu_et_extension(self):
        t = DocumentType(extensions_autorisees=["pdf", "png", "docx"], taille_max_mb=1)
        self.assertEqual(erreurs_fichier(SimpleUploadedFile("a.pdf", PDF), t), [])
        for nom in ("a.pdf", "a.png", "a.docx"):
            self.assertTrue(erreurs_fichier(SimpleUploadedFile(nom, b"<html><script>"), t), nom)
