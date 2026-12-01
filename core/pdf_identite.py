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

# core/pdf_identite.py
"""
Identité du Département sur les courriers PDF : nom, direction et logo.

Le dépôt ne contient aucun logo de collectivité. Le logo vient du fichier désigné par la variable
d'environnement CID_DEPARTEMENT_LOGO ; sans elle, un cadre « Espace logo » réserve sa place.
"""

import os

from django.conf import settings


def nom_departement():
    return settings.CID_DEPARTEMENT_NOM


def direction_departement():
    return settings.CID_DEPARTEMENT_DIRECTION


def chemin_logo():
    """Chemin du logo du Département, ou None s'il n'est pas configuré (ou introuvable)."""
    chemin = (settings.CID_DEPARTEMENT_LOGO or "").strip()
    return chemin if chemin and os.path.exists(chemin) else None


def dessiner_logo(canvas, x, y, largeur, hauteur):
    """Dessine le logo dans le cadre (x, y = coin bas gauche), ou un cadre « Espace logo »."""
    chemin = chemin_logo()
    if chemin:
        try:
            canvas.drawImage(chemin, x, y, width=largeur, height=hauteur,
                             preserveAspectRatio=True, anchor="sw", mask="auto")
            return
        except Exception:
            pass  # image illisible : on réserve la place comme si aucun logo n'était configuré
    canvas.saveState()
    canvas.setStrokeColorRGB(0.6, 0.6, 0.6)
    canvas.setDash(3, 2)
    canvas.setLineWidth(0.5)
    canvas.rect(x, y, largeur, hauteur)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColorRGB(0.45, 0.45, 0.45)
    canvas.drawCentredString(x + largeur / 2, y + hauteur / 2 - 3, "Espace logo")
    canvas.restoreState()
