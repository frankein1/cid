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

# protection_enfance/delais/alertes_delais.py

class SystemeAlertes:
    """Gestion des alertes de délais et obligations"""
    
    def verifier_alertes_obligatoires(self):
        alertes = []
        
        # Alertes IP
        alertes.extend(self._verifier_delais_ip())
        
        # Alertes placements
        alertes.extend(self._verifier_rapports_annuels())
        
        # Alertes réunions
        alertes.extend(self._verifier_reunions_obligatoires())
        
        return alertes
    
    def _verifier_delais_ip(self):
        ips_en_retard = InformationPreoccupante.objects.filter(
            statut='EN_COURS',
            date_reception__lt=timezone.now() - timedelta(days=15)
        )
        
        return [
            {
                'type': 'DELAI_IP_DEPASSE',
                'gravite': 'HAUTE',
                'message': f"IP {ip.numero_ip} en retard de traitement",
                'lien': f"/protection_enfance/ip/{ip.id}/",
                'action_requise': 'Traiter urgemment'
            }
            for ip in ips_en_retard
        ]
    
    def _verifier_rapports_annuels(self):
        aujourdhui = timezone.now().date()
        placements_actifs = Placement.objects.filter(statut='EN_COURS')
        
        alertes = []
        for placement in placements_actifs:
            if placement.date_debut:
                # Rapport annuel dû
                if (aujourdhui - placement.date_debut).days >= 365:
                    dernier_rapport = placement.rapports.filter(
                        type_rapport='ANNUEL'
                    ).order_by('-date_rapport').first()
                    
                    if not dernier_rapport or (aujourdhui - dernier_rapport.date_rapport).days >= 365:
                        alertes.append({
                            'type': 'RAPPORT_ANNUEL_DU',
                            'gravite': 'MOYENNE',
                            'message': f"Rapport annuel dû pour {placement.enfant.nom_complet}",
                            'lien': f"/protection_enfance/placement/{placement.id}/rapport/",
                            'action_requise': 'Rédiger rapport annuel'
                        })
        
        return alertes
