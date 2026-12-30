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

# protection_enfance/tests_dossiers.py
"""Jeunes majeurs, assistants familiaux, adoption et pupilles : règles légales, décisions, droits et écrans."""
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from core.models import AuditLog
from protection_enfance import normes
from protection_enfance.models import (AssistantFamilial, CandidatureAdoption, DemandeJeuneMajeur, EtapeAssistant,
                                       EtapePupille, LieuAccueil, MesureProtection, Pupille, SuiviMesure)
from protection_enfance.services import dossiers as S
from protection_enfance.services import mesures as services
from protection_enfance.tests_mesures import Base

RACINE = "/protection-enfance/dossiers/"


class BaseDossiers(Base):
    def setUp(self):
        super().setUp()
        self.af = self.agent("ines", "ACCUEIL_FAMILIAL")
        self.adoption = self.agent("lea", "ADOPTION")
        self.jeune = self.usager("TI-9", "Nael", self.j - relativedelta(years=18, months=6))

    def noms(self, dossier):
        return {e.libelle: e.date for e in S.REGLES_METIER[type(dossier)][0](dossier)}

    def decider(self, user, genre, d, statut, code=302, **champs):
        r = self.client_de(user).post(f"{RACINE}{genre}/{d.numero}/decision/", {
            "dec-statut": statut, "dec-date": self.j, **{f"dec-{k}": x for k, x in champs.items()}})
        self.assertEqual(r.status_code, code, r.content.decode()[:300] if r.status_code == 500 else "")
        d.refresh_from_db()
        return r

    def candidature(self, **extra):
        champs = dict(situation="MARIES", nom="EXEMPLE", prenom="Karim", date_naissance=self.j - relativedelta(years=40),
                      nom_2="EXEMPLE", prenom_2="Julie", date_naissance_2=self.j - relativedelta(years=38),
                      vie_commune_depuis=self.j - relativedelta(years=8), date_demande=self.j - relativedelta(months=3))
        champs.update(extra)
        return CandidatureAdoption.objects.create(**champs)


