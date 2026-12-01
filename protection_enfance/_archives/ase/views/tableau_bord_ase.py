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

# protection_enfance/views/tableau_bord_ase.py

class TableauBordASEView:
    """Tableau de bord spécifique ASE"""
    
    def get_indicateurs_cles(self):
        return {
            'ip_en_cours': InformationPreoccupante.objects.filter(
                statut__in=['NOUVELLE', 'EN_COURS']
            ).count(),
            'placements_actifs': Placement.objects.filter(
                statut='EN_COURS'
            ).count(),
            'enfants_confies': Placement.objects.filter(
                statut='EN_COURS'
            ).values('enfant').distinct().count(),
            'mef_occupation': self.calcul_taux_occupation_mef(),
            'delai_moyen_traitement_ip': self.calcul_delai_moyen_ip(),
        }
