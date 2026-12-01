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

from django.db import models
from .informations_preoccupantes import InformationPreoccupante


class PieceJointe(models.Model):
information = models.ForeignKey(InformationPreoccupante, related_name='pieces_jointes', on_delete=models.CASCADE)
fichier = models.FileField(upload_to='ip_pieces/%Y/%m/%d')
nom = models.CharField(max_length=255, blank=True)
uploaded_at = models.DateTimeField(auto_now_add=True)