class JeunesMajeursTests(BaseDossiers):
    def demande(self, **extra):
        champs = dict(jeune=self.jeune, date_demande=self.j, mds=self.mds, referent=self.referente, ase_avant_majorite=True,
                      ressources_insuffisantes=True, soutien_insuffisant=True)
        champs.update(extra)
        return DemandeJeuneMajeur.objects.create(**champs)

    def test_analyse(self):
        genre = lambda **x: S.analyse_jeune_majeur(DemandeJeuneMajeur(jeune=x.pop('jeune', self.jeune), **{
            'ase_avant_majorite': True, 'ressources_insuffisantes': True, 'soutien_insuffisant': True, **x}))[0]
        self.assertEqual(genre(), 'DROIT')
        self.assertEqual(genre(ase_avant_majorite=False), 'FACULTATIF')
        self.assertEqual(genre(oqtf=True), 'FACULTATIF')
        self.assertEqual(genre(soutien_insuffisant=False), 'FACULTATIF')
        self.assertEqual(genre(jeune=self.grand), 'HORS')
        seize = self.usager("TI-10", "Ania", self.j - relativedelta(years=16))
        self.assertEqual(genre(jeune=seize, emancipe=True), 'FACULTATIF')
        self.assertEqual(genre(jeune=self.usager("TI-11", "Omar", self.j - relativedelta(years=21))), 'HORS')

    def test_saisie_puis_accord_ouvre_la_mesure(self):
        c = self.client_de(self.referente)
        r = c.post(RACINE + "jeunes-majeurs/nouveau/", {
            "code_personne": "ti-9", "date_demande": self.j, "mds": self.mds.pk, "referent": self.referente.pk,
            "ase_avant_majorite": "on", "ressources_insuffisantes": "on", "soutien_insuffisant": "on",
            "besoins": ["LOGEMENT", "EMPLOI"], "projet": "Apprentissage"})
        d = DemandeJeuneMajeur.objects.get()
        self.assertRedirects(r, f"{RACINE}jeunes-majeurs/{d.numero}/")
        self.assertContains(c.get(r.url), "la prise en charge est un droit")
        self.decider(self.referente, "jeunes-majeurs", d, "ACCORDEE", 403)
        self.decider(self.cadre, "jeunes-majeurs", d, "ACCORDEE", 422, date_debut=self.j, duree_mois=13)
        self.decider(self.cadre, "jeunes-majeurs", d, "ACCORDEE", date_debut=self.j, duree_mois=12)
        self.assertEqual((d.mesure.type_mesure, d.mesure.statut, d.mesure.date_fin_prevue),
                         ("JEUNE_MAJEUR", "EN_COURS", services.fin_apres(self.j, 12)))
        self.assertContains(self.client_de(self.cadre).get(r.url), d.mesure.numero)
        c.post(r.url + "modifier/", {"projet": "Autre"})
        d.refresh_from_db()
        self.assertEqual(d.projet, "Apprentissage")

    def test_refus_motive_et_fin_a_21_ans(self):
        d = self.demande()
        self.decider(self.cadre, "jeunes-majeurs", d, "REFUSEE", 422)
        self.decider(self.cadre, "jeunes-majeurs", d, "REFUSEE", motif="Ressources suffisantes")
        self.assertIsNone(d.mesure)
        vingt = self.usager("TI-12", "Omar", self.j - relativedelta(years=20, months=10))
        d = self.demande(jeune=vingt)
        self.decider(self.cadre, "jeunes-majeurs", d, "ACCORDEE", date_debut=self.j, duree_mois=12)
        self.assertEqual(d.mesure.date_fin_prevue, vingt.date_naissance + relativedelta(years=21, days=-1))

    def test_droits(self):
        d = self.demande()
        url = f"{RACINE}jeunes-majeurs/{d.numero}/"
        for user, code in ((self.referente, 200), (self.cadre, 200), (self.inspecteur, 200), (self.collegue, 404),
                           (self.cadre_ailleurs, 404), (self.af, 403), (self.adoption, 403)):
            with self.subTest(user=user.username):
                self.assertEqual(self.client_de(user).get(url).status_code, code)
        self.assertTrue(AuditLog.objects.filter(action="READ", utilisateur=self.referente, object_id=d.pk).exists())

    def test_entretiens(self):
        ado = self.usager("TI-13", "Omar", self.j - relativedelta(years=16, months=6))
        m = self.mesure(enfant=ado)
        self.assertEqual(self.libelles(m)["Entretien avant la majorité"], ado.date_naissance + relativedelta(years=17))
        SuiviMesure.objects.create(mesure=m, type_suivi="ENT_MAJORITE", date=self.j)
        self.assertNotIn("Entretien avant la majorité", self.libelles(m))
        self.assertNotIn("Entretien avant la majorité", self.libelles(self.mesure(enfant=self.grand)))
        # sorti majeur : visible dans la liste, puis noté sur la mesure terminée
        fini = self.mesure(enfant=self.jeune, type_mesure="JEUNE_MAJEUR", statut="TERMINEE",
                           date_fin_reelle=self.j - relativedelta(months=2))
        c = self.client_de(self.referente)
        self.assertContains(c.get("/protection-enfance/mesures/"), "entretien à prévoir")
        self.assertEqual(S.sorties_a_revoir(MesureProtection.objects.all())[0][1].date, fini.date_fin_reelle + relativedelta(months=6))
        seize = self.usager("TI-14", "Ania", self.j - relativedelta(years=16))        # mineure émancipée
        emancipee = self.mesure(enfant=seize, type_mesure="JEUNE_MAJEUR", statut="TERMINEE", date_fin_reelle=self.j)
        self.assertIn(emancipee, [m for m, _ in S.sorties_a_revoir(MesureProtection.objects.all())])
        emancipee.delete()
        r = c.post(f"/protection-enfance/mesures/{fini.numero}/suivi/", {"suivi-type_suivi": "ENT_SORTIE", "suivi-date": self.j})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(S.sorties_a_revoir(MesureProtection.objects.all()), [])


