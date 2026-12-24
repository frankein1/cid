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

# docs/aide/outils/captures_hebergement.py
"""
Captures de la fiche « Hébergement d'urgence », sur la base de démonstration fraîchement réinitialisée.
Voir _commun.py.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _commun import B, fermer_rappel, lancer, page, shot  # noqa: E402

F = "hebergement-urgence"


def dossier(pg, nom, statut="ouverts"):
    pg.goto(B + f"/logement/hebergement/?statut={statut}")
    pg.goto(B + pg.locator(f"tr:has-text('{nom}') a").first.get_attribute("href"))


with sync_playwright() as p:
    nav = lancer(p)
    ts = page(nav, "as1_mds1")
    ts.goto(B + "/beneficiaire/FAM4-NOL/")
    shot(ts, F, "01", "#hebergement-nouveau")
    ts.goto(B + "/logement/hebergement/")
    shot(ts, F, "02", "#hebergement-liste", top=True)
    dossier(ts, "VIDAL")
    shot(ts, F, "03", "#hebergement-demarches", top=True)
    shot(ts, F, "04", "#hebergement-fiches")
    dossier(ts, "CHERIF")
    ts.goto(B + ts.locator("#hebergement-fiches li a").first.get_attribute("href"))
    fermer_rappel(ts)
    shot(ts, F, "05", "#fiche-personnes", top=True)
    cadre = page(nav, "chef_mds1")
    cadre.goto(ts.url)
    fermer_rappel(cadre)
    shot(cadre, F, "06", "#fiche-visa", top=True)
    dossier(ts, "AMRANI")
    shot(ts, F, "07", "#hebergement-echeance", top=True)
    shot(ts, F, "08", "#hebergement-prise-en-charge", top=True)
    cadre.goto(B + "/logement/hebergement/statistiques/")
    shot(cadre, F, "09", "#hebergement-stats", top=True)
    nav.close()
