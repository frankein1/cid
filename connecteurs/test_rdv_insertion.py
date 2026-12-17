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

# connecteurs/test_rdv_insertion.py
"""
Passerelle rdv-insertion avec un rdv-insertion SIMULÉ. Les charges utiles reprennent le format réel
(RdvBlueprint / InvitationBlueprint, vue « extended », et docs/api/description.md du dépôt
gip-inclusion/rdv-insertion). Données entièrement fictives.
"""
import hashlib
import hmac
import json
import os
from datetime import date
from io import StringIO
from unittest import mock

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from beneficiaire.models import Beneficiaire
from connecteurs import rdv_insertion as rdvi
from connecteurs.models import (
    AppelRdvInsertion,
    AvisRdvInsertion,
    InvitationRdvInsertion,
    LienUsagerRdvInsertion,
    MdsRdvInsertion,
    ParametresRdvInsertion,
    ParticipationRdvInsertion,
)
from core.models import Profil, User
from mds.models import MDS, UserMDSProfile
from planning.models import CreneauRdv

SECRET = "secret-rdvi-essai"
ENV = {"RDVI_SECRET_AVIS": SECRET, "RDVI_AGENT_EMAIL": "service@cid.test", "RDVI_AGENT_MOT_DE_PASSE": "x"}


def signer(corps):
    return hmac.new(SECRET.encode(), corps, hashlib.sha256).hexdigest()


def usager(**kw):
    u = {"id": 722, "first_name": "Lucie", "last_name": "Essai", "birth_date": "1990-01-01", "title": "madame",
         "affiliation_number": None, "department_internal_id": None, "nir": None, "role": "demandeur",
         "phone_number": "+33600000000", "email": "lucie@exemple.test", "address": "3 rue C 13813 Adminville"}
    u.update(kw)
    return u


def avis_rdv(evenement="created", statut="unknown", u=None, rdv_id=325, participation_id=900):
    u = u or usager()
    return {
        "data": {
            "id": rdv_id, "uuid": "2bc2393b-bf2c-47f0-9f84-e30a6b067138", "starts_at": "2026-12-21T09:00:00.000+01:00",
            "duration_in_min": 45, "cancelled_at": None, "address": "1 place de la Mairie, 13813 Adminville",
            "created_by": "user", "status": statut, "users_count": 1,
            "agents": [{"id": 2, "email": "agent@exemple.test", "first_name": "Inès", "last_name": "Agent"}],
            "lieu": {"rdv_solidarites_lieu_id": 9, "name": "Espace insertion", "address": "1 place de la Mairie"},
            "motif": {"rdv_solidarites_motif_id": 45, "name": "RSA Orientation : Convocation sur site", "collectif": False,
                      "motif_category": {"id": 1, "short_name": "rsa_orientation", "name": "RSA orientation"}},
            "users": [u],
            "participations": [{"id": participation_id, "status": statut, "created_by": "user",
                                "starts_at": "2026-12-21T09:00:00.000+01:00", "user": u}],
        },
        "meta": {"model": "Rdv", "event": evenement, "timestamp": "2026-12-17 10:00:00 +0100"},
    }


def avis_invitation(u=None):
    return {
        "data": {"id": 51, "format": "sms", "clicked": False, "rdv_with_referents": False,
                 "created_at": "2026-12-15T10:00:00.000+01:00", "delivery_status": "delivered",
                 "delivered_at": "2026-12-15", "expires_at": "2027-01-15",
                 "motif_category": {"id": 1, "short_name": "rsa_orientation", "name": "RSA orientation"},
                 "user": u or usager()},
        "meta": {"model": "Invitation", "event": "created", "timestamp": "2026-12-15 10:00:00 +0100"},
    }


class Reponse:
    def __init__(self, code, corps=None, entetes=None):
        self.status_code, self._corps, self.headers = code, corps, entetes or {}

    def json(self):
        if self._corps is None:
            raise ValueError
        return self._corps


