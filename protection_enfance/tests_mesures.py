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

# protection_enfance/tests_mesures.py
"""Mesures de protection : durées et échéances (avant et après la loi de 2026), ouverture depuis une IP, accès,
renouvellement, lieux d'accueil. Données fictives."""
from datetime import date, timedelta
from io import StringIO
from unittest import mock

from dateutil.relativedelta import relativedelta
from django.core.management import call_command
from django.test import Client, TestCase
from django.utils import timezone

from beneficiaire.models import Beneficiaire
from core.identite import oublier_identite
from core.models import IdentiteDepartement, Profil, User
from mds.models import MDS, UserMDSProfile
from messagerie.models import Message
from protection_enfance import normes
from protection_enfance.models import (EnfantIP, InformationPreoccupante, LieuAccueil, MesureProtection,
                                       ParametresEnfance, SuiviMesure)
from protection_enfance.services import mesures as services
from protection_enfance.services.mesures import MesureError

URL = "/protection-enfance/mesures/"


class Base(TestCase):
    def setUp(self):
        for cmd in ("init_capacites", "init_profils"):
            call_command(cmd, stdout=StringIO())
        self.j = timezone.localdate()
        self.mds = self.site("TI1")
        self.autre_mds = self.site("TI2")
        self.referente = self.agent("clara", "MDS_AGENTS_SOCIAUX", self.mds)
        self.collegue = self.agent("sarah", "MDS_AGENTS_SOCIAUX", self.mds)
        self.cadre = self.agent("hugo", "MDS_RESPONSABLE", self.mds)
        self.cadre_ailleurs = self.agent("nora", "MDS_RESPONSABLE", self.autre_mds)
        self.inspecteur = self.agent("paul", "PIEF")
        self.bebe = self.usager("TI-1", "Zoé", self.j - relativedelta(years=2, months=6))
        self.grand = self.usager("TI-2", "Adam", self.j - relativedelta(years=10))

    def site(self, code):
        return MDS.objects.create(code_mds=code, nom=f"MDS {code}", adresse="1 rue A", code_postal="13815",
                                  ville="Bourg-Littoral")

    def agent(self, login, profil, mds=None):
        u = User.objects.create_user(login, password="x", matricule=login.upper(), first_name=login.title())
        u.profils.add(Profil.objects.get(code=profil))
        if profil == "MDS_AGENTS_SOCIAUX":
            u.profils.add(*Profil.objects.filter(code__startswith="MISSION_").exclude(code="MISSION_AV_PILOTE"))
        if mds:
            UserMDSProfile.objects.create(user=u, mds=mds, actif=True, principale=True)
        return u

    def usager(self, code, prenom, naissance):
        return Beneficiaire.objects.create(code_interne=code, civilite="MME", nom="ESSAI", prenom=prenom,
                                           date_naissance=naissance, adresse="3 rue C", code_postal="13815",
                                           ville="Bourg-Littoral", mds=self.mds)

    def mesure(self, enfant=None, type_mesure="PLACEMENT", debut=None, mois=24, **extra):
        debut = debut or self.j - timedelta(days=10)
        champs = dict(enfant=enfant or self.grand, type_mesure=type_mesure, statut="EN_COURS", mds=self.mds,
                      date_decision=debut, date_debut=debut, date_fin_prevue=services.fin_apres(debut, mois),
                      referent=self.referente)
        champs.update(extra)
        return MesureProtection.objects.create(**champs)

    def loi(self, depuis=None):
        """Comme si la loi votée le 17/12/2026 était entrée en vigueur (il y a trente jours par défaut)."""
        essai = mock.patch.object(normes, "DATE_LOI_2026", depuis or self.j - timedelta(days=30))
        essai.start()
        self.addCleanup(essai.stop)

    def client_de(self, user):
        c = Client(HTTP_HOST="localhost")
        c.force_login(user)
        return c

    def libelles(self, m):
        return {e.libelle: e.date for e in services.echeances(m)}


