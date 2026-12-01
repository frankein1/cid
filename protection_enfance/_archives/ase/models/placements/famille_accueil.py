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

# protection_enfance/models/placements/famille_accueil.py

class FamilleAccueil(models.Model):
    """Famille d'accueil agréée"""
    
    agrement = models.CharField(max_length=50, unique=True)
    date_agrement = models.DateField()
    date_fin_agrement = models.DateField()
    
    # Capacité d'accueil
    nombre_places = models.PositiveIntegerField()
    ages_acceptes = models.JSONField()  # Ex: {"min": 0, "max": 18}
    specificites = models.JSONField(default=list)  # Handicap, fratrie, etc.
    
    # Contact
    adresse = models.TextField()
    telephone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    
    # Statut
    statut_agrement = models.CharField(max_length=20, choices=[
        ('ACTIF', 'Actif'),
        ('SUSPENDU', 'Suspendu'),
        ('RETIRE', 'Retiré'),
        ('EN_COURS', 'En cours d\'agrément'),
    ])

class PlacementFamilleAccueil(Placement):
    """Placement spécifique en famille d'accueil"""
    
    famille = models.ForeignKey(FamilleAccueil, on_delete=models.PROTECT)
    assistant_familial = models.ForeignKey('core.User', on_delete=models.PROTECT)
    
    # Spécificités
    projet_accueil = models.FileField(upload_to='projets_accueil/', null=True, blank=True)
    contacts_parents = models.JSONField(default=dict)  # Fréquence, modalités
    scolarite = models.TextField(blank=True)  # École, transport
