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

# ged/entretien.py
"""Entretien quotidien de la GED : effacements à réessayer, alertes d'expiration des documents."""
from datetime import timedelta

from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from .effacement import reessayer
from .models import DocumentGED

ALERTE_JOURS = 30


def signaler_expirations():
    """Marque les documents d'usagers suivis qui expirent sous 30 jours (pastille d'alerte sur la fiche)."""
    from beneficiaire.models import Beneficiaire
    docs = DocumentGED.objects.filter(
        content_type=ContentType.objects.get_for_model(Beneficiaire),
        object_id__in=Beneficiaire.objects.filter(statut="ACTIF").values("pk"),
        statut="VALIDE", alerte_active=True, notification_envoyee=False,
        date_expiration__lte=timezone.localdate() + timedelta(days=ALERTE_JOURS))
    n = 0
    for doc in docs:
        doc.notification_envoyee = True
        doc.save(update_fields=["notification_envoyee"])
        doc.log_action("ALERTE_EXPIRATION", None, f"Expire le {doc.date_expiration:%d/%m/%Y}.")
        n += 1
    return n


def entretien(maximum=None):
    """(alertes d'expiration, fichiers effacés, fichiers restant à effacer)"""
    return (signaler_expirations(), *reessayer(maximum))
