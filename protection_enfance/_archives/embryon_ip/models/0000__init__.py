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
