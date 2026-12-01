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
# core/models/proconnect.py
"""Lien entre un compte CID et une identité ProConnect (voir core/proconnect.py)."""
from django.conf import settings
from django.db import models


class IdentiteProConnect(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="identites_proconnect")
    sub = models.CharField("Identifiant ProConnect (sub)", max_length=255)
    idp_id = models.CharField("Fournisseur d'identité", max_length=255, blank=True)
    siret = models.CharField("SIRET de la structure", max_length=14, blank=True)
    courriel = models.EmailField(blank=True)
    date_lien = models.DateTimeField(auto_now_add=True)
    derniere_connexion = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Identité ProConnect"
        verbose_name_plural = "Identités ProConnect"
        constraints = [models.UniqueConstraint(fields=["sub", "idp_id"], name="identite_proconnect_unique")]

    def __str__(self):
        return f"{self.user} ← ProConnect ({self.courriel})"
