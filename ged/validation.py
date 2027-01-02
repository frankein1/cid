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

# ged/validation.py
"""Règles de dépôt d'un fichier dans la GED (taille, extension), communes au formulaire GED et à la messagerie."""
import os

# Jamais acceptées, même si un type de document les autorisait par erreur (exécutables, scripts, pages web)
INTERDITES = {"exe", "bat", "cmd", "com", "msi", "scr", "ps1", "vbs", "js", "jar", "sh", "php", "py", "html", "htm",
              "svg", "hta", "dll", "lnk"}


# Premiers octets attendus : un fichier renommé (page web en « .pdf ») est refusé
_ZIP, _OLE = (b"PK\x03\x04",), (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1",)
SIGNATURES = {
    "pdf": (b"%PDF-",), "jpg": (b"\xff\xd8\xff",), "jpeg": (b"\xff\xd8\xff",), "png": (b"\x89PNG\r\n\x1a\n",),
    "gif": (b"GIF87a", b"GIF89a"), "tif": (b"II*\x00", b"MM\x00*"), "tiff": (b"II*\x00", b"MM\x00*"),
    "docx": _ZIP, "xlsx": _ZIP, "pptx": _ZIP, "odt": _ZIP, "ods": _ZIP, "zip": _ZIP, "doc": _OLE, "xls": _OLE,
}


def contenu_conforme(fichier):
    """Le contenu correspond-il à l'extension ? (vrai si l'extension n'a pas de signature connue)"""
    ext = os.path.splitext(getattr(fichier, "name", "") or "")[1].lower().lstrip(".")
    attendues = SIGNATURES.get(ext)
    if not attendues:
        return True
    fichier.seek(0)
    debut = fichier.read(1024)
    fichier.seek(0)
    if ext == "pdf":                                   # des octets parasites avant l'en-tête sont tolérés par la norme
        return attendues[0] in debut
    return debut.startswith(attendues)


def extensions(type_doc):
    """Extensions autorisées d'un type, normalisées (« .PDF » et « pdf » valent « pdf »)."""
    return [str(e).strip().lower().lstrip(".") for e in (type_doc.extensions_autorisees or []) if str(e).strip()]


def erreurs_fichier(fichier, type_doc):
    """Liste des raisons de refuser ce fichier pour ce type de document (vide = accepté)."""
    nom = getattr(fichier, "name", "") or ""
    ext = os.path.splitext(nom)[1].lower().lstrip(".")
    erreurs = []
    if not getattr(fichier, "size", 0):
        erreurs.append(f"« {nom} » est vide.")
    if fichier.size and type_doc.taille_max_mb and fichier.size > type_doc.taille_max_mb * 1024 * 1024:
        erreurs.append(f"« {nom} » est trop volumineux (maximum {type_doc.taille_max_mb} Mo).")
    autorisees = extensions(type_doc)
    if not ext or ext in INTERDITES or (autorisees and ext not in autorisees):
        erreurs.append(f"« {nom} » : extension {('.' + ext) if ext else '(aucune)'} non autorisée"
                       + (f" (autorisées : {', '.join(autorisees)})." if autorisees else "."))
    elif getattr(fichier, "size", 0) and not contenu_conforme(fichier):
        erreurs.append(f"« {nom} » n'est pas un vrai fichier .{ext} : son contenu ne correspond pas à son extension.")
    return erreurs
