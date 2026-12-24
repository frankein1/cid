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

# AidFi/tests_plafonds_aides.py
"""Plafonds et fréquence des aides financières : rien sans règle saisie, repères et avertissements sinon.
Données fictives."""
from datetime import date, timedelta
from decimal import Decimal
from io import StringIO

from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from AidFi.models.m_afase import DecisionAFASE, DemandeAFASE
from AidFi.models.m_cap import DemandeCAP
from AidFi.models.m_generique import TypeAide
from AidFi.models.m_referentiel import ParametresAides, PlafondAide, ReferentielMotifAFASE
from AidFi.models.m_regie import DemandeRegie
from AidFi.models.m_secours import DemandeSecoursAdulte
from AidFi.services import plafonds_aides
from beneficiaire.models import Beneficiaire
from core.models import Profil, User
from mds.models import MDS, UserMDSProfile


class _Base(TestCase):
    def setUp(self):
        self.mds = MDS.objects.create(code_mds="EX8", nom="MDS ESSAI", adresse="1 rue A", code_postal="13813",
                                      ville="Adminville")
        self.agent = User.objects.create_user("amina", password="x", matricule="AMINA")
        self.b = self.usager("EX-8", "Clara")
        self.cantine, _ = ReferentielMotifAFASE.objects.get_or_create(code="5", defaults={"libelle": "Frais de cantine"})

    def usager(self, code, prenom):
        return Beneficiaire.objects.create(code_interne=code, civilite="MME", nom="ESSAI", prenom=prenom,
                                           date_naissance=date(1990, 1, 1), adresse="3 rue C", code_postal="13813",
                                           ville="Adminville", mds=self.mds)

    def demande(self, modele, code, montant, il_y_a=None, beneficiaire=None, **champs):
        """Demande déposée, ou accordée il y a N jours."""
        b = beneficiaire or self.b
        type_aide, _ = TypeAide.objects.get_or_create(code=code, defaults={"nom": code})
        if il_y_a is not None:
            champs.update(montant_accorde=montant, date_decision=timezone.now() - timedelta(days=il_y_a))
        champs.setdefault("cree_par", self.agent)
        champs.setdefault("statut", "DEPOSEE" if il_y_a is None else "ACCORDEE")
        return modele.objects.create(beneficiaire=b, demandeur=b, type_aide=type_aide, montant_sollicite=montant,
                                     **champs)

    def afase(self, montant, duree=1, motif="5", il_y_a=None, type_decision="ACCORD", **champs):
        d = self.demande(DemandeAFASE, "AFASE", montant, duree_demande=duree, motif_envisage=motif,
                         statut="DEPOSEE" if il_y_a is None else "ACCORDEE", **champs)
        if il_y_a is not None:
            DecisionAFASE.objects.create(demande=d, type_decision=type_decision, code_decision=motif,
                                         montant_accorde=montant, duree_accordee=duree,
                                         date_decision=timezone.now() - timedelta(days=il_y_a))
        return d


class ReperesTests(_Base):
    def test_sans_regle_rien_ne_s_affiche(self):
        self.assertEqual(plafonds_aides.reperes(self.afase(5000)), [])

    def test_regle_inactive_ignoree(self):
        PlafondAide.objects.create(aide="AFASE", plafond_montant=10, actif=False)
        self.assertEqual(plafonds_aides.reperes(self.afase(50)), [])

    def test_afase_maximum_compte_montant_par_duree(self):
        PlafondAide.objects.create(aide="AFASE", plafond_montant=300)
        self.assertEqual(plafonds_aides.reperes(self.afase(100, duree=3))[0]["etat"], "ok")
        r = plafonds_aides.reperes(self.afase(100, duree=4))[0]
        self.assertEqual((r["libelle"], r["etat"]), ("AFASE", "alerte"))
        self.assertIn("400 € · maximum 300 €", r["texte"])

    def test_afase_cumul_glissant(self):
        PlafondAide.objects.create(aide="AFASE", cumul_max=500, cumul_periode_mois=12)
        self.afase(100, duree=3, il_y_a=60)
        self.afase(400, il_y_a=500)                                    # hors période
        self.afase(400, il_y_a=30, type_decision="REFUS")              # refusée
        r = plafonds_aides.reperes(self.afase(150))[0]
        self.assertEqual(r["etat"], "ok")
        self.assertIn("reste 200 € sur 12 mois", r["texte"])
        self.assertEqual(plafonds_aides.reperes(self.afase(250))[0]["etat"], "alerte")

    def test_regle_propre_a_un_motif(self):
        PlafondAide.objects.create(aide="AFASE", motif=self.cantine, delai_entre_mois=6)
        self.afase(80, motif="12", il_y_a=30)                          # autre motif : ne compte pas
        self.assertEqual(plafonds_aides.reperes(self.afase(50, motif="12")), [])
        self.assertEqual(plafonds_aides.reperes(self.afase(50))[0]["etat"], "ok")
        self.afase(80, il_y_a=30)
        r = plafonds_aides.reperes(self.afase(50))[0]
        self.assertEqual((r["libelle"], r["etat"]), (self.cantine.libelle, "alerte"))
        self.assertIn("tous les 6 mois", r["texte"])

    def test_regie_historique_du_seul_usager(self):
        PlafondAide.objects.create(aide="REGIE", delai_entre_mois=3)
        self.demande(DemandeRegie, "REGIE", 60, il_y_a=20, beneficiaire=self.usager("EX-9", "Nadia"))
        d = self.demande(DemandeRegie, "REGIE", 40)
        self.assertEqual(plafonds_aides.reperes(d)[0]["etat"], "ok")
        self.demande(DemandeRegie, "REGIE", 60, il_y_a=20, statut="CLOTUREE")
        self.assertEqual(plafonds_aides.reperes(d)[0]["etat"], "alerte")

    def test_secours_et_cap(self):
        PlafondAide.objects.create(aide="SECOURS_ADULTES", plafond_montant=46)
        PlafondAide.objects.create(aide="CAP", plafond_montant=30)
        self.assertEqual(plafonds_aides.reperes(self.demande(DemandeSecoursAdulte, "SECOURS_ADULTES", 50))[0]["etat"],
                         "alerte")
        self.assertEqual(plafonds_aides.reperes(self.demande(DemandeCAP, "CAP", 30))[0]["etat"], "ok")

    def test_ancien_dossier_relu_sans_les_aides_suivantes(self):
        PlafondAide.objects.create(aide="REGIE", cumul_max=100, cumul_periode_mois=12)
        ancienne = self.demande(DemandeRegie, "REGIE", 60, il_y_a=90)
        self.demande(DemandeRegie, "REGIE", 60, il_y_a=10)
        self.assertEqual(plafonds_aides.reperes(ancienne)[0]["etat"], "ok")

    def test_refusee_sans_repere(self):
        PlafondAide.objects.create(aide="REGIE", plafond_montant=10)
        self.assertEqual(plafonds_aides.reperes(self.demande(DemandeRegie, "REGIE", 60, statut="REFUSEE")), [])


