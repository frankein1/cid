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

# docs/aide/outils/captures_copp.py
"""
Captures de la fiche « Demande de logement et commission des publics prioritaires », sur la base de démonstration
fraîchement réinitialisée (FAM2-SOP : demande de logement et saisine en préparation). Voir _commun.py.
"""
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _commun import B, fermer_rappel, lancer, page, shot  # noqa: E402

with sync_playwright() as p:
    nav = lancer(p)
    ts = page(nav, "as1_mds1")
    ts.goto(B + "/beneficiaire/FAM2-SOP/")
    shot(ts, "copp", "01", "#copp-nouvelle button")
    ts.goto(B + "/logement/demande/FAM2-SOP/")
    shot(ts, "copp", "02", "input[name=nud]", top=True)
    ts.goto(B + "/beneficiaire/FAM2-SOP/")
    ts.click("#fsl-usager li a:has-text('COPP')")
    ts.wait_for_load_state()
    pk = re.search(r"/copp/(\d+)/", ts.url).group(1)
    ts.goto(f"{B}/logement/copp/{pk}/modifier/")
    shot(ts, "copp", "03", "#motifs")
    shot(ts, "copp", "04", "#pieces")
    ts.goto(f"{B}/logement/copp/{pk}/")
    fermer_rappel(ts)
    shot(ts, "copp", "05", "#copp-actions")
    ts.goto(f"{B}/logement/envoi/copp/{pk}/")
    shot(ts, "copp", "06", "input[name=objet]", top=True)
    ca = page(nav, "chef_mds1")
    ca.goto(B + "/logement/papier-economise/")
    shot(ca, "copp", "07", "#papier", top=True)
    nav.close()