@mock.patch.dict(os.environ, ENV)
class _Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        for cmd in ("init_capacites", "init_profils"):
            call_command(cmd, stdout=StringIO())
        cls.mds = MDS.objects.create(code_mds="T1", nom="MDS Essai", adresse="1 rue A", code_postal="13813",
                                     ville="Adminville")
        cls.agent = User.objects.create_user("as1", password="x", first_name="Inès", last_name="ESSAI",
                                             email="ines.essai@cid.test", matricule="AS1")
        cls.agent.profils.add(Profil.objects.get(code="MDS_AGENTS_SOCIAUX"))
        UserMDSProfile.objects.create(user=cls.agent, mds=cls.mds, actif=True, principale=True)
        cls.admin = User.objects.create_superuser("su", password="x", matricule="SU", email="su@cid.test")
        cls.benef = Beneficiaire.objects.create(
            code_interne="T-RSA", civilite="MME", nom="ESSAI", prenom="Lucie", date_naissance=date(1990, 1, 1),
            adresse="3 rue C", code_postal="13813", ville="Adminville", mds=cls.mds, numero_caf="7867687",
            nir="2900113813001", telephone_mobile="06 00 00 00 00", email="lucie@exemple.test",
            referent_mds=cls.agent)
        p = ParametresRdvInsertion.get()
        p.actif = True
        p.save()

    def setUp(self):
        cache.delete(rdvi.CLE_CACHE)

    def poster(self, charge, signature=None):
        corps = json.dumps(charge).encode()
        return self.client.post(reverse("connecteurs:rdvi_avis"), corps, content_type="application/json",
                                headers={"X-RDVI-Signature": signature if signature is not None else signer(corps)})


