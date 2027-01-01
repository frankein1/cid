# =============================================================================
# CID - Application web de gestion des dossiers sociaux numériques
# Copyright (c) 2026 Frederic Cotta & Eric Janoyer
# assistance technique : IA
# SPDX-License-identifier : AGPL-3.0-or-later
# ce programme est un logiciel libre tel que défini dans la licence AGPL et distribué dans l'espoir
# qu'il sera utile, mais sans aucune garantie. Il vous appartient donc de souscrire, si vous le souhaitez,
# un contrat de maintenance (auprès du prestataire de votre choix) afin d'en garantir l'installation
# et la disponibilité.
# =============================================================================

# core/missions.py
"""
Missions confiées agent par agent : évaluer les IP, suivre les AED, évaluer les adultes vulnérables…

L'organisation change d'une MDS et d'un Département à l'autre : ici les agents sociaux évaluent les IP, là une équipe
à part. Le profil métier (MDS_AGENTS_SOCIAUX…) donne donc les droits communs, et chaque mission s'ajoute ou se retire
pour chaque agent. Une mission est un Profil ordinaire (code « MISSION_… »), créé par init_profils : ses droits se
règlent dans l'administration comme ceux des autres profils.
"""
PREFIXE = "MISSION_"

# (colonne du fichier CSV des agents, code du profil, libellé, capacités)
DEFINITIONS = [
    ("ip", "MISSION_IP", "Évaluer les informations préoccupantes (enfance)", ["ip_evaluer"]),
    ("aed", "MISSION_AED", "Suivre les aides éducatives à domicile (AED)", ["ase_aed"]),
    ("aemo", "MISSION_AEMO", "Suivre les actions éducatives en milieu ouvert (AEMO)", ["ase_aemo"]),
    ("tisf", "MISSION_TISF", "Suivre les interventions TISF", ["ase_tisf"]),
    ("accueil", "MISSION_ACCUEIL", "Suivre les accueils provisoires et les placements", ["ase_accueil"]),
    ("jeunes_majeurs", "MISSION_JEUNES_MAJEURS", "Suivre les jeunes majeurs", ["ase_jeune_majeur"]),
    ("adultes_vulnerables", "MISSION_AV", "Évaluer les adultes vulnérables", ["peut_voir", "av_evaluer"]),
    ("adultes_vulnerables_pilote", "MISSION_AV_PILOTE", "Piloter les adultes vulnérables (cadre : qualification, visa)",
     ["peut_voir", "peut_lister", "av_piloter", "av_evaluer"]),
]
MISSIONS = [(colonne, code, libelle) for colonne, code, libelle, _ in DEFINITIONS]
