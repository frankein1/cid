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