class AssistantsFamiliauxTests(BaseDossiers):
    def dossier(self, **extra):
        champs = dict(nom="EXEMPLE", prenom="Nadia", ville="Adminville", code_postal="13813", date_demande=self.j,
                      date_dossier_complet=self.j)
        champs.update(extra)
        return AssistantFamilial.objects.create(**champs)

    def agree(self, **extra):
        debut = self.j - relativedelta(months=1)
        return self.dossier(statut="AGREE", date_debut=debut, date_fin=services.fin_apres(debut, 60), places=1, **extra)

    def test_delais_et_decision(self):
        a = self.dossier()
        self.assertEqual(self.noms(a), {"Décision d'agrément": self.j + relativedelta(months=4)})
        a.instruction_prolongee = True
        a.save()
        self.assertEqual(self.noms(a), {"Décision d'agrément": self.j + relativedelta(months=6)})
        self.decider(self.af, "assistants-familiaux", a, "AGREE", 422, date_debut=self.j, places=4)
        self.decider(self.af, "assistants-familiaux", a, "AGREE", date_debut=self.j, places=4, derogation="Fratrie")
        self.assertEqual(a.date_fin, services.fin_apres(self.j, 60))
        self.assertIn("dérogation : Fratrie", a.etapes.get().commentaire)
        self.assertIn("Demande de renouvellement", self.noms(a))
        self.assertNotIn("Contrôle périodique", self.noms(a))
        self.loi()
        self.assertEqual(self.noms(a)["Contrôle périodique"], self.j + relativedelta(months=36))
        self.decider(self.af, "assistants-familiaux", a, "SUSPENDU", 422)
        self.decider(self.af, "assistants-familiaux", a, "SUSPENDU", motif="Enquête en cours")
        self.assertEqual(self.noms(a), {"Fin de la suspension": self.j + relativedelta(months=4)})

    def test_diplome_sans_limite(self):
        a = self.dossier()
        envoi = dict(date_debut=self.j, places=2, sans_limite="on")
        EtapeAssistant.objects.create(dossier=a, type_etape="DIPLOME", date=self.j)
        r = self.decider(self.af, "assistants-familiaux", a, "AGREE", 422, **envoi)      # premier agrément : cinq ans
        self.assertContains(r, "Un premier agrément dure cinq ans", status_code=422)
        EtapeAssistant.objects.create(dossier=a, type_etape="RENOUVELLEMENT", date=self.j)
        self.decider(self.af, "assistants-familiaux", a, "AGREE", **envoi)
        self.assertIsNone(a.date_fin)
        self.assertEqual(self.noms(a), {})

    def test_places_occupees_et_choix_du_lieu(self):
        a = self.agree()
        m1, m2 = self.mesure(enfant=self.grand), self.mesure(enfant=self.bebe)
        c = self.client_de(self.referente)
        for m in (m1, m2):
            r = c.post(f"/protection-enfance/mesures/{m.numero}/accueil/", {
                "acc-type_lieu": "ASSISTANT_FAMILIAL", "acc-assistant": a.pk, "acc-date_debut": self.j})
            self.assertEqual(r.status_code, 302)
        lieu = LieuAccueil.objects.get(mesure=m1)
        self.assertEqual((lieu.designation, lieu.ville), ("Nadia EXEMPLE", "Adminville"))
        self.assertTrue(any("2 enfants accueillis pour 1 place" in x for x in S.attentions_assistant(a)))
        self.assertTrue(any("stage préparatoire" in x for x in S.attentions_assistant(a)))
        self.assertTrue(any("places agréées" in x for x in services.attentions(m1)))
        r = c.post(f"/protection-enfance/mesures/{m1.numero}/accueil/", {
            "acc-type_lieu": "FOYER", "acc-assistant": a.pk, "acc-date_debut": self.j})
        self.assertEqual(r.status_code, 422)

    def test_un_relais_ne_prend_pas_de_place(self):
        a = self.agree()
        for enfant, lieu in ((self.grand, "ASSISTANT_FAMILIAL"), (self.bebe, "ACCUEIL_RELAIS")):
            LieuAccueil.objects.create(mesure=self.mesure(enfant=enfant), type_lieu=lieu, assistant=a, date_debut=self.j,
                                       designation="Nadia EXEMPLE")
        self.assertEqual((a.places_occupees(), a.accueils_en_cours().count()), (1, 2))
        self.assertFalse(any("place" in x for x in S.attentions_assistant(a)))

    def test_etapes_et_droits(self):
        a = self.agree()
        url = f"{RACINE}assistants-familiaux/{a.numero}/"
        c = self.client_de(self.af)
        self.assertEqual(c.post(url + "etape/", {"etape-type_etape": "DECISION", "etape-date": self.j}).status_code, 422)
        self.assertEqual(c.post(url + "etape/", {"etape-type_etape": "VISITE", "etape-date": self.j + timedelta(days=1)}).status_code, 422)
        self.assertEqual(c.post(url + "etape/", {"etape-type_etape": "STAGE", "etape-date": self.j}).status_code, 302)
        self.assertEqual(EtapeAssistant.objects.get().auteur, self.af)
        for user in (self.cadre, self.inspecteur, self.adoption, self.referente):
            self.assertEqual(self.client_de(user).get(url).status_code, 403)


