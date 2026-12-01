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
