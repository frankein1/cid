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

# protection_enfance/models/referentiels/crip.py
from django.db import models
from core.mixins import TimestampedMixin

class CRIP(TimestampedMixin):
    """Cellule Départementale de Recueil des Informations Préoccupantes"""
    nom = models.CharField(max_length=200, default="CRIP CD13")
    telephone = models.CharField(max_length=20, default="04 13 31 80 80")
    email = models.EmailField(default="crip@departement13.fr")
    adresse = models.TextField(default="52 avenue de Saint-Just - 13256 Marseille")
    
    responsable = models.ForeignKey('core.User', on_delete=models.SET_NULL, null=True)
    
    def __str__(self):
        return self.nom