class AdoptionTests(BaseDossiers):
    def test_instruction_et_avis_conforme(self):
        c = self.candidature()
        self.assertEqual(self.noms(c), {"Information des candidats": c.date_demande + relativedelta(months=2)})
        c.date_information = c.date_confirmation = self.j - relativedelta(months=1)
        c.save()
        self.assertEqual(self.noms(c), {"Décision d'agrément": c.date_confirmation + relativedelta(months=9)})
        self.assertTrue(any("évaluation sociale" in x for x in S.attentions_candidature(c)))
        self.assertTrue(any("honorabilité" in x and "treize" not in x for x in S.attentions_candidature(c)))
        self.loi()
        self.assertTrue(any("honorabilité" in x and "treize" in x for x in S.attentions_candidature(c)))
        r = self.decider(self.adoption, "adoption", c, "AGREE", 422, avis_commission="DEFAVORABLE", date_commission=self.j)
        self.assertContains(r, "avis conforme", status_code=422)
        self.assertEqual(c.statut, "INSTRUCTION")
        self.decider(self.adoption, "adoption", c, "AGREE", avis_commission="FAVORABLE", date_commission=self.j)
        self.assertEqual(c.date_fin, services.fin_apres(self.j, 60))
        self.assertEqual(self.noms(c)["Confirmation annuelle du projet"], self.j + relativedelta(years=1))
        self.assertEqual(self.noms(c)["Entretien de la deuxième année"], self.j + relativedelta(years=2))
        self.client_de(self.adoption).post(f"{RACINE}adoption/{c.numero}/etape/", {
            "etape-type_etape": "ARRIVEE", "etape-date": self.j})
        c.refresh_from_db()
        self.assertEqual(c.statut, "CADUC")

    def test_conditions_et_refus(self):
        jeune = self.j - relativedelta(years=25)
        seul = dict(nom_2="", prenom_2="", date_naissance_2=None, vie_commune_depuis=None)
        self.assertTrue(any("26 ans" in x for x in S.attentions_candidature(self.candidature(situation="SEUL", date_naissance=jeune, **seul))))
        self.assertFalse(any("26 ans" in x for x in S.attentions_candidature(self.candidature(date_naissance=jeune))))
        c = self.candidature(situation="SEUL", date_naissance=self.j - relativedelta(years=56), age_min=4, age_max=8, **seul)
        self.assertTrue(any("50 ans d'écart" in x for x in S.attentions_candidature(c)))
        self.decider(self.adoption, "adoption", c, "REFUSE", 422)
        self.decider(self.adoption, "adoption", c, "REFUSE", motif="Projet non abouti")
        self.assertIn("30", str(normes.valeur("ADO_NOUVELLE_DEMANDE", self.j)))
        self.assertTrue(any("Nouvelle demande" in x for x in S.attentions_candidature(c)))

    def test_couple_incomplet(self):
        r = self.client_de(self.adoption).post(RACINE + "adoption/nouveau/", {
            "situation": "MARIES", "nom": "EXEMPLE", "prenom": "Karim", "date_naissance": "1985-01-01",
            "date_demande": self.j, "origine": "FRANCE", "nombre_enfants": 1, "age_min": 0, "age_max": 5})
        self.assertContains(r, "À renseigner pour un couple.")

    def test_candidats_invisibles_des_mds(self):
        c = self.candidature()
        for user in (self.cadre, self.referente, self.inspecteur, self.af):
            with self.subTest(user=user.username):
                self.assertEqual(self.client_de(user).get(f"{RACINE}adoption/{c.numero}/").status_code, 403)