class SaisieTests(_Base):
    def test_regles_incoherentes_refusees(self):
        for champs in ({"aide": "AFASE"}, {"aide": "AFASE", "cumul_max": Decimal(500)},
                       {"aide": "AFASE", "cumul_periode_mois": 12},
                       {"aide": "REGIE", "motif": self.cantine, "plafond_montant": Decimal(10)}):
            with self.subTest(champs), self.assertRaises(ValidationError):
                PlafondAide(**champs).full_clean()
        PlafondAide(aide="AFASE", motif=self.cantine, cumul_max=Decimal(500), cumul_periode_mois=12).full_clean()


class EcransTests(_Base):
    def setUp(self):
        super().setUp()
        for cmd in ("init_capacites", "init_profils"):
            call_command(cmd, stdout=StringIO())
        self.cadre = User.objects.create_user("cadre", password="x", matricule="CADRE", first_name="Nora",
                                              last_name="ESSAI")
        self.cadre.profils.add(Profil.objects.get(code="MDS_CADRES"))
        UserMDSProfile.objects.create(user=self.cadre, mds=self.mds, actif=True, principale=True)
        self.client.force_login(self.cadre)

    def accorder(self, nom, demande, montant, **donnees):
        r = self.client.post(reverse(f"AidFi:{nom}", args=[demande.pk]),
                             {"decision": "ACCORD", "montant_accorde": montant, **donnees})
        self.assertEqual(r.status_code, 302)
        demande.refresh_from_db()
        messages = [str(m) for m in get_messages(r.wsgi_request)]
        self.client.get(r.url)                                         # la page suivante affiche et vide les messages
        return messages

    def test_encart_sur_chaque_page(self):
        demandes = {"afase_detail": self.afase(50), "afase_decision": self.afase(50),
                    "regie_detail": self.demande(DemandeRegie, "REGIE", 50),
                    "secours_detail": self.demande(DemandeSecoursAdulte, "SECOURS_ADULTES", 50),
                    "cap_detail": self.demande(DemandeCAP, "CAP", 50)}
        for present in (False, True):
            if present:
                for code, _ in PlafondAide.AIDES:
                    PlafondAide.objects.create(aide=code, plafond_montant=40)
            for nom, d in demandes.items():
                with self.subTest(nom, regle=present):
                    page = self.client.get(reverse(f"AidFi:{nom}", args=[d.pk]))
                    self.assertEqual(page.status_code, 200)
                    self.assertEqual("Repères du règlement" in page.content.decode(), present)

    def test_depassement_signale_mais_jamais_bloque(self):
        for code, _ in PlafondAide.AIDES:
            PlafondAide.objects.create(aide=code, plafond_montant=40)
        ParametresAides.objects.create(cap_plafond_fois_1=90, cap_plafond_annee_1=360)
        for nom, modele, code in (("regie_decision", DemandeRegie, "REGIE"),
                                  ("secours_decision", DemandeSecoursAdulte, "SECOURS_ADULTES"),
                                  ("cap_decision", DemandeCAP, "CAP")):
            for montant, prevenu in ((50, True), (40, False)):
                with self.subTest(nom, montant=montant):
                    d = self.demande(modele, code, 50)
                    messages = self.accorder(nom, d, montant)
                    self.assertEqual(d.montant_accorde, montant)
                    self.assertEqual(any("Hors des repères" in m for m in messages), prevenu)

    def test_afase_montant_accorde_controle(self):
        PlafondAide.objects.create(aide="AFASE", plafond_montant=100)
        d = self.afase(50)
        messages = self.accorder("afase_decision", d, 60, type_decision="ACCORD", code_decision="5", duree_accordee=2,
                                 motivation="Cantine du trimestre", action="DECIDER")
        self.assertEqual(d.statut, "ACCORDEE")
        self.assertTrue(any("120 € · maximum 100 €" in m for m in messages), messages)