class ReglesTests(Base):
    def test_duree_du_placement_selon_l_age_et_la_loi(self):
        self.assertEqual(services.duree_max_mois("PLACEMENT", self.bebe, self.j), 24)   # loi pas encore applicable
        self.loi()
        self.assertEqual(services.duree_max_mois("PLACEMENT", self.bebe, self.j), 12)
        self.assertEqual(services.duree_max_mois("PLACEMENT", self.grand, self.j), 24)
        # décision antérieure à la loi : anciennes règles
        self.assertEqual(services.duree_max_mois("PLACEMENT", self.bebe, self.j - timedelta(days=60)), 24)
        # trois ans le jour même : ce n'est plus un enfant de moins de trois ans
        trois = self.usager("TI-3", "Inès", self.j - relativedelta(years=3))
        self.assertEqual(services.duree_max_mois("PLACEMENT", trois, self.j), 24)

    def test_echeances_d_un_placement(self):
        debut = date(2026, 1, 15)
        m = self.mesure(debut=debut)
        self.assertEqual(m.date_fin_prevue, date(2028, 1, 14))
        self.assertEqual(self.libelles(m), {"Projet pour l'enfant": date(2026, 4, 15),
                                            "Rapport de situation": date(2027, 1, 15),
                                            "Fin de la mesure": date(2028, 1, 14)})
        SuiviMesure.objects.create(mesure=m, type_suivi="PPE", date=date(2026, 4, 1))
        SuiviMesure.objects.create(mesure=m, type_suivi="RAPPORT", date=date(2026, 12, 1))
        self.assertEqual(self.libelles(m), {"Rapport de situation": date(2027, 12, 1), "Fin de la mesure": date(2028, 1, 14)})

    def test_rapport_tous_les_six_mois_avant_trois_ans(self):
        """Article L. 223-5 du CASF, depuis la loi du 21 février 2022."""
        m = self.mesure(self.bebe)
        self.assertEqual(self.libelles(m)["Rapport de situation"], m.date_debut + relativedelta(months=6))

    def test_entourage_evalue_en_trois_mois_si_urgence(self):
        m = self.mesure(en_urgence=True)
        self.assertNotIn("Évaluation de l'entourage", self.libelles(m))
        self.loi()
        self.assertEqual(self.libelles(m)["Évaluation de l'entourage"], m.date_decision + relativedelta(months=3))
        SuiviMesure.objects.create(mesure=m, type_suivi="ENTOURAGE", date=self.j)
        self.assertNotIn("Évaluation de l'entourage", self.libelles(m))

    def test_niveaux_d_alerte(self):
        m = self.mesure(type_mesure="TISF", debut=self.j - timedelta(days=100), mois=6)
        niveaux = {e.libelle: e.niveau for e in services.echeances(m)}
        self.assertEqual(niveaux, {"Projet pour l'enfant": "retard", "Fin de la mesure": "ok"})

    def test_points_d_attention(self):
        self.loi()
        m = self.mesure(self.bebe, mois=24)
        texte = " ".join(services.attentions(m))
        self.assertIn("dépasse 12 mois", texte)
        self.assertIn("Aucun lieu d'accueil", texte)
        a = self.mesure(type_mesure="AED", mois=12, accord_parents="UN_SUR_DEUX")
        texte = " ".join(services.attentions(a))
        self.assertIn("peut s'opposer", texte)
        self.assertIn("qui y vivent", texte)
        a.date_information_parent = self.j
        with mock.patch.object(normes, "DATE_LOI_2026", None):       # aide à domicile : un parent suffit déjà
            self.assertNotIn("un seul des deux parents", " ".join(services.attentions(a)))
            a.type_mesure = "ACCUEIL_PROVISOIRE"
            self.assertIn("un seul des deux parents", " ".join(services.attentions(a)))
            a.type_mesure = "AED"
        self.assertNotIn("peut s'opposer", " ".join(services.attentions(a)))
        ado = self.usager("TI-4", "Lou", self.j - relativedelta(years=17))
        self.assertIn("sera majeur", " ".join(services.attentions(self.mesure(ado, "AEMO"))))

    def test_accueil_hors_du_departement(self):
        IdentiteDepartement.objects.update_or_create(pk=1, defaults={"code": "13"})
        oublier_identite()
        self.addCleanup(oublier_identite)
        self.loi()
        m = self.mesure()
        LieuAccueil.objects.create(mesure=m, type_lieu="TIERS", designation="Tante (fictif)", code_postal="13814",
                                   date_debut=m.date_debut)
        self.assertEqual(services.attentions(m), [])
        a = services.ajouter_accueil(m, self.referente, LieuAccueil(
            type_lieu="MECS", designation="Maison Exemple", code_postal="84814", date_debut=self.j))
        self.assertIn("prévenez le Département", " ".join(services.attentions(m)))
        c = self.client_de(self.referente)
        c.post(f"{URL}accueil/{a.pk}/avis/", {"date": (self.j - relativedelta(months=2)).isoformat()})
        self.assertEqual(services.attentions(MesureProtection.objects.get(pk=m.pk)), [])

    def test_lieux_successifs_et_relais(self):
        m = self.mesure()
        un = services.ajouter_accueil(m, self.cadre, LieuAccueil(
            type_lieu="FOYER", designation="Foyer Exemple", date_debut=self.j - timedelta(days=8)))
        services.ajouter_accueil(m, self.cadre, LieuAccueil(
            type_lieu="ACCUEIL_RELAIS", designation="Relais", date_debut=self.j - timedelta(days=5)))
        un.refresh_from_db()
        self.assertIsNone(un.date_fin)
        services.ajouter_accueil(m, self.cadre, LieuAccueil(
            type_lieu="ASSISTANT_FAMILIAL", designation="Famille Exemple", date_debut=self.j))
        un.refresh_from_db()
        self.assertEqual(un.date_fin, self.j - timedelta(days=1))
        with self.assertRaises(MesureError):
            services.ajouter_accueil(m, self.cadre, LieuAccueil(
                type_lieu="FOYER", designation="Trop tôt", date_debut=self.j - timedelta(days=9)))


