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

# AidFi/models/afase_documents.py

from django.db import models
from core.mixins import TimestampedMixin
from ged.models import DocumentGED
from .m_afase import DemandeAFASE


class DocumentAFASE(TimestampedMixin):
    """
    Association entre une demande AFASE et un document GED
    """

    TYPE_DOCUMENT_CHOICES = [
        ("IDENTITE", "Identité"),
        ("RIB", "RIB"),
        ("JUSTIFICATIF", "Justificatif"),
        ("FACTURE", "Facture"),
        ("AUTRE", "Autre"),
    ]

    demande = models.ForeignKey(
        DemandeAFASE,
        on_delete=models.CASCADE,
        related_name="documents"
    )

    document = models.ForeignKey(
        DocumentGED,
        on_delete=models.CASCADE
    )

    type_document = models.CharField(
        max_length=20,
        choices=TYPE_DOCUMENT_CHOICES
    )

    obligatoire = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Document AFASE"
        verbose_name_plural = "Documents AFASE"
        unique_together = ("demande", "document")
