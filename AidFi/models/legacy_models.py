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

"""
FICHIER pour anciennes migrations AidFi (0005 spécifiquement)
Migration 0005 référence EXACTEMENT ces fonctions
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
import uuid, os

MAX_FILE_MB = getattr(settings, 'AIDFI_MAX_FILE_MB', 5)

def validate_file_size(file):
    """Migration 0005 référence cette fonction."""
    if file.size > MAX_FILE_MB * 1024 * 1024:
        raise ValidationError(f"File > {MAX_FILE_MB}MB")

def aide_piece_upload_path(instance, filename):
    """Migration 0005 référence CETTE fonction EXACTE."""
    ext = filename.split('.')[-1].lower()
    date_str = timezone.now().strftime('%Y_%m_%d')
    random_str = uuid.uuid4().hex[:8]
    base_name = f"{date_str}_{random_str}.{ext}"
    return os.path.join('pieces_aidfi', 'legacy', base_name)
