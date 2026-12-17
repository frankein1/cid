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


# logement/tests_reglement_fsl.py
"""Règlement du FSL paramétrable : sans règlement rien ne change ; avec un règlement, ses listes et ses repères.
Données fictives (barèmes inspirés de règlements publics, montants arrondis)."""

from datetime import date
from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.test import Client, TestCase
from django.utils import timezone

from beneficiaire.models import Beneficiaire
from core.models import Profil, User
from logement.models import AideFSL, DemandeFSL, GestionnaireFSL, ReglementFSL
from logement.services import circuit, fsl, fsl_reglement
from mds.models import MDS, UserMDSProfile


class _Base(TestCase):
    def setUp(self):
        for cmd in ("init_capacites", "init_profils"):
            call_command(cmd, stdout=StringIO())
        self.mds = MDS.objects.create(code_mds="EX9", nom="MDS ESSAI", adresse="1 rue A", code_postal="13813",
                                      ville="Adminville")
        self.ts = User.objects.create_user("amina", password="x", matricule="AMINA", first_name="Amina",
                                           last_name="ESSAI")
        self.ts.profils.add(Profil.objects.get(code="MDS_AGENTS_SOCIAUX"))
        UserMDSProfile.objects.create(user=self.ts, mds=self.mds, actif=True, principale=True)
        self.b = Beneficiaire.objects.create(code_interne="EX-9", civilite="MME", nom="ESSAI", prenom="Clara",
                                             date_naissance=date(1990, 1, 1), adresse="3 rue C",
                                             code_postal="13813", ville="Adminville", mds=self.mds)
        self.g = GestionnaireFSL.objects.create(nom="Métropole d'essai – FSL", par_defaut=True)

    def demande(self, type_aide="ACCES", **donnees):
        base = {"composition": [{"role": "DEMANDEUR", "nom": "ESSAI", "prenom": "Clara", "date_naissance": "01/01/1990"},
                                {"role": "ENFANT", "nom": "ESSAI", "prenom": "Iris", "date_naissance": "01/01/2018"}],
                "ressources": {"rsa": {"demandeur": "900"}, "prestations_familiales": {"demandeur": "300"}},
                "logement_nouveau": {"loyer": "450", "charges": "50", "al_previsionnel": "250", "typologie": "T2"}}
        base.update(donnees)
        return DemandeFSL.objects.create(beneficiaire=self.b, mds=self.mds, gestionnaire=self.g, type_aide=type_aide,
                                         donnees=base)

    def reglement(self, **champs):
        valeurs = {"gestionnaire": self.g, "date_effet": date(2025, 1, 1), "nom_fonds": "FUL"}
        valeurs.update(champs)
        return ReglementFSL.objects.create(**valeurs)


class SansReglementTests(_Base):
    def test_listes_d_origine(self):
        d = self.demande()
        reg = fsl_reglement.reglement(d)
        self.assertIsNone(reg)
        self.assertEqual(fsl_reglement.rubriques_acces(reg), fsl.PROPOSITION)
        self.assertEqual(fsl_reglement.garanties(reg), fsl.GARANTIES)
        self.assertEqual(fsl_reglement.pieces(reg, "MAINTIEN"), fsl.PIECES_MAINTIEN)
        self.assertEqual(fsl_reglement.seuil_administratif(reg), Decimal(500))
        self.assertEqual(fsl_reglement.reperes(d), [])

    def test_concordat_d_origine_un_tiers(self):
        d = self.demande("MAINTIEN", variante="CONCORDAT", montant_dette="900", remise_dette="OUI",
                         montant_remise="200", bailleur_type="SOCIAL")
        self.assertTrue(any("inférieure au tiers" in a for a in fsl.alertes(d)))


