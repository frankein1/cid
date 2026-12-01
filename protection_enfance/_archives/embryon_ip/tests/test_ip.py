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

# protection_enfance/tests/test_ip.py
from django.test import TestCase
from protection_enfance.models.informations_preoccupantes import InformationPreoccupante, NumeroCounter
from protection_enfance.services.ip_manager import IPManager

class IPTests(TestCase):
    def test_generate_numero_and_create(self):
        ip = IPManager.creer_information({'enfant_nom':'Test Kid','description':'desc'})
        self.assertTrue(ip.numero.startswith('D13-'))
        self.assertEqual(InformationPreoccupante.objects.count(), 1)
