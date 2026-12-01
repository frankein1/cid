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

# protection_enfance/informations_preoccupantes/views/tableaux_bord.py

class TableauBordCRIPView:
    """Tableau de bord spécifique pour la CRIP CD13"""
    
    def get_indicateurs_cles(self):
        return {
            'signalements_24h': self._get_signalements_24h(),
            'accuses_en_retard': self._get_accuses_en_retard(),
            'ips_en_analyse': self._get_ips_en_analyse(),
            'transmissions_parquet': self._get_transmissions_parquet(),
            'delais_moyens_traitement': self._get_delais_moyens(),
        }
    
    def _get_accuses_en_retard(self):
        """Retourne les IP sans accusé après 24h"""
        seuil_24h = timezone.now() - timedelta(hours=24)
        return InformationPreoccupante.objects.filter(
            date_accuse_reception__isnull=True,
            date_reception__lt=seuil_24h
        ).count()