@mock.patch.dict(os.environ, ENV)
class ReceptionTests(_Base):
    def test_desactivee_par_defaut(self):
        ParametresRdvInsertion.objects.update(actif=False)
        self.assertEqual(self.poster(avis_rdv()).status_code, 404)
        self.assertFalse(AvisRdvInsertion.objects.exists())

    def test_sans_secret(self):
        with mock.patch.dict(os.environ, {"RDVI_SECRET_AVIS": ""}):
            self.assertEqual(self.poster(avis_rdv()).status_code, 404)

    def test_signature_fausse(self):
        self.assertEqual(self.poster(avis_rdv(), signature="0" * 64).status_code, 403)
        self.assertFalse(AvisRdvInsertion.objects.exists())

    def test_rdv_rattache_par_nom_prenom_naissance(self):
        r = self.poster(avis_rdv(u=usager(first_name="Lucie", last_name="Essaï")))
        self.assertEqual(r.json(), {"recu": True, "traite": True})
        p = ParticipationRdvInsertion.objects.get()
        self.assertEqual((p.beneficiaire, p.statut, p.categorie, p.pris_par, p.a_rapprocher),
                         (self.benef, "unknown", "rsa_orientation", "user", False))
        self.assertEqual(p.debut.isoformat(), "2026-12-21T08:00:00+00:00")
        self.assertIn("Espace insertion", p.lieu)
        self.assertNotIn("email", p.usager)                       # minimisation : ni contact ni adresse
        self.assertEqual(LienUsagerRdvInsertion.objects.get().usager_id, 722)

    def test_rattache_par_code_cid(self):
        Beneficiaire.objects.create(code_interne="T-2", civilite="MME", nom="ESSAI", prenom="Lucie",
                                    date_naissance=date(1990, 1, 1), adresse="x", code_postal="13813",
                                    ville="Adminville", mds=self.mds)   # homonyme parfait
        self.poster(avis_rdv(u=usager(department_internal_id="T-RSA")))
        self.assertEqual(ParticipationRdvInsertion.objects.get().beneficiaire, self.benef)

    def test_rattache_par_nir_ou_caf(self):
        self.assertEqual(rdvi.rapprocher(usager(id=1, first_name="X", nir="290011381300155")), self.benef)
        self.assertEqual(rdvi.rapprocher(usager(id=1, first_name="X", affiliation_number="7867687")), self.benef)
        self.assertIsNone(rdvi.rapprocher(usager(id=1, first_name="X", affiliation_number="7867687",
                                                 birth_date="1991-01-01")))

    def test_homonymes_a_rapprocher_puis_manuel(self):
        autre = Beneficiaire.objects.create(code_interne="T-2", civilite="MME", nom="ESSAI", prenom="Lucie",
                                            date_naissance=date(1990, 1, 1), adresse="x", code_postal="13813",
                                            ville="Adminville", mds=self.mds)
        self.poster(avis_rdv())
        self.poster(avis_invitation())
        p = ParticipationRdvInsertion.objects.get()
        self.assertTrue(p.a_rapprocher)
        self.client.force_login(self.admin)
        page = self.client.get(reverse("connecteurs:rdvi_etat"))
        self.assertContains(page, "À rapprocher")
        self.client.post(reverse("connecteurs:rdvi_rapprocher", args=["rdv", p.pk]), {"code_interne": "T-2"})
        p.refresh_from_db()
        self.assertEqual((p.beneficiaire, p.a_rapprocher), (autre, False))
        self.assertEqual(InvitationRdvInsertion.objects.get().beneficiaire, autre)   # même usager : suit
        self.poster(avis_rdv(rdv_id=326, participation_id=901))                     # avis suivants : lien connu
        self.assertEqual(ParticipationRdvInsertion.objects.get(participation_id=901).beneficiaire, autre)

    def test_statut_puis_suppression(self):
        self.poster(avis_rdv())
        self.poster(avis_rdv("updated", "seen"))
        self.assertEqual(ParticipationRdvInsertion.objects.get().statut, "seen")
        self.poster(avis_rdv("destroyed", "seen"))
        p = ParticipationRdvInsertion.objects.get()
        self.assertEqual((p.statut, p.supprime), ("revoked", True))

    def test_agenda_du_referent(self):
        self.poster(avis_rdv())
        c = ParticipationRdvInsertion.objects.get().creneau
        self.assertEqual((c.agent, c.beneficiaire, c.statut, c.nature, c.domaine),
                         (self.agent, self.benef, "RESERVE", "PARTENAIRE", "INSERTION"))
        self.assertEqual((str(c.date), str(c.heure_debut), str(c.heure_fin)), ("2026-12-21", "09:00:00", "09:45:00"))
        self.assertIn("RSA orientation — rdv-insertion", c.description)
        self.assertIsNotNone(c.rappel_envoye_le)                    # rdv-insertion envoie déjà ses rappels
        deplace = avis_rdv("updated")
        deplace["data"]["starts_at"] = "2026-12-22T14:30:00.000+01:00"
        self.poster(deplace)
        c.refresh_from_db()
        self.assertEqual((str(c.date), str(c.heure_debut)), ("2026-12-22", "14:30:00"))
        self.poster(avis_rdv("updated", "seen"))
        c.refresh_from_db()
        self.assertEqual(c.statut, "VENU_RECU")
        self.poster(avis_rdv("destroyed"))
        c.refresh_from_db()
        self.assertEqual(c.statut, "ANNULE_MDS")
        self.assertEqual(CreneauRdv.objects.count(), 1)

    def test_agenda_sans_referent_puis_rattachement(self):
        Beneficiaire.objects.filter(pk=self.benef.pk).update(referent_mds=None)
        self.poster(avis_rdv())
        self.assertIsNone(ParticipationRdvInsertion.objects.get().creneau)   # pas de référent : rien
        Beneficiaire.objects.filter(pk=self.benef.pk).update(referent_mds=self.agent)
        p = ParticipationRdvInsertion.objects.get()
        rdvi.rattacher_manuellement(p, Beneficiaire.objects.get(pk=self.benef.pk))
        p.refresh_from_db()
        self.assertEqual(p.creneau.agent, self.agent)

    def test_rdv_deja_annule_pas_inscrit(self):
        self.poster(avis_rdv(statut="revoked"))
        self.assertFalse(CreneauRdv.objects.exists())

    def test_invitation(self):
        self.poster(avis_invitation())
        i = InvitationRdvInsertion.objects.get()
        self.assertEqual((i.beneficiaire, i.format, i.statut_remise, i.categorie_nom),
                         (self.benef, "sms", "delivered", "RSA orientation"))

    def test_avis_illisible_conserve(self):
        corps = b"pas du json"
        r = self.client.post(reverse("connecteurs:rdvi_avis"), corps, content_type="application/json",
                             headers={"X-RDVI-Signature": signer(corps)})
        self.assertEqual(r.json()["traite"], False)
        self.assertTrue(AvisRdvInsertion.objects.get().erreur)

    def test_parcours_rsa_affiche_les_rdv(self):
        self.poster(avis_rdv(statut="noshow"))
        self.client.force_login(self.agent)
        page = self.client.get(reverse("insertion:contrats_beneficiaire", args=["T-RSA"]))
        self.assertContains(page, "Convocations rdv-insertion")
        self.assertContains(page, "Absent")
        self.assertNotContains(page, "Inviter via rdv-insertion")     # invitations non activées


