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

# docs/aide/outils/captures_fsl.py
"""
Captures de la fiche « FSL : aide à l'accès au logement », sur la base de démonstration fraîchement réinitialisée
(python manage.py init_demo --reinitialiser), sans formulaire officiel déposé (trame CID). Voir _commun.py.
Parcours : nouvelle demande pour FAM2-SOP (préremplie avec son budget), demande FAM5-SAR en attente du cadre, note du cadre.
"""
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _commun import B, lancer, page, pdf_en_image, shot  # noqa: E402

with sync_playwright() as p:
    nav = lancer(p)
    ts = page(nav, "as1_mds1")
    ts.goto(B + "/beneficiaire/FAM2-SOP/")
    shot(ts, "fsl-acces", "01", "#fsl-usager form")
    ts.locator("#fsl-usager button[value=ACCES]").click()
    ts.wait_for_load_state()
    shot(ts, "fsl-acces", "02", "#ressources")
    shot(ts, "fsl-acces", "03", "#pieces")
    # demande de FAM5 : pièces manquantes, avis du cadre demandé
    ts.goto(B + "/beneficiaire/FAM5-SAR/")
    ts.click("#fsl-usager li a:has-text('FSL – Accès')")
    ts.wait_for_load_state()
    ts.wait_for_url(re.compile(r"/fsl/\d+/")); fsl = re.search(r"/fsl/(\d+)/", ts.url).group(1)
    shot(ts, "fsl-acces", "04", "#fsl-pdf", top=True)
    pdf_en_image(ts.request.get(f"{B}/logement/fsl/{fsl}/dossier.pdf").body(), "fsl-acces", "05")
    ca = page(nav, "chef_mds1")
    ca.goto(f"{B}/logement/fsl/{fsl}/")
    ca.fill("textarea[name=note_cadre]", "Le bail est signé lundi ; il sera transmis dès réception (fictif).")
    shot(ca, "fsl-acces", "06", "button[value=cadre_accepte]")
    # énergie : demande instruite par un agent administratif (FAM5-SAR)
    ad = page(nav, "aa1_mds1")
    ad.goto(B + "/beneficiaire/FAM5-SAR/")
    ad.click("#fsl-usager li a:has-text('électricité')")
    ad.wait_for_load_state()
    shot(ad, "fsl-acces", "07", None, top=True)
    # maintien / concordat (FAM3-CLA)
    ts.goto(B + "/beneficiaire/FAM3-CLA/")
    ts.click("#fsl-usager li a:has-text('FSL – Maintien')")
    ts.wait_for_load_state()
    ts.goto(ts.url.rstrip("/") + "/modifier/")
    shot(ts, "fsl-acces", "08", "#maintien")
    # envoi : demande d'accès accordée de FAM2-SOP → on montre celle de FAM5 une fois visée (cadre) puis la page d'envoi
    ca.goto(f"{B}/logement/fsl/{fsl}/")
    ca.fill("textarea[name=note_cadre]", "Le bail est signé lundi ; il sera transmis dès réception (fictif).")
    ca.click("button[value=cadre_accepte]")
    ca.wait_for_load_state()
    ts.goto(f"{B}/logement/fsl/{fsl}/")
    shot(ts, "fsl-acces", "09", "#fsl-envoi")
    nav.close()