class PupillesTests(BaseDossiers):
    def pupille(self, cas="1", recueil=None, enfant=None, **extra):
        return Pupille.objects.create(enfant=enfant or self.bebe, cas=cas, date_recueil=recueil or self.j, mds=self.mds, **extra)

    def test_delais_d_admission(self):
        for cas, mois in (("1", 2), ("2", 2), ("3", 6), ("4", 2), ("5", 0), ("6", 0)):
            with self.subTest(cas=cas):
                self.assertEqual(S.admission_possible(self.pupille(cas)),
                                 self.j + relativedelta(months=mois) + timedelta(days=1 if mois else 0))
        p = self.pupille("3", self.j - relativedelta(months=5))
        self.decider(self.adoption, "pupilles", p, "ADMIS", 422)
        p.date_recueil = self.j - relativedelta(months=6, days=2)
        p.save()
        self.decider(self.adoption, "pupilles", p, "ADMIS")
        self.assertEqual(p.date_arrete, self.j)
        self.assertEqual(self.noms(p)["Conseil de famille après l'admission"], self.j + relativedelta(months=2))
        EtapePupille.objects.create(dossier=p, type_etape="CONSEIL", date=self.j)
        self.assertEqual(self.noms(p)["Conseil de famille (une fois par an)"], self.j + relativedelta(years=1))

    def test_placement(self):
        fin = self.j - relativedelta(months=1)
        c = self.candidature(statut="AGREE", date_decision=fin, date_fin=services.fin_apres(fin, 60))
        ado = self.usager("TI-20", "Omar", self.j - relativedelta(years=14))
        p = self.pupille("6", enfant=ado, statut="ADMIS", date_arrete=fin)
        noter = lambda t, jour: EtapePupille.objects.create(dossier=p, type_etape=t, date=jour)
        noter("NOTIFICATION", self.j - timedelta(days=5))
        placer = lambda code: self.decider(self.adoption, "pupilles", p, "PLACE", code, candidature=c.pk)
        self.assertContains(placer(422), "accord du conseil de famille", status_code=422)
        noter("ACCORD_CONSEIL", self.j)
        noter("RECOURS", self.j - timedelta(days=3))
        self.assertContains(placer(422), "recours contre l", status_code=422)
        noter("FIN_RECOURS", self.j)
        placer(302)
        self.assertEqual((p.statut, p.candidature), ("PLACE", c))
        self.decider(self.adoption, "pupilles", p, "RESTITUE", 422)
        self.decider(self.adoption, "pupilles", p, "ADMIS")            # placement interrompu
        self.assertEqual((p.statut, p.candidature, p.date_arrete), ("ADMIS", None, fin))
        placer(302)
        self.client_de(self.adoption).post(f"{RACINE}adoption/{c.numero}/etape/", {
            "etape-type_etape": "ARRIVEE", "etape-date": self.j})
        c.refresh_from_db()
        self.assertEqual(c.statut, "AGREE")                            # maintenu jusqu'au jugement
        r = self.decider(self.adoption, "pupilles", p, "ADOPTE", 422)
        self.assertContains(r, "plus de 13 ans", status_code=422)
        noter("ACCORD_ENFANT", self.j)
        self.decider(self.adoption, "pupilles", p, "ADOPTE")
        self.assertEqual(p.date_fin, self.j)
        c.refresh_from_db()
        self.assertEqual(c.statut, "CADUC")

    def test_adoption_par_la_personne_qui_garde_l_enfant(self):
        """Pas d'agrément nécessaire (art. L. 225-2 du CASF)."""
        p = self.pupille("6", statut="ADMIS", date_arrete=self.j - relativedelta(months=3))
        EtapePupille.objects.create(dossier=p, type_etape="ACCORD_CONSEIL", date=self.j)
        self.decider(self.adoption, "pupilles", p, "PLACE", 422)
        self.decider(self.adoption, "pupilles", p, "PLACE", personne_accueillante="on")
        self.assertEqual((p.statut, p.candidature), ("PLACE", None))
        self.decider(self.adoption, "pupilles", p, "ADMIS")
        self.assertEqual(p.statut, "ADMIS")

    def test_droits_et_archivage(self):
        from beneficiaire.archivage import exclus
        p = self.pupille()
        url = f"{RACINE}pupilles/{p.numero}/"
        for user, code in ((self.adoption, 200), (self.inspecteur, 200), (self.cadre, 403), (self.referente, 403), (self.af, 403)):
            self.assertEqual(self.client_de(user).get(url).status_code, code)
        self.decider(self.inspecteur, "pupilles", p, "RESTITUE", 403)
        self.assertIn(self.bebe.pk, exclus())
        r = self.client_de(self.adoption).post(RACINE + "pupilles/nouveau/", {
            "code_personne": "TI-1", "cas": "1", "date_recueil": self.j})
        self.assertContains(r, "déjà un dossier de pupille")


