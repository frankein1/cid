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

# core/tests_services_locaux.py
"""Services et prestataires locaux : plateforme de la relation usager et accueils mère-enfants, réglés par chaque
territoire. Données fictives."""
from importlib import import_module

from django.apps import apps
from django.test import TestCase
from django.utils import timezone

from beneficiaire.models import Beneficiaire
from core.models import ServiceLocal, User
from logement.models import DossierHebergement, FicheHebergement as F
from logement.services import hebergement as H
from mds.models import MDS
from ru.forms import DemandeRUForm
from ru.models import DemandeRelationUsager as D


class PlateformeRelationUsagerTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("admin_sl", password="x", matricule="ADSL")
        self.mds = MDS.objects.create(code_mds="SL1", nom="MDS ESSAI", adresse="1 rue A", code_postal="13813",
                                      ville="Adminville")

    def service(self, nom, **champs):
        return ServiceLocal.objects.create(usage=ServiceLocal.PLATEFORME, nom=nom, **champs)

    def donnees(self, canal):
        return {"canal": canal, "priorite": "ORDINAIRE", "circuit": "SAS", "date_reception": timezone.localdate(),
                "nom_usager": "BOYER", "objet": "Essai", "resume_demande": "Demande fictive"}

    def choix(self, **kw):
        return dict(DemandeRUForm(user=self.admin, **kw).fields["canal"].choices)

    def test_libelle_general_sans_service_saisi(self):
        self.assertEqual(self.choix()["PLATEFORME"], "Plateforme d'accueil ou d'écoute")
        form = DemandeRUForm(self.donnees("PLATEFORME"), user=self.admin)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().get_canal_display(), "Plateforme d'accueil ou d'écoute")

    def test_chaque_service_est_propose_par_son_nom(self):
        a, b = self.service("Allô Territoire"), self.service("Info Métropole")
        ferme = self.service("Ancienne ligne", actif=False)
        choix = self.choix()
        self.assertEqual([choix[f"PLATEFORME:{s.pk}"] for s in (a, b)], ["Allô Territoire", "Info Métropole"])
        self.assertNotIn("PLATEFORME", choix)
        self.assertNotIn(f"PLATEFORME:{ferme.pk}", choix)

    def test_enregistrer_puis_changer_de_canal(self):
        s = self.service("Allô Territoire")
        self.client.force_login(self.admin)
        self.client.post("/ru/creer/", self.donnees(f"PLATEFORME:{s.pk}"))
        demande = D.objects.get()
        self.assertEqual((demande.canal, demande.plateforme), ("PLATEFORME", s))
        self.assertContains(self.client.get(f"/ru/{demande.pk}/"), "Allô Territoire")
        form = DemandeRUForm(self.donnees("COURRIER"), user=self.admin, instance=demande)
        self.assertTrue(form.is_valid(), form.errors)
        demande = form.save()
        self.assertEqual((demande.canal, demande.plateforme), ("COURRIER", None))

    def test_service_desactive_reste_sur_la_demande(self):
        s = self.service("Allô Territoire")
        form = DemandeRUForm(self.donnees(f"PLATEFORME:{s.pk}"), user=self.admin)
        self.assertTrue(form.is_valid(), form.errors)
        demande = form.save()
        ServiceLocal.objects.update(actif=False)
        demande = D.objects.get(pk=demande.pk)
        form = DemandeRUForm(user=self.admin, instance=demande)
        self.assertEqual(form["canal"].value(), f"PLATEFORME:{s.pk}")
        self.assertIn(f"PLATEFORME:{s.pk}", dict(form.fields["canal"].choices))

    def test_valeur_inconnue_refusee(self):
        self.assertIn("canal", DemandeRUForm(self.donnees("PLATEFORME:999"), user=self.admin).errors)

    def test_reprise_des_anciennes_demandes(self):
        migration = import_module("ru.migrations.0006_reprise_plateforme")
        migration.reprendre(apps, None)
        self.assertFalse(ServiceLocal.objects.exists())         # nouvelle installation : aucun nom local créé
        d = D.objects.create(canal=migration.ANCIEN_CODE, circuit="SAS", nom_usager="BOYER", objet="x",
                             resume_demande="x")
        migration.reprendre(apps, None)
        d.refresh_from_db()
        self.assertEqual(d.canal, "PLATEFORME")
        self.assertEqual(d.get_canal_display(), migration.ANCIEN_NOM)


class AccueilMereEnfantTests(TestCase):
    def libelles(self, type_fiche=F.SAS):
        return [c["label"] for _, cs in H.sections_de(type_fiche) for c in cs if c["cle"] == "mecs"]

    def test_libelle_general_sans_service_saisi(self):
        for type_fiche in (F.SAS, F.ETAT, F.RENOUVELLEMENT):
            self.assertEqual(self.libelles(type_fiche), ["Accueil mère-enfants sollicité (MECS, foyer)"])
        self.assertIn("(MECS, foyer)", H._rappel("MECS")["texte"])

    def test_noms_du_territoire(self):
        for nom in ("Foyer des Lilas", "Maison Horizon"):
            ServiceLocal.objects.create(usage=ServiceLocal.MERE_ENFANT, nom=nom)
        ServiceLocal.objects.create(usage=ServiceLocal.PLATEFORME, nom="Allô Territoire")
        self.assertEqual(self.libelles(), ["Accueil mère-enfants sollicité (Foyer des Lilas ou Maison Horizon)"])
        self.assertIn("(Foyer des Lilas ou Maison Horizon)", H._rappel("MECS")["texte"])

    def test_reprise_seulement_si_une_fiche_a_repondu(self):
        reprendre = import_module("logement.migrations.0023_reprise_accueil_mere_enfant").reprendre
        mds = MDS.objects.create(code_mds="SL2", nom="MDS ESSAI", adresse="1 rue A", code_postal="13813",
                                 ville="Adminville")
        b = Beneficiaire.objects.create(civilite="MME", nom="BOYER", prenom="Lina", date_naissance="1990-01-01",
                                        adresse="x", code_postal="13813", ville="Adminville", mds=mds)
        f = F.objects.create(dossier=DossierHebergement.objects.create(beneficiaire=b, mds=mds))
        reprendre(apps, None)
        self.assertFalse(ServiceLocal.objects.exists())
        f.donnees = {"mecs": "oui"}
        f.save()
        reprendre(apps, None)
        self.assertEqual(ServiceLocal.objects.get().usage, ServiceLocal.MERE_ENFANT)
