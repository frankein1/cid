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

Le dépôt ne contient aucun logo de collectivité. Le logo est déposé en administration
(Identité du Département) ou, à défaut, désigné par la variable d'environnement CID_DEPARTEMENT_LOGO ;
sans l'un ni l'autre, un cadre « Espace logo » réserve sa place.
"""

import io
import os

from django.conf import settings
from reportlab.lib.utils import ImageReader

from core.identite import identite


def nom_departement():
    return identite().nom


def direction_departement():
    return identite().direction


def image_logo():
    """Le logo du Département pour reportlab, ou None s'il n'est pas configuré."""
    fiche = identite()
    if fiche.logo:
        return ImageReader(io.BytesIO(fiche.logo))
    chemin = (settings.CID_DEPARTEMENT_LOGO or "").strip()
    return chemin if chemin and os.path.exists(chemin) else None


def dessiner_logo(canvas, x, y, largeur, hauteur):
    """Dessine le logo dans le cadre (x, y = coin bas gauche), ou un cadre « Espace logo »."""
    image = image_logo()
    if image:
        try:
            canvas.drawImage(image, x, y, width=largeur, height=hauteur,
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