class AvecReglementTests(_Base):
    def test_version_en_vigueur_a_la_date_de_la_demande(self):
        self.reglement(date_effet=date(2024, 1, 1), version="ancienne")
        recente = self.reglement(date_effet=date(2025, 6, 1), version="récente")
        self.reglement(date_effet=timezone.localdate().replace(year=timezone.localdate().year + 1), version="future")
        self.assertEqual(fsl_reglement.reglement(self.demande()), recente)

    def test_catalogue_garanties_equipements_pieces(self):
        reg = self.reglement(garanties="12 mois sur 24\n36 mois (parc privé)", equipements="Réfrigérateur | 250",
                             pieces_maintien="bail | Bail signé\nreleve | Relevé de compte locataire")
        AideFSL.objects.create(reglement=reg, code="depot_garantie", libelle="Dépôt de garantie", ordre=1)
        AideFSL.objects.create(reglement=reg, code="demenagement", libelle="Déménagement", ordre=2)
        self.assertEqual(fsl_reglement.rubriques_acces(reg), [("depot_garantie", "Dépôt de garantie"),
                                                              ("demenagement", "Déménagement")])
        self.assertEqual([l for _, l in fsl_reglement.garanties(reg)][1:], ["12 mois sur 24", "36 mois (parc privé)"])
        self.assertEqual(fsl_reglement.equipements(reg), [("refrigerateur", "Réfrigérateur", Decimal(250))])
        self.assertEqual([c for c, _, _ in fsl_reglement.pieces(reg, "MAINTIEN")], ["bail", "releve"])

    def test_plafond_par_nombre_de_personnes(self):
        self.reglement(methode_ressources="TABLEAU", bareme_ressources={"1": 1100, "2": 1150, "supp": 200})
        reperes = fsl_reglement.reperes(self.demande())
        r = next(r for r in reperes if r["libelle"] == "Ressources")
        self.assertEqual(r["etat"], "alerte")         # 1 200 € pour 2 personnes > 1 150 €
        self.assertIn("1 150 €", r["texte"])

    def test_quotient_en_parts(self):
        self.reglement(methode_ressources="PARTS",
                       bareme_ressources={"premiere_personne": 1.2, "deuxieme_adulte": 0.3, "par_personne": 0.5,
                                          "plafond_par_part": 1060})
        r = next(r for r in fsl_reglement.reperes(self.demande()) if r["libelle"] == "Quotient")
        self.assertEqual(r["etat"], "ok")              # 1 200 / 1,7 = 706 € par part
        self.assertIn("1,7 parts", r["texte"])

    def test_unites_de_consommation_et_reste_a_vivre(self):
        self.reglement(methode_ressources="UC", bareme_ressources={"plafond_par_uc": 1000},
                       reste_a_vivre_mode="UC_JOUR", reste_a_vivre_min=Decimal(7))
        reperes = {r["libelle"]: r for r in fsl_reglement.reperes(self.demande())}
        self.assertIn("1,3 UC", reperes["Ressources par UC"]["texte"])          # adulte 1 + enfant de 8 ans 0,3
        self.assertEqual(reperes["Reste à vivre"]["etat"], "ok")                # (1200 − 250) / 30 / 1,3 ≈ 24 €

    def test_taux_d_effort_selon_chauffage(self):
        self.reglement(taux_effort_avec_charges=False, taux_effort_max=Decimal(15),
                       taux_effort_max_chauffage_inclus=Decimal(40))
        d = self.demande()
        self.assertEqual(next(r for r in fsl_reglement.reperes(d) if r["libelle"] == "Taux d'effort")["etat"],
                         "alerte")                                               # (450 − 250) / 1200 = 16,7 %
        d.donnees["logement_nouveau"]["chauffage_collectif"] = "OUI"
        self.assertEqual(next(r for r in fsl_reglement.reperes(d) if r["libelle"] == "Taux d'effort")["etat"], "ok")

    def test_plafonds_des_aides_et_repartition(self):
        reg = self.reglement()
        AideFSL.objects.create(reglement=reg, code="depot", libelle="Dépôt de garantie", plafond_mode="MOIS_LOYER",
                               plafond_mois=1, forme="PRET")
        AideFSL.objects.create(reglement=reg, code="assurance", libelle="Assurance", plafond_mode="TYPOLOGIE",
                               plafond_table={"T1": 70, "T2": 85}, forme="SUBVENTION")
        AideFSL.objects.create(reglement=reg, code="premier_loyer", libelle="1er loyer", forme="MIXTE",
                               part_subvention_pct=50)
        d = self.demande(proposition={"depot": "500", "assurance": "80", "premier_loyer": "200"})
        alertes = fsl.alertes(d)
        self.assertTrue(any("Dépôt de garantie" in a and "maximum 450 €" in a for a in alertes))
        self.assertFalse(any(a.startswith("Assurance") and "maximum de" in a for a in alertes))
        self.assertEqual(fsl_reglement.repartition(d), (Decimal(600), Decimal(180)))

    def test_frequence_sur_l_historique(self):
        reg = self.reglement()
        AideFSL.objects.create(reglement=reg, type_aide="ENERGIE", code="energie", libelle="Énergie",
                               plafond_mode="MONTANT", plafond_montant=500, delai_entre_mois=12)
        ancienne = self.demande("ENERGIE", dette_electricite="300")
        ancienne.statut, ancienne.date_decision = DemandeFSL.ACCORDEE, timezone.localdate()
        ancienne.montant_accorde_subvention = Decimal(300)
        ancienne.save()
        d = self.demande("ENERGIE", dette_electricite="200")
        self.assertTrue(any("tous les 12 mois" in a for a in fsl.alertes(d)))

    def test_instruction_administrative_absente_du_reglement(self):
        self.reglement()
        d = self.demande("EAU", montant_facture="120", distributeur="Eau d'essai")
        d.instruction_administrative = True
        d.statut = DemandeFSL.VALIDEE
        self.assertTrue(any("ne la prévoit pas" in a for a in fsl.alertes(d)))
        with self.assertRaises(circuit.CircuitError):
            circuit.envoyer(d, self.ts)

    def test_ecran_detail_affiche_les_reperes(self):
        self.reglement(methode_ressources="TABLEAU", bareme_ressources={"1": 1100, "2": 1500})
        d = self.demande()
        c = Client(HTTP_HOST="localhost")
        c.force_login(self.ts)
        r = c.get(f"/logement/fsl/{d.pk}/")
        self.assertContains(r, "Repères du règlement")
        self.assertContains(r, "FUL – accès au logement")
        r = c.get(f"/logement/fsl/{d.pk}/modifier/")
        self.assertEqual(r.status_code, 200)
