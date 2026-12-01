# =============================================================================
# CID - Application web pour les Maisons départementales de la solidarité
# Copyright (C) 2026 Frederic COTTA
# Assistance technique : IA
#
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Ce programme est un logiciel libre : vous pouvez le redistribuer et/ou le
# modifier selon les termes de la Licence Publique Générale Affero GNU publiée
# par la Free Software Foundation, soit la version 3 de la licence, soit (à
# votre gré) toute version ultérieure.
#
# Ce programme est distribué dans l'espoir qu'il sera utile, mais SANS AUCUNE
# GARANTIE. Voir le fichier LICENCE.md ou <https://gnu.org> pour
# plus de détails.
# =============================================================================

# =============================================================================
# © AGPL3 - CID - Developpeur : Frederic COTTA
# Assistance technique: l'IA
# Interdiction de réutilisation commerciale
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
