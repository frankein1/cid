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

# protection_enfance/workflows/ip_workflow.py

IP_WORKFLOW = {
    'states': [
        {'name': 'NOUVELLE', 'description': 'Nouvelle IP reçue'},
        {'name': 'ANALYSE_CRIP', 'description': 'Analyse par la CRIP'},
        {'name': 'EN_EVALUATION', 'description': 'Évaluation en cours'},
        {'name': 'TRANSMISSION_PARQUET', 'description': 'Transmission au parquet'},
        {'name': 'SUIVI_ASE', 'description': 'Suivi par l\'ASE'},
        {'name': 'CLASSEE', 'description': 'Classée sans suite'},
    ],
    'transitions': [
        {'from': 'NOUVELLE', 'to': 'ANALYSE_CRIP', 'name': 'Analyser'},
        {'from': 'ANALYSE_CRIP', 'to': 'EN_EVALUATION', 'name': 'Décider évaluation'},
        {'from': 'ANALYSE_CRIP', 'to': 'CLASSEE', 'name': 'Classer'},
        {'from': 'EN_EVALUATION', 'to': 'TRANSMISSION_PARQUET', 'name': 'Transmettre parquet'},
        {'from': 'EN_EVALUATION', 'to': 'SUIVI_ASE', 'name': 'Ouvrir suivi ASE'},
        {'from': 'EN_EVALUATION', 'to': 'CLASSEE', 'name': 'Terminer sans suite'},
    ]
}
