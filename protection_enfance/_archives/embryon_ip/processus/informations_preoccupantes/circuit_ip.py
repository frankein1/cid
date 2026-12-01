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

# protection_enfance/processus/informations_preoccupantes/circuit_ip.py

class CircuitIP:
    """Circuit complet d'une Information Préoccupante"""
    
    ETAPES_IP = [
        {
            'code': 'RECEPTION',
            'nom': 'Réception du signalement',
            'delai_max': '24h',
            'actions_obligatoires': [
                'Accusé réception',
                'Saisie dans le logiciel',
                'Transmission CRIP'
            ],
            'documents': ['Fiche de signalement']
        },
        {
            'code': 'ANALYSE_CRIP',
            'nom': 'Analyse par la CRIP',
            'delai_max': '15 jours',
            'actions_obligatoires': [
                'Examen en réunion CRIP',
                'Décision orientation',
                'Désignation évaluateur'
            ],
            'documents': ['Compte-rendu CRIP']
        },
        {
            'code': 'EVALUATION',
            'nom': 'Évaluation sociale',
            'delai_max': '3 mois',
            'actions_obligatoires': [
                'Rendez-vous famille',
                'Audition enfant',
                'Enquête sociale',
                'Rapport d\'évaluation'
            ],
            'documents': [
                'Rapport d\'évaluation sociale',
                'Compte-rendu audition',
                'Synthèse partenaires'
            ]
        },
        {
            'code': 'DECISION',
            'nom': 'Décision de suite',
            'delai_max': '8 jours après évaluation',
            'actions_obligatoires': [
                'Réunion de concertation',
                'Proposition mesure',
                'Notification décision'
            ],
            'documents': [
                'Décision administrative',
                'Notification famille',
                'Projet pour l\'enfant'
            ]
        }
    ]
    
    def get_prochaine_etape(self, ip):
        """Retourne la prochaine étape avec ses obligations"""
        etapes = self.ETAPES_IP
        etape_actuelle = self._get_etape_actuelle(ip)
        
        if etape_actuelle < len(etapes) - 1:
            return etapes[etape_actuelle + 1]
        return None
    
    def verifier_completude_etape(self, ip, etape):
        """Vérifie si toutes les actions d'une étape sont réalisées"""
        actions_realisees = ip.historique_actions.filter(etape=etape['code'])
        return len(actions_realisees) >= len(etape['actions_obligatoires'])
