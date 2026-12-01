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

# mds/views/__init__.py

from .base_views import (
    liste_mds, detail_mds, creer_mds, modifier_mds, statistiques_mds
)
from .user_views import (
    gestion_utilisateurs_mds, ajouter_utilisateur_mds, 
    modifier_profil_utilisateur, supprimer_utilisateur_mds
)
from .reception_views import (
    mes_demi_journees, toggle_demi_journee
)
from .api_views import (
    ajax_get_ville_from_cp, get_utilisateurs_mds_json, get_salles_mds_json
)
from .salle_views import (
    gestion_salles_mds, creer_salle_mds, 
    modifier_salle_mds, supprimer_salle_mds
)
