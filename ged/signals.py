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

"""
ged/signals.py — suppression d'un document : ses fichiers sont effacés du stockage (ged/effacement.py).
Le dépôt est tracé par DocumentGED.create_from_buffer et add_new_version.
"""

from django.db.models.signals import post_delete
from django.dispatch import receiver

from .effacement import demander_effacement
from .models import DocumentGED, DocumentVersion


@receiver(post_delete, sender=DocumentVersion)
def effacer_fichier_de_la_version(sender, instance, **kwargs):
    """Une version = un fichier = un identifiant."""
    if instance.seaweedfs_id:
        demander_effacement(instance.seaweedfs_id)


@receiver(post_delete, sender=DocumentGED)
def effacer_fichier_v1(sender, instance, **kwargs):
    """
    Documents créés par create_from_buffer (pièces jointes de la messagerie, relation usager, saisines COPP…) :
    leur fichier n'est référencé que par DocumentGED.seaweedfs_id, sans DocumentVersion.
    """
    fid = instance.seaweedfs_id
    if fid and not DocumentVersion.objects.filter(seaweedfs_id=fid).exists():
        demander_effacement(fid)