@mock.patch.dict(os.environ, ENV)
class InvitationTests(_Base):
    def setUp(self):
        super().setUp()
        ParametresRdvInsertion.objects.update(invitations_actives=True)
        MdsRdvInsertion.objects.create(mds=self.mds, organisation_id=1234)
        self.envois = []

    def faux(self, reponses):
        reponses = list(reponses)

        def post(url, json=None, timeout=None):            # connexion RDV-Solidarités
            self.envois.append(("POST", url, json))
            return Reponse(200, {"data": {}}, {"access-token": "T", "client": "C", "uid": "service@cid.test"})

        def request(methode, url, headers=None, timeout=None, json=None):
            self.envois.append((methode, url, json, headers))
            return reponses.pop(0)
        return mock.patch.multiple("connecteurs.rdv_insertion.requests", post=post, request=request)

    def test_inviter_depuis_le_parcours(self):
        ok = Reponse(200, {"success": True, "user": {"id": 722}, "invitations": [{"format": "sms"}, {"format": "email"}]})
        self.client.force_login(self.agent)
        with self.faux([ok]):
            page = self.client.get(reverse("insertion:contrats_beneficiaire", args=["T-RSA"]))
            self.assertContains(page, "Inviter via rdv-insertion")
            r = self.client.post(reverse("connecteurs:rdvi_inviter", args=["T-RSA"]),
                                 {"categorie": "rsa_accompagnement"}, follow=True)
        self.assertContains(r, "Invitation envoyée par rdv-insertion : SMS et courriel.")
        connexion, appel = self.envois
        self.assertEqual(connexion[1], "https://demo.rdv-solidarites.fr/api/v1/auth/sign_in")
        self.assertEqual(appel[1], "https://demo.rdv-insertion.fr/api/v1/organisations/1234/users/create_and_invite")
        self.assertEqual((appel[3]["access-token"], appel[3]["client"], appel[3]["uid"]), ("T", "C", "service@cid.test"))
        u = appel[2]["user"]
        self.assertEqual((u["first_name"], u["last_name"], u["title"], u["birth_date"], u["affiliation_number"],
                          u["department_internal_id"], u["referents_to_add"], u["invitation"]),
                         ("Lucie", "ESSAI", "madame", "1990-01-01", "7867687", "T-RSA",
                          [{"email": "ines.essai@cid.test"}], {"motif_category": {"short_name": "rsa_accompagnement"}}))
        self.assertEqual(LienUsagerRdvInsertion.objects.get().beneficiaire, self.benef)
        self.assertTrue(AppelRdvInsertion.objects.filter(action="INVITATION", reussi=True, utilisateur=self.agent).exists())

    def test_reconnexion_si_jetons_expires(self):
        ok = Reponse(200, {"success": True, "user": {"id": 722}, "invitations": []})
        with self.faux([Reponse(401, {"errors": []}), ok]):
            rdvi.inviter(self.benef, self.agent)
        self.assertEqual([e[0] for e in self.envois], ["POST", "POST", "POST", "POST"])   # connexion ×2, appel ×2

    def test_refus_lisible(self):
        erreur = Reponse(422, {"success": False, "errors": [{"error_details": "Le NIR est invalide"}]})
        with self.faux([erreur]), self.assertRaisesMessage(rdvi.RdvInsertionErreur, "Le NIR est invalide"):
            rdvi.inviter(self.benef, self.agent)
        self.assertTrue(AppelRdvInsertion.objects.filter(action="INVITATION", reussi=False, code_http=422).exists())

    def test_sans_coordonnees(self):
        Beneficiaire.objects.filter(pk=self.benef.pk).update(email="", telephone_mobile="")
        self.benef.refresh_from_db()
        with self.assertRaisesMessage(rdvi.RdvInsertionErreur, "Ni courriel ni téléphone"):
            rdvi.inviter(self.benef, self.agent)

    def test_desactivees(self):
        ParametresRdvInsertion.objects.update(invitations_actives=False)
        with self.assertRaises(rdvi.RdvInsertionErreur):
            rdvi.inviter(self.benef, self.agent)

    def test_page_etat(self):
        self.client.force_login(self.admin)
        page = self.client.get(reverse("connecteurs:rdvi_etat"))
        self.assertContains(page, "Invitations depuis CID : actives")
        self.assertContains(page, "/connecteurs/rdv-insertion/avis/")
        self.client.force_login(self.agent)
        self.assertEqual(self.client.get(reverse("connecteurs:rdvi_etat")).status_code, 302)
