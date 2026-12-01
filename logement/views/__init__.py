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
# logement/views/__init__.py
from .v_copp import *  # noqa: F401,F403
from .v_envoi import envoi_dossier, papier_economise  # noqa: F401
from .v_fsl import *  # noqa: F401,F403
from .v_expulsion import *  # noqa: F401,F403
from .v_expulsion_mds import *  # noqa: F401,F403
from .v_expulsion_commissions import *  # noqa: F401,F403
from .v_hebergement import *  # noqa: F401,F403
from .v_asell import *  # noqa: F401,F403
from .v_indigne import *  # noqa: F401,F403
from .v_dalo import *  # noqa: F401,F403
