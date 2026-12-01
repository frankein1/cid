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
ged/signals.py — GED V2 CORE-DITAS
Traçabilité automatique & nettoyage SeaweedFS
"""

import logging
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from .models import (
    DocumentGED,
    DocumentVersion,
    HistoriqueDocument,
)
from .storage import SeaweedFSStorage

logger = logging.getLogger(__name__)

@receiver(post_save, sender=DocumentGED)
def trace_document_creation(sender, instance, created, **kwargs):
    if created:
        HistoriqueDocument.objects.create(
            document=instance,
            action="CREATION_DOCUMENT",
            utilisateur=instance.uploaded_by,
            commentaire="Création du document GED",
        )

@receiver(post_save, sender=DocumentVersion)
def trace_document_version(sender, instance, created, **kwargs):
    """
    Trace la création d’une version de document.
    """
    if created:
        HistoriqueDocument.objects.create(
            document=instance.document,
            action="CREATION_VERSION",
            utilisateur=instance.cree_par,
            commentaire=f"Ajout de la version v{instance.numero}"
        )

@receiver(post_delete, sender=DocumentVersion)
def cleanup_seaweedfs_on_delete(sender, instance, **kwargs):
    """
    SUPPRESSION PHYSIQUE CENTRALISÉE SeaweedFS
    Une version = un fichier = un fid
    """
    if not instance.seaweedfs_id:
        return

    try:
        storage = SeaweedFSStorage()
        if storage.exists(instance.seaweedfs_id):
            storage.delete(instance.seaweedfs_id)
            logger.info(
                f"SeaweedFS purge OK fid={instance.seaweedfs_id}"
            )
    except Exception as e:
        logger.error(
            f"ERREUR PURGE SeaweedFS fid={instance.seaweedfs_id} : {e}"
        )



@receiver(post_delete, sender=DocumentGED)
def cleanup_fichier_v1_on_delete(sender, instance, **kwargs):
    """
    Documents créés par create_from_buffer (pièces d'aides, pièces jointes de la messagerie, courriers…) :
    leur fichier n'est référencé que par DocumentGED.seaweedfs_id, sans DocumentVersion. Sans ce nettoyage,
    supprimer le document laissait le fichier dans le stockage (pCloud sur Render).
    Les fichiers des versions sont purgés par cleanup_seaweedfs_on_delete (versions supprimées en cascade).
    """
    fid = instance.seaweedfs_id
    if not fid or DocumentVersion.objects.filter(seaweedfs_id=fid).exists():
        return
    try:
        storage = SeaweedFSStorage()
        if storage.exists(fid):
            storage.delete(fid)
            logger.info(f"Purge du fichier du document supprimé OK fid={fid}")
    except Exception as e:
        logger.error(f"ERREUR purge du fichier du document supprimé fid={fid} : {e}")
