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