class EcransTests(Base):
    def ip(self, decision="AED"):
        ip = InformationPreoccupante.objects.create(
            date_reception_crip=timezone.now() - timedelta(days=60), origine="MDS", niveau_urgence="COURANTE",
            famille=self.grand, mds=self.mds, description="Situation fictive.", statut="CLOTUREE",
            decision_finale=decision, date_cloture=timezone.now(),
            inspecteur=self.inspecteur)
        for e in (self.bebe, self.grand):
            EnfantIP.objects.create(ip=ip, beneficiaire=e, nom=e.nom, prenom=e.prenom, date_naissance=e.date_naissance)
        return ip

    def test_de_l_ip_a_la_mesure_en_cours(self):
        ip = self.ip()
        c = self.client_de(self.inspecteur)
        fiche = f"/protection-enfance/ip/{ip.numero}/"
        self.assertContains(c.get(fiche), "Ouvrir pour les enfants cochés")
        ids = list(ip.enfants.values_list("pk", flat=True))
        c.post(f"{fiche}mesures/", {"type_mesure": "PLACEMENT", "enfants": ids})          # pas la suite décidée
        self.assertEqual(ip.mesures.count(), 0)
        c.post(f"{fiche}mesures/", {"type_mesure": "AED", "enfants": ids})
        c.post(f"{fiche}mesures/", {"type_mesure": "AED", "enfants": ids})                # deuxième clic : rien de plus
        self.assertEqual(ip.mesures.count(), 2)
        m = ip.mesures.get(enfant=self.grand)
        self.assertEqual((m.statut, m.mds, m.date_decision), ("A_COMPLETER", self.mds, self.j))
        self.assertContains(c.get(fiche), m.numero)

        c = self.client_de(self.cadre)
        url = f"{URL}{m.numero}/modifier/"
        self.assertEqual(c.get(url).status_code, 200)
        donnees = {"date_decision": self.j.isoformat(), "mds": self.mds.pk, "referent": self.referente.pk,
                   "accord_parents": "DEUX", "activer": "1"}
        self.assertContains(c.post(url, donnees), "À renseigner pour une mesure en cours")
        r = c.post(url, {**donnees, "date_debut": self.j.isoformat()}, follow=True)
        self.assertContains(r, "En cours")
        m.refresh_from_db()
        self.assertEqual((m.statut, m.date_fin_prevue), ("EN_COURS", services.fin_apres(self.j, 12)))
        self.assertTrue(Message.objects.filter(destinataire=self.referente, objet__contains=m.numero).exists())

    def test_saisine_le_juge_n_a_pas_encore_statue(self):
        ip = self.ip("SAISINE_PROCUREUR")
        c = self.client_de(self.cadre)
        c.post(f"/protection-enfance/ip/{ip.numero}/mesures/",
               {"type_mesure": "PLACEMENT", "enfants": [ip.enfants.first().pk]})
        self.assertIsNone(ip.mesures.get().date_decision)

    def test_ip_sans_suite_ou_autre_agent(self):
        ip = self.ip("DROIT_COMMUN")
        ids = [ip.enfants.first().pk]
        url = f"/protection-enfance/ip/{ip.numero}/"
        self.assertNotContains(self.client_de(self.inspecteur).get(url), 'id="mesures"')
        self.assertEqual(self.client_de(self.inspecteur).post(url + "mesures/", {"enfants": ids, "type_mesure": "AED"}).status_code, 403)
        ip = self.ip("AED")
        self.assertEqual(self.client_de(self.collegue).post(
            f"/protection-enfance/ip/{ip.numero}/mesures/", {"enfants": ids, "type_mesure": "AED"}).status_code, 403)

    def test_acces_reserve(self):
        m = self.mesure()
        attendu = [(self.referente, 200), (self.cadre, 200), (self.inspecteur, 200), (self.collegue, 403),
                   (self.cadre_ailleurs, 403)]
        for user, code in attendu:
            c = self.client_de(user)
            with self.subTest(user=user.username):
                self.assertEqual(c.get(f"{URL}{m.numero}/").status_code, code)
                verifier = self.assertContains if code == 200 else self.assertNotContains
                verifier(c.get(URL), m.numero)
        self.assertNotContains(self.client_de(self.collegue).get(f"/beneficiaire/{self.grand.code_interne}/"), m.numero)
        c = self.client_de(self.referente)                       # le référent suit, mais ne décide pas
        self.assertEqual(c.get(f"{URL}{m.numero}/modifier/").status_code, 403)
        self.assertEqual(c.post(f"{URL}{m.numero}/renouveler/").status_code, 403)
        self.assertEqual(c.post(f"{URL}{m.numero}/terminer/").status_code, 403)

    def test_creation_directe(self):
        c = self.client_de(self.cadre)
        self.assertEqual(self.client_de(self.referente).get(f"{URL}nouvelle/").status_code, 403)
        self.assertEqual(c.get(f"{URL}nouvelle/?enfant=TI-2").status_code, 200)
        r = c.post(f"{URL}nouvelle/", {"code_enfant": "ti-2", "type_mesure": "TISF", "mds": self.mds.pk,
                                       "date_decision": self.j.isoformat(), "date_debut": self.j.isoformat(),
                                       "accord_parents": "DEUX", "activer": "1"}, follow=True)
        m = MesureProtection.objects.get()
        self.assertContains(r, m.numero)
        self.assertEqual((m.enfant, m.statut, m.date_fin_prevue), (self.grand, "EN_COURS", services.fin_apres(self.j, 3)))

    def test_jeune_majeur_moins_de_21_ans_ou_mineur_emancipe(self):
        c = self.client_de(self.cadre)
        self.usager("TI-21", "Lou", self.j - relativedelta(years=21))
        self.usager("TI-20", "Noa", self.j - relativedelta(years=20, months=6))
        self.usager("TI-17", "Sacha", self.j - relativedelta(years=17))
        def ouvrir(code):
            return c.post(f"{URL}nouvelle/", {"code_enfant": code, "type_mesure": "JEUNE_MAJEUR", "mds": self.mds.pk,
                                              "date_debut": self.j.isoformat()}, follow=True)
        self.assertContains(ouvrir("TI-21"), "déjà 21 ans")
        self.assertEqual(MesureProtection.objects.count(), 0)
        self.assertContains(ouvrir("TI-20"), "Le jeune aura 21 ans")
        self.assertContains(ouvrir("TI-17"), "émancipé")

    def test_suivi_fait_avancer_l_echeance(self):
        m = self.mesure(debut=self.j - timedelta(days=200))
        c = self.client_de(self.referente)
        self.assertContains(c.get(URL + "?alerte=retard"), m.numero)
        c.post(f"{URL}{m.numero}/suivi/", {"suivi-type_suivi": "PPE", "suivi-date": self.j.isoformat()})
        self.assertNotContains(c.get(URL + "?alerte=retard"), m.numero)
        r = c.post(f"{URL}{m.numero}/suivi/", {"suivi-type_suivi": "PPE", "suivi-date": (self.j + timedelta(days=1)).isoformat()})
        self.assertEqual(r.status_code, 422)

    def test_renouvellement(self):
        self.loi()
        m = self.mesure(debut=self.j - relativedelta(months=11), mois=12)
        services.ajouter_accueil(m, self.cadre, LieuAccueil(type_lieu="FOYER", designation="Foyer Exemple", date_debut=m.date_debut))
        c = self.client_de(self.cadre)
        self.assertRedirects(c.post(f"{URL}{m.numero}/renouveler/"),
                             f"{URL}{(n := MesureProtection.objects.get(precedente=m)).numero}/modifier/")
        c.post(f"{URL}{m.numero}/renouveler/")                                            # une seule fois
        self.assertEqual(MesureProtection.objects.count(), 2)
        m.refresh_from_db()
        self.assertEqual((m.statut, n.date_debut), ("EN_COURS", m.date_fin_prevue + timedelta(days=1)))
        r = c.post(f"{URL}{n.numero}/modifier/", {"date_decision": self.j.isoformat(), "date_debut": n.date_debut.isoformat(),
                                                  "mds": self.mds.pk, "referent": self.referente.pk, "activer": "1"}, follow=True)
        self.assertContains(r, "spécialement motivé")
        m.refresh_from_db()
        n.refresh_from_db()
        self.assertEqual((m.statut, m.motif_fin, m.date_fin_reelle), ("TERMINEE", "RENOUVELLEMENT", m.date_fin_prevue))
        self.assertEqual(n.accueils.get().designation, "Foyer Exemple")
        self.assertEqual(self.libelles(n)["Projet pour l'enfant"], m.date_debut + relativedelta(months=3))

    def test_fin(self):
        m = self.mesure()
        services.ajouter_accueil(m, self.cadre, LieuAccueil(type_lieu="FOYER", designation="Foyer Exemple", date_debut=m.date_debut))
        c = self.client_de(self.cadre)
        self.assertEqual(c.post(f"{URL}{m.numero}/terminer/", {
            "fin-date_fin": (m.date_debut - timedelta(days=1)).isoformat(), "fin-motif": "MAINLEVEE"}).status_code, 422)
        c.post(f"{URL}{m.numero}/terminer/", {"fin-date_fin": self.j.isoformat(), "fin-motif": "MAINLEVEE"})
        m.refresh_from_db()
        self.assertEqual((m.statut, m.accueils.get().date_fin, services.echeances(m)), ("TERMINEE", self.j, []))

    def test_dossier_jamais_propose_a_l_archivage(self):
        from beneficiaire.archivage import exclus
        self.mesure()
        self.assertIn(self.grand.pk, exclus())


