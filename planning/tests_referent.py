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

# planning/tests_referent.py
"""Règles du référent social (planning/referent.py). Données fictives."""
from datetime import date, time, timedelta
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from beneficiaire.models import Beneficiaire
from core.models import Profil, User
from mds.models import MDS, MDSReception, UserMDSProfile
from planning import referent as regles
from planning.models import (
    AbsenceReferent,
    Astreinte,
    CreneauRdv,
    DemandeCadre,
    HistoriqueReferent,
    ParametresReferent,
)


class JoursFeriesTests(TestCase):
    def test_jours_feries_2027(self):
        from planning.utils import est_jour_ferie
        feries = [d for d in (date(2027, 1, 1) + timedelta(days=i) for i in range(365)) if est_jour_ferie(d)]
        self.assertEqual(feries, [date(2027, *md) for md in (
            (1, 1), (3, 29), (5, 1), (5, 6), (5, 8), (5, 17), (7, 14), (8, 15), (11, 1), (11, 11), (12, 25))])


class _Base(TestCase):
    def setUp(self):
        # Les créneaux sont posés aujourd'hui ou dans cinq jours : les tests doivent passer aussi un jour férié
        ferie = patch("planning.utils.est_jour_ferie", return_value=False)
        ferie.start()
        self.addCleanup(ferie.stop)

    @classmethod
    def setUpTestData(cls):
        for cmd in ("init_capacites", "init_profils"):
            call_command(cmd, stdout=StringIO())
        cls.mds = MDS.objects.create(code_mds="TR1", nom="MDS Essai", adresse="1 rue A", code_postal="13813",
                                     ville="Adminville")
        cls.salle = MDSReception.objects.create(mds=cls.mds, nom="Salle A")

        def compte(nom, profil):
            u = User.objects.create_user(nom, password="x", first_name=nom.capitalize(), last_name="ESSAI",
                                         matricule=nom.upper(), mds_principale=cls.mds)
            u.profils.add(Profil.objects.get(code=profil))
            UserMDSProfile.objects.create(user=u, mds=cls.mds, actif=True, principale=True)
            return u
        cls.ref = compte("referente", "MDS_AGENTS_SOCIAUX")
        cls.autre = compte("autre", "MDS_AGENTS_SOCIAUX")
        cls.accueil = compte("accueil", "MDS_AGENTS_SOCIAUX")
        cls.cadre = compte("cadre", "MDS_CADRES")
        cls.benef = Beneficiaire.objects.create(code_interne="T-REF", civilite="MME", nom="ESSAI", prenom="Lucie",
                                                date_naissance=date(1990, 1, 1), adresse="3 rue C",
                                                code_postal="13813", ville="Adminville", mds=cls.mds,
                                                referent_mds=cls.ref)
        cls.jour = date.today() + timedelta(days=5)

    def creneau(self, agent, heure=9, jour=None):
        return CreneauRdv.objects.create(date=jour or self.jour, heure_debut=time(heure), heure_fin=time(heure, 30),
                                         mds=self.mds, salle=self.salle, agent=agent, statut='DISPONIBLE')

    def exclusif(self, **kw):
        p = ParametresReferent.get()
        p.mode = ParametresReferent.EXCLUSIF
        for k, v in kw.items():
            setattr(p, k, v)
        p.save()

    def reserver(self, user, creneau, urgence=False):
        self.client.force_login(user)
        donnees = {"beneficiaire_recherche": "ESSAI Lucie (T-REF)", "beneficiaire_id": self.benef.pk,
                   "domaine": "SOCIAL", "description": "Point de situation", "duree_minutes": 30}
        if urgence:
            donnees["urgence"] = "1"
        self.client.post(reverse("planning:reserver_rdv", args=[creneau.pk, self.benef.pk]), donnees)
        creneau.refresh_from_db()
        return creneau.statut == 'RESERVE'


class PrioritaireTests(_Base):
    def test_par_defaut_tout_agent(self):
        c = self.creneau(self.autre)
        self.assertTrue(self.reserver(self.accueil, c))


