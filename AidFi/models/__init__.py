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
    ParametresAides, ReferentielMotifAFASE, MontantIndicatifAFASE, MotifRefusAFASE, DestinataireUAGAF
)
from .m_recours import RecoursAFASE
from .m_cap import ReceptionCAP, TitreCAP, DemandeCAP, InventaireCAP
from .m_afase import (
    DemandeAFASE, EvaluationSocialeAFASE, BudgetAFASE, DecisionAFASE, EnfantAFASE
)

__all__ = [
    'TypeAide', 'DemandeAide', 'DemandeRegie', 'DemandeSecoursAdulte', 'DemandeAFASE', 'DemandeCAP', 'RecoursAFASE'
]
