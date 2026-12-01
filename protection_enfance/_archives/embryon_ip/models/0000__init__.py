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

# protection_enfance/models/__init__.py - CORRIGÉ
# from .informations_preoccupantes.signalements import SignalementCRIP  # ⚠️ N'EXISTE PAS
from .informations_preoccupantes import InformationPreoccupante, HistoriqueAction, NumeroCounter
# from .informations_preoccupantes.evaluations import EnqueteSociale    # ⚠️ N'EXISTE PAS  
# from .informations_preoccupantes.decisions import DecisionProtection  # ⚠️ N'EXISTE PAS

# from .placements.base import Placement                                # ⚠️ N'EXISTE PAS
# from .placements.familles_accueil import FamilleAccueil, PlacementFamilleAccueil  # ⚠️ N'EXISTE PAS
# from .placements.mef import MEF, PlacementMEF                        # ⚠️ N'EXISTE PAS
# from .placements.domicile import PlacementDomicile                   # ⚠️ N'EXISTE PAS
# from .placements.tiers_confiance import PlacementTiersConfiance      # ⚠️ N'EXISTE PAS

# from .adoption import ProcedureAdoption, AgrementAdoption            # ⚠️ N'EXISTE PAS
# from .mesures_educatives import MesureEducative                      # ⚠️ N'EXISTE PAS

# from .referentiels.crip import CRIP                                  # ⚠️ N'EXISTE PAS
# from .referentiels.criteres_danger import CriteresDanger             # ⚠️ N'EXISTE PAS  
# from .referentiels.mesures_protection import MesureProtection        # ⚠️ N'EXISTE PAS

__all__ = [
    # 'SignalementCRIP', 
    'InformationPreoccupante',
    'HistoriqueAction',
    'NumeroCounter'
    # 'EnqueteSociale', 
    # 'DecisionProtection',
    # 'Placement', 
    # 'FamilleAccueil', 
    # 'PlacementFamilleAccueil',
    # 'MEF', 'PlacementMEF',
    # 'PlacementDomicile', 
    # 'PlacementTiersConfiance', 
    # 'ProcedureAdoption', 
    # 'AgrementAdoption',
    # 'MesureEducative', 
    # 'CRIP', 
    # 'CriteresDanger', 
    # 'MesureProtection'
]
