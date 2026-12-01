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
