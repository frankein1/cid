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

# core/tests_missions.py
"""Missions confiées agent par agent : droits, fiche de l'agent, défaut des cadres, reprise d'un serveur installé."""
from importlib import import_module
from io import StringIO

from django.apps import apps
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from adultevul.forms import CelluleForm
from beneficiaire.models import Beneficiaire
from core.missions import DEFINITIONS, MISSIONS
from core.models import Capacite, Profil, User
from mds.models import MDS, UserMDSProfile
from protection_enfance.forms.f_mesure import MesureForm
from protection_enfance.models import MesureProtection

migration = import_module("core.migrations.0014_missions")


class MissionsTest(TestCase):
    def setUp(self):
        call_command("init_profils", stdout=StringIO())
        self.mds = MDS.objects.create(code_mds="MI1", nom="MDS MI1", adresse="1 rue A", code_postal="13815",
                                      ville="Bourg-Littoral")
        self.cadre = self.agent("hugo", "MDS_RESPONSABLE")
        self.ts = self.agent("clara", "MDS_AGENTS_SOCIAUX")
        self.enfant = Beneficiaire.objects.create(
            code_interne="MI-1", civilite="M.", nom="ESSAI", prenom="Adam", date_naissance=timezone.localdate().replace(
                year=timezone.localdate().year - 8, day=1), adresse="3 rue C", code_postal="13815",
            ville="Bourg-Littoral", mds=self.mds)

    def agent(self, login, *profils):
        u = User.objects.create_user(login, password="x", matricule=login.upper(), first_name=login.title())
        u.profils.add(*Profil.objects.filter(code__in=profils))
        UserMDSProfile.objects.create(user=u, mds=self.mds, actif=True, principale=True)
        return u

    def codes(self, user):
        return {p.code for p in User.objects.get(pk=user.pk).profils.all()}

    def confier(self, user, *codes):
        user.profils.add(*Profil.objects.filter(code__in=codes))

    def formulaire(self, type_mesure, referent):
        j = timezone.localdate()
        return MesureForm({"code_enfant": "MI-1", "type_mesure": type_mesure, "mds": self.mds.pk, "referent": referent.pk,
                           "date_decision": j, "date_debut": j}, user=self.cadre)

    def test_le_profil_social_ne_donne_aucune_mission(self):
        for capacite in ("ip_evaluer", "ase_referent", "ase_aed", "av_evaluer"):
            self.assertFalse(self.ts.a_la_capacite(capacite), capacite)
        self.confier(self.ts, "MISSION_IP")
        self.assertTrue(self.ts.a_la_capacite("ip_evaluer"))
        self.assertFalse(self.ts.a_la_capacite("ase_aed"))

    def test_referent_selon_la_nature_de_la_mesure(self):
        self.confier(self.ts, "MISSION_AED")
        self.assertNotIn("referent", self.formulaire("AED", self.ts).errors)
        self.assertIn("referent", self.formulaire("AEMO", self.ts).errors)
        pmi = self.agent("ines", "MDS_PMI_INFANTILE")
        self.assertNotIn("referent", self.formulaire("AEMO", pmi).errors)

    def test_cellule_ne_propose_que_les_agents_habilites(self):
        self.confier(self.ts, "MISSION_AV")
        self.agent("sarah", "MDS_AGENTS_SOCIAUX")
        self.assertEqual(set(CelluleForm(mds=self.mds).fields["referents"].queryset), {self.ts, self.cadre})

    def test_cadre_pilote_par_defaut_et_retrait(self):
        self.assertIn("MISSION_AV_PILOTE", self.codes(self.cadre))
        self.cadre.profils.remove(Profil.objects.get(code="MISSION_AV_PILOTE"))
        self.confier(self.cadre, "MDS_RESPONSABLE")            # profil déjà présent : rien n'est redonné
        self.assertNotIn("MISSION_AV_PILOTE", self.codes(self.cadre))

    def test_fiche_de_l_agent(self):
        """Le cadre coche les missions ; le métier reste affiché comme métier."""
        self.client.force_login(self.cadre)
        url = reverse("mds:modifier_profil_utilisateur", args=[self.mds.pk, self.ts.pk])
        self.assertContains(self.client.get(url), "Suivre les aides éducatives à domicile")
        social = Profil.objects.get(code="MDS_AGENTS_SOCIAUX")
        envoi = {"date_debut": "2026-01-01", "actif": "on", "principale": "on", "profil_core": social.pk}
        missions = Profil.objects.filter(code__in=["MISSION_IP", "MISSION_AED"])
        self.client.post(url, {**envoi, "missions": [p.pk for p in missions]})
        self.assertEqual(self.codes(self.ts), {"MDS_AGENTS_SOCIAUX", "MISSION_IP", "MISSION_AED"})
        self.assertEqual(User.objects.get(pk=self.ts.pk).profil_metier, social)
        self.client.post(url, envoi)
        self.assertEqual(self.codes(self.ts), {"MDS_AGENTS_SOCIAUX"})

    def test_reprise_d_un_serveur_installe(self):
        social = Profil.objects.get(code="MDS_AGENTS_SOCIAUX")
        social.capacites.add(*Capacite.objects.filter(code__in=["ip_evaluer", "ase_referent"]))
        for code, ancien in migration.ANCIENS.items():
            Profil.objects.filter(code=code).update(code=ancien)
        Profil.objects.filter(code__startswith="MISSION_").delete()
        Capacite.objects.filter(code__in=[c for c, _ in migration.CAPACITES]).delete()
        self.cadre.profils.set([Profil.objects.get(code="MDS_RESPONSABLE")])
        evaluateur = self.agent("lola", "AV_EVALUATEUR")
        autre = self.agent("nora", "MDS_AGENTS_SOCIAUX")
        MesureProtection.objects.create(enfant=self.enfant, type_mesure="AEMO", statut="EN_COURS", mds=self.mds,
                                        referent=self.ts)
        for _ in range(2):                                     # rejouable
            migration.installer(apps, None)
        self.assertEqual(self.codes(self.ts), {"MDS_AGENTS_SOCIAUX", "MISSION_IP", "MISSION_AV", "MISSION_AEMO"})
        self.assertEqual(self.codes(autre), {"MDS_AGENTS_SOCIAUX", "MISSION_IP", "MISSION_AV"})
        self.assertEqual(self.codes(evaluateur), {"MISSION_AV"})
        self.assertEqual(self.codes(self.cadre), {"MDS_RESPONSABLE", "MISSION_AV_PILOTE"})
        self.assertFalse(social.capacites.filter(code__in=["ip_evaluer", "ase_referent"]).exists())

    def test_reglages_du_departement_gardes(self):
        """Une mission renommée ou désactivée le reste quand init_profils est relancé, et n'est plus donnée d'office."""
        Profil.objects.filter(code="MISSION_AV_PILOTE").update(nom="Référent majeurs", actif=False)
        call_command("init_profils", stdout=StringIO())
        p = Profil.objects.get(code="MISSION_AV_PILOTE")
        self.assertEqual((p.nom, p.actif), ("Référent majeurs", False))
        self.assertNotIn("MISSION_AV_PILOTE", self.codes(self.agent("nadia", "MDS_RESPONSABLE")))

    def test_liste_coherente(self):
        """Colonnes propres pour le CSV ; la migration et init_profils créent les mêmes missions."""
        self.assertTrue(all(c == c.lower() and c.isascii() and " " not in c for c, _, _ in MISSIONS))
        self.assertEqual([(code, libelle, caps) for _, code, libelle, caps in DEFINITIONS], migration.MISSIONS)
        for _, code, _, caps in DEFINITIONS:
            self.assertEqual(set(Profil.objects.get(code=code).capacites.values_list("code", flat=True)), set(caps))
