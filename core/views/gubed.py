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
        email='debug_test@exemple.fr',
        password='test123',
        matricule='123456',
        service_principal=service,
    )
    user.profils.add(profil)

    print("OK")

    time.sleep(15)
    User.objects.filter(username='debug_test').delete()

    return HttpResponse("OK")