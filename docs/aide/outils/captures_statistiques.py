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

# docs/aide/outils/captures_statistiques.py
"""
Captures de la fiche « Statistiques de l'accompagnement », sur la base de démonstration fraîchement réinitialisée
(python manage.py init_demo --reinitialiser, jeu « présentation » compris). Voir _commun.py.
chef_mds1 (cadre de la MDS TEST 01) ; un super-administrateur pour la vue de la direction (CAPTURE_ADMIN).
"""
import os
import sys
from datetime import date
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _commun import B, page, shot  # noqa: E402

AN = date.today().year
with sync_playwright() as p:
    nav = p.chromium.launch()
    ca = page(nav, "chef_mds1")
    ca.goto(f"{B}/beneficiaire/statistiques/accompagnement/?annee={AN}")
    shot(ca, "statistiques-accompagnement", "01", "#stats-activite", top=True)
    shot(ca, "statistiques-accompagnement", "02", "#stats-types")
    shot(ca, "statistiques-accompagnement", "03", "#stats-agents")
    shot(ca, "statistiques-accompagnement", "04", "#stats-budgets")
    ad = page(nav, os.environ.get("CAPTURE_ADMIN", "superadmin"))
    ad.goto(f"{B}/beneficiaire/statistiques/accompagnement/?annee={AN}")
    shot(ad, "statistiques-accompagnement", "05", "#stats-comparaison")
    nav.close()
    print("ok")
