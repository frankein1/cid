# =============================================================================
# CID - Application web de gestion des dossiers sociaux numériques
# Copyright (c) 2026 Frederic Cotta & Eric Janoyer
# assistance technique : IA
# SPDX-License-identifier : AGPL-3.0-or-later
# ce programme est un logiciel libre tel que défini dans la licence AGPL et distribué dans l'espoir
# qu'il sera utile, mais sans aucune garantie. Il vous appartient donc de souscrire, si vous le souhaitez,
# un contrat de maintenance (auprès du prestataire de votre choix) afin d'en garantir l'installation
# et la disponibilité.
# =============================================================================

# AidFi/models/__init__.py - UNIFIE TOUS LES MODÈLES
# LEGACY (migrations uniquement)
from .legacy import aide_piece_upload_path, validate_file_size
from .legacy_models import aide_piece_upload_path as legacy_upload_path  # Migration 0005

# MODÈLES MODULAIRES
from .m_generique import (
    TypeAide, MotifDemande, DemandeAide, SuiviDemande, PieceJustificative
)
from .m_regie import DemandeRegie
from .m_secours import DemandeSecoursAdulte
from .m_referentiel import (
    ParametresAides, ReferentielMotifAFASE, MontantIndicatifAFASE, MotifRefusAFASE, DestinataireUAGAF,
    PlafondAide
)
from .m_recours import RecoursAFASE
from .m_cap import ReceptionCAP, TitreCAP, DemandeCAP, InventaireCAP
from .m_afase import (
    DemandeAFASE, EvaluationSocialeAFASE, BudgetAFASE, DecisionAFASE, EnfantAFASE
)

__all__ = [
    'TypeAide', 'DemandeAide', 'DemandeRegie', 'DemandeSecoursAdulte', 'DemandeAFASE', 'DemandeCAP', 'RecoursAFASE'
]
