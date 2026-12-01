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
