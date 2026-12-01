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
