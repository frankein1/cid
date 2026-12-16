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

# planning/tests_rappels.py
"""Rappels de rendez-vous par courriel (planning/rappels.py). Données entièrement fictives."""
from datetime import date, time
from io import StringIO

from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings

from beneficiaire.models import Beneficiaire
from mds.models import MDS
from planning.models import CreneauRdv
from planning.rappels import envoyer_rappels, rdvs_a_rappeler

JOUR = date(2030, 1, 9)  # un mercredi


class RappelsRdvTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.mds = MDS.objects.create(code_mds="T1", nom="MDS Essai", adresse="1 rue A", code_postal="13000",
                                     ville="Exemple", telephone="04 00 00 00 00")
        commun = dict(civilite="MME", date_naissance=date(1990, 1, 1), adresse="3 rue C", code_postal="13000",
                      ville="Exemple", mds=cls.mds)
        cls.accepte = Beneficiaire.objects.create(code_interne="T-R1", nom="ESSAI", prenom="Lucie",
                                                  email="lucie@exemple.invalid", accepte_rappels_courriel=True,
                                                  **commun)
        cls.refuse = Beneficiaire.objects.create(code_interne="T-R2", nom="ESSAI", prenom="Jade",
                                                 email="jade@exemple.invalid", **commun)

    def rdv(self, beneficiaire, **kw):
        valeurs = dict(date=JOUR, heure_debut=time(9, 30), heure_fin=time(10, 0), mds=self.mds,
                       beneficiaire=beneficiaire, statut="RESERVE", domaine="IP",
                       description="Évaluation information préoccupante")
        valeurs.update(kw)
        return CreneauRdv.objects.create(**valeurs)

    def test_seuls_les_usagers_qui_ont_accepte(self):
        r = self.rdv(self.accepte)
        self.rdv(self.refuse)
        self.assertEqual(list(rdvs_a_rappeler(JOUR)), [r])

    def test_ecartes_annules_reunions_autre_jour(self):
        self.rdv(self.accepte, statut="ANNULE_USAGER")
        self.rdv(self.accepte, nature="REUNION")
        self.rdv(self.accepte, date=date(2030, 1, 10))
        self.assertEqual(list(rdvs_a_rappeler(JOUR)), [])

    def test_envoi_unique_et_sans_motif(self):
        r = self.rdv(self.accepte)
        self.assertEqual(envoyer_rappels(JOUR), 1)
        self.assertEqual(len(mail.outbox), 1)
        m = mail.outbox[0]
        self.assertEqual(m.to, ["lucie@exemple.invalid"])
        self.assertIn("mercredi 9 janvier 2030 à 09:30", m.body)
        self.assertIn("04 00 00 00 00", m.body)
        self.assertNotIn("préoccupante", m.body)   # le motif ne sort jamais
        self.assertNotIn("IP", m.subject + m.body)
        r.refresh_from_db()
        self.assertIsNotNone(r.rappel_envoye_le)
        self.assertEqual(envoyer_rappels(JOUR), 0)  # pas de second rappel
        self.assertEqual(len(mail.outbox), 1)

    def test_visite_a_domicile(self):
        self.rdv(self.accepte, modalite="VAD", nature="VAD")
        envoyer_rappels(JOUR)
        self.assertIn("à votre domicile", mail.outbox[0].body)
        self.assertNotIn("1 rue A", mail.outbox[0].body)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.dummy.EmailBackend")
    def test_inactif_sans_serveur_de_courriel(self):
        r = self.rdv(self.accepte)
        self.assertEqual(envoyer_rappels(JOUR), 0)
        r.refresh_from_db()
        self.assertIsNone(r.rappel_envoye_le)  # partira quand le serveur sera configuré
        sortie = StringIO()
        call_command("rappels_rdv", stdout=sortie)
        self.assertIn("aucun rappel envoyé", sortie.getvalue())

    def test_commande(self):
        self.rdv(self.accepte)
        sortie = StringIO()
        call_command("rappels_rdv", jour=JOUR.isoformat(), stdout=sortie)
        self.assertIn("1 rappel(s) envoyé(s)", sortie.getvalue())