class EcransCommunsTests(BaseDossiers):
    def test_listes_onglets_et_menu(self):
        AssistantFamilial.objects.create(nom="EXEMPLE", prenom="Nadia", date_demande=self.j - relativedelta(months=6),
                                         date_dossier_complet=self.j - relativedelta(months=6))
        c = self.client_de(self.af)
        self.assertRedirects(c.get("/protection-enfance/ase/"), RACINE + "assistants-familiaux/")
        for suite in ("", "?alerte=retard", "?q=exem", "?statut=INSTRUCTION", "?statut="):
            self.assertContains(c.get(RACINE + "assistants-familiaux/" + suite), "EXEMPLE Nadia")
        self.assertNotContains(c.get(RACINE + "assistants-familiaux/?alerte=proche"), "EXEMPLE Nadia")
        self.assertEqual(c.get(RACINE + "assistants-familiaux/nouveau/").status_code, 200)
        self.assertEqual(c.get("/protection-enfance/regles/").status_code, 200)
        self.assertContains(c.get("/protection-enfance/regles/"), 'href="/protection-enfance/ase/"')          # menu
        self.assertEqual(c.get(RACINE + "inconnu/").status_code, 404)
        self.assertRedirects(self.client_de(self.cadre).get("/protection-enfance/ase/"), "/protection-enfance/mesures/")
        self.assertEqual(self.client_de(self.agent("sans", "SERVICE_CONTROLE_AFASE")).get("/protection-enfance/ase/").status_code, 403)
