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

# protection_enfance/models/mesures_educatives.py

class MesureEducative(models.Model):
    """Mesure éducative (AEMO, AED, etc.)"""
    
    TYPES_MESURE = [
        ('AEMO', 'Action Éducative en Milieu Ouvert'),
        ('AED', 'Aide Éducative à Domicile'),
        ('AES', 'Accompagnement Éducatif Spécialisé'),
        ('SPJ', 'Service de Prévention Spécialisée'),
    ]
    
    enfant = models.ForeignKey('beneficiaires.Usager', on_delete=models.PROTECT)
    type_mesure = models.CharField(max_length=50, choices=TYPES_MESURE)
    date_debut = models.DateField()
    date_fin_prevue = models.DateField(null=True, blank=True)
    
    # Cadre juridique
    decision = models.CharField(max_length=200)  # Référence décision
    service_executant = models.ForeignKey('core.Service', on_delete=models.PROTECT)
    
    # Objectifs
    objectifs = models.TextField()
    modalites_intervention = models.TextField()
    
    # Évaluation
    evaluations = models.JSONField(default=list)  # Évaluations périodiques
