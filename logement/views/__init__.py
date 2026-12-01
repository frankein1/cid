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