class ExclusifTests(_Base):
    def setUp(self):
        super().setUp()
        self.exclusif(astreintes=True, criteres_urgence="Expulsion imminente")

    def test_accueil_seulement_agenda_du_referent(self):
        self.creneau(self.ref, 9)
        self.creneau(self.autre, 10)
        self.client.force_login(self.accueil)
        page = self.client.get(reverse("planning:choisir_creneau", args=[self.benef.pk]))
        self.assertEqual([c.agent for c in page.context["creneaux"]], [self.ref])
        self.assertContains(page, "seuls ses créneaux sont proposés")

    def test_reservation_chez_un_autre_refusee_sauf_cadre(self):
        c = self.creneau(self.autre)
        self.assertFalse(self.reserver(self.accueil, c))
        self.assertTrue(self.reserver(self.cadre, c))            # le cadre emporte la décision

    def test_astreinte_urgence(self):
        c = self.creneau(self.autre, 9, jour=date.today())
        Astreinte.objects.create(mds=self.mds, agent=self.autre, date=date.today(), heure_debut=time(8),
                                 heure_fin=time(12))
        self.client.force_login(self.accueil)
        page = self.client.get(reverse("planning:choisir_creneau", args=[self.benef.pk]))
        self.assertEqual(list(page.context["astreintes"]), [c])
        self.assertContains(page, "Expulsion imminente")
        self.assertFalse(self.reserver(self.accueil, c))          # sans « urgence » : refusé
        self.assertTrue(self.reserver(self.accueil, c, urgence=True))

    def test_absence_file_du_cadre_puis_agent_designe(self):
        AbsenceReferent.objects.create(agent=self.ref, debut=date.today() - timedelta(days=3),
                                       retour_prevu=date.today() + timedelta(days=30), declaree_par=self.cadre)
        self.creneau(self.ref, 9)                                  # créneau existant mais référent absent
        c = self.creneau(self.autre, 10)
        self.client.force_login(self.accueil)
        page = self.client.get(reverse("planning:choisir_creneau", args=[self.benef.pk]))
        self.assertEqual(page.context["creneaux"], [])
        self.assertContains(page, "Transmettre au cadre")
        self.client.post(reverse("planning:transmettre_cadre", args=[self.benef.pk]), {"detail": "Dossier FSL"})
        d = DemandeCadre.objects.get()
        self.assertEqual((d.origine, d.statut, d.referent), (DemandeCadre.ACCUEIL, DemandeCadre.A_TRAITER, self.ref))
        self.client.force_login(self.cadre)
        self.assertContains(self.client.get(reverse("planning:referent_cadre")), "Dossier FSL")
        self.client.post(reverse("planning:referent_decider", args=[d.pk]), {"action": "designer", "agent": self.autre.pk})
        self.assertTrue(self.reserver(self.accueil, c))           # l'accueil place la personne chez l'agent désigné
        d.refresh_from_db()
        self.assertEqual(d.statut, DemandeCadre.CLOSE)

    def test_attente_retour(self):
        d = regles.transmettre(self.benef, DemandeCadre.ACCUEIL, "x")
        self.client.force_login(self.cadre)
        self.client.post(reverse("planning:referent_decider", args=[d.pk]), {"action": "attendre"})
        d.refresh_from_db()
        self.assertEqual(d.statut, DemandeCadre.ATTENTE_RETOUR)

    def test_page_cadre_reservee(self):
        self.client.force_login(self.accueil)
        self.assertEqual(self.client.get(reverse("planning:referent_cadre")).status_code, 302)


class ChangementReferentTests(_Base):
    def modifier(self, user, nouveau, motif=""):
        self.client.force_login(user)
        page = self.client.get(reverse("beneficiaire:modifier_beneficiaire", args=["T-REF"]))
        donnees = {k: v for k, v in page.context["form"].initial.items() if v is not None and not isinstance(v, list)}
        donnees.update({"referent_mds": nouveau.pk, "motif_referent": motif,
                        "date_naissance": "01/01/1990"})
        return self.client.post(reverse("beneficiaire:modifier_beneficiaire", args=["T-REF"]), donnees)

    def test_reserve_au_cadre(self):
        p = ParametresReferent.get()
        p.qui_change = ParametresReferent.CADRE
        p.save()
        self.modifier(self.accueil, self.autre, "essai")
        self.benef.refresh_from_db()
        self.assertEqual(self.benef.referent_mds, self.ref)          # champ verrouillé pour l'agent
        r = self.modifier(self.cadre, self.autre)
        self.assertContains(r, "motif du changement")
        self.modifier(self.cadre, self.autre, "Réorganisation des secteurs")
        self.benef.refresh_from_db()
        self.assertEqual(self.benef.referent_mds, self.autre)
        h = HistoriqueReferent.objects.get()
        self.assertEqual((h.ancien, h.nouveau, h.par, h.motif), (self.ref, self.autre, self.cadre,
                                                                 "Réorganisation des secteurs"))

    def test_changement_automatique_trace(self):
        b = Beneficiaire.objects.create(code_interne="T-NEW", civilite="M.", nom="NOUVEAU", prenom="Paul",
                                        date_naissance=date(1980, 1, 1), adresse="x", code_postal="13813",
                                        ville="Adminville", mds=self.mds)
        regles.changer(b, self.autre, None, "1er rendez-vous reçu")
        h = HistoriqueReferent.objects.get(beneficiaire=b)
        self.assertEqual((h.nouveau, h.par), (self.autre, None))


class PasserellesTests(_Base):
    def setUp(self):
        super().setUp()
        self.exclusif()

    def test_rdv_social_en_ligne_chez_un_autre_agent(self):
        from connecteurs.rdvsp_synchro import _verifier_referent
        c = self.creneau(self.autre)
        _verifier_referent(self.benef, self.autre, self.jour, c)
        d = DemandeCadre.objects.get()
        self.assertEqual((d.origine, d.creneau), (DemandeCadre.RDV_SOCIAL, c))
        _verifier_referent(self.benef, self.ref, self.jour, self.creneau(self.ref, 11))   # chez le référent : rien
        self.assertEqual(DemandeCadre.objects.count(), 1)

    def test_rdv_insertion_referent_absent(self):
        from datetime import datetime

        from django.utils import timezone

        from connecteurs.models import ParticipationRdvInsertion
        from connecteurs.rdv_insertion import inscrire_agenda
        AbsenceReferent.objects.create(agent=self.ref, debut=date.today(), declaree_par=self.cadre)
        ligne = ParticipationRdvInsertion.objects.create(
            participation_id=1, rdv_id=1, beneficiaire=self.benef, categorie_nom="RSA orientation",
            debut=timezone.make_aware(datetime.combine(self.jour, time(9))), duree_minutes=30)
        c = inscrire_agenda(ligne)
        self.assertIsNone(c.agent)
        d = DemandeCadre.objects.get()
        self.assertEqual((d.origine, d.creneau), (DemandeCadre.RDV_INSERTION, c))
        self.client.force_login(self.cadre)
        self.client.post(reverse("planning:referent_decider", args=[d.pk]), {"action": "designer", "agent": self.autre.pk})
        c.refresh_from_db()
        d.refresh_from_db()
        self.assertEqual((c.agent, d.statut), (self.autre, DemandeCadre.CLOSE))
