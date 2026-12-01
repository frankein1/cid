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

# core/views/gubed.py
import time
from django.http import HttpResponse
from django.contrib.auth import get_user_model
from core.models import Service, Profil


User = get_user_model()


def trigger_test_user(request):
    """
    Vue de debug accessible à une URL secrète.
    """
    if not request.user.is_superuser:
        return HttpResponse("Forbidden", status=403)

    service, _ = Service.objects.get_or_create(
        code='TEST',
        defaults={'nom': 'Service Test'}
    )
    profil, _ = Profil.objects.get_or_create(
        code='TEST',
        defaults={'nom': 'Test Profil'},
    )

    user = User.objects.create_user(
        username='debug_test',
        email='debug_test@cd13.fr',
        password='test123',
        matricule='123456',
        service_principal=service,
    )
    user.profils.add(profil)

    print("OK")

    time.sleep(15)
    User.objects.filter(username='debug_test').delete()

    return HttpResponse("OK")