class ReglesLegalesTests(Base):
    def test_un_choix_local_ne_depasse_jamais_la_loi(self):
        from django.core.exceptions import ValidationError
        from core import parametres_import as P
        p = ParametresEnfance.courant()
        for champ, valeur in (("duree_aed_mois", 13), ("delai_ppe_mois", 4), ("rapport_mois", 0)):
            setattr(p, champ, valeur)
            with self.subTest(champ=champ), self.assertRaises(ValidationError):
                p.full_clean()
            p.refresh_from_db()
        with self.assertRaises(P.ErreurImport):
            P.importer("modele;champ;valeur\nParametresEnfance;delai_ppe_mois;6\n")
        # même forcé en base, le délai légal l'emporte ; plus court, le choix local s'applique
        m = self.mesure()
        ParametresEnfance.objects.update(delai_ppe_mois=9)
        self.assertEqual(self.libelles(m)["Projet pour l'enfant"], m.date_debut + relativedelta(months=3))
        ParametresEnfance.objects.update(delai_ppe_mois=2, rapport_mois=6)
        self.assertEqual(self.libelles(m)["Projet pour l'enfant"], m.date_debut + relativedelta(months=2))
        self.assertEqual(self.libelles(m)["Rapport de situation"], m.date_debut + relativedelta(months=6))

    def test_noyau_coherent(self):
        self.assertEqual(len(normes.PAR_CODE), len(normes.REGLES))
        self.assertIsNone(normes.DATE_LOI_2026)                       # à changer avec le texte publié, pas avant
        for r in normes.REGLES:
            with self.subTest(regle=r.code):
                self.assertTrue(r.versions)
                self.assertTrue(all(v.article and v.regle for v in r.versions))
                self.assertTrue(all(v.source for v in r.versions if v.verifie))
                self.assertTrue(all(v.verifie for v in r.versions))
        self.assertEqual(normes.valeur("AGE_RAPPORT_JEUNE", self.j), 3)      # L. 223-5 du CASF, depuis 2022
        self.assertIsNone(normes.valeur("AF_CONTROLE", self.j))
        self.loi()
        self.assertEqual(normes.valeur("AF_CONTROLE", self.j), 36)
        self.assertIsNone(normes.valeur("AF_CONTROLE", self.j - timedelta(days=60)))

    def test_table_des_regles(self):
        c = self.client_de(self.referente)
        r = c.get("/protection-enfance/regles/")
        self.assertContains(r, "Code civil, 375")
        self.assertContains(r, "pas encore promulguée")
        r = c.get("/protection-enfance/regles/?export=csv")
        self.assertIn("DUREE_PLACEMENT_JEUNE", r.content.decode("utf-8-sig"))
        self.assertEqual(self.client_de(self.agent("lola", "MDS_SECRETARIAT", self.mds) if Profil.objects.filter(
            code="MDS_SECRETARIAT").exists() else User.objects.create_user("lola", password="x", matricule="LOLA")
            ).get("/protection-enfance/regles/").status_code, 403)

    def test_traces(self):
        """Le journal garde la règle appliquée et chaque changement d'un choix local, avec l'ancienne valeur."""
        from core.models import AuditLog
        m = self.mesure(statut="A_COMPLETER")
        services.activer(m, self.cadre)
        self.assertIn("Code civil, 375", m.historique.first().commentaire)
        ParametresEnfance.courant()
        admin = User.objects.create_superuser("racine", password="x", matricule="RACINE")
        c = self.client_de(admin)
        c.post("/admin/protection_enfance/parametresenfance/1/change/", {
            "duree_aed_mois": 6, "duree_tisf_mois": 3, "alerte_jours": 60, "delai_ppe_mois": "", "rapport_mois": ""})
        self.assertEqual(ParametresEnfance.courant().duree_aed_mois, 6)
        log = AuditLog.objects.filter(action="UPDATE", description__contains="AED").first()
        self.assertEqual(log.details["changements"]["duree_aed_mois"]["avant"], "12")
