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
