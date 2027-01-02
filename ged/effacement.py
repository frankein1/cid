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

# ged/effacement.py
"""
Effacement des fichiers de la GED dans le stockage.

Règle : la base fait foi. Un fichier n'est effacé qu'une fois la suppression du document validée en base
(sinon une suppression annulée perdrait le fichier), et un effacement manqué (stockage en panne) est gardé dans
FichierAEffacer puis réessayé : par `python manage.py entretien_ged`, et une fois par jour à la première connexion.
"""
import logging
from contextlib import contextmanager
from contextvars import ContextVar

from django.db import transaction
from django.db.models import F

from .storage import SeaweedFSStorage

logger = logging.getLogger(__name__)

_depots = ContextVar("ged_depots_en_cours", default=None)


def _effacer(fid):
    """Essaie d'effacer le fichier du stockage ; False si le stockage n'a pas répondu."""
    try:
        return SeaweedFSStorage().delete(fid)
    except Exception as e:                                       # noqa: BLE001 – l'effacement sera réessayé
        logger.error("GED : effacement de %s impossible : %r", fid, e)
        return False


def mettre_en_attente(fid):
    from .models import FichierAEffacer
    FichierAEffacer.objects.get_or_create(fid=fid)
    logger.warning("GED : fichier %s à effacer plus tard", fid)


def effacer_maintenant(fid):
    """Fichier que plus rien ne référence (dépôt annulé) : effacé tout de suite, sinon mis en attente."""
    if not _effacer(fid):
        mettre_en_attente(fid)


def _essayer(fid):
    from .models import FichierAEffacer
    attente = FichierAEffacer.objects.filter(fid=fid)
    if _effacer(fid):
        attente.delete()
        return True
    attente.update(essais=F("essais") + 1)
    logger.warning("GED : fichier %s non effacé, nouvel essai plus tard", fid)
    return False


def demander_effacement(fid):
    """Le document est supprimé : son fichier sera effacé quand la suppression sera validée en base."""
    from .models import FichierAEffacer
    FichierAEffacer.objects.get_or_create(fid=fid)     # annulé avec la suppression si la base l'annule
    transaction.on_commit(lambda: _essayer(fid), robust=True)


def reessayer(maximum=None):
    """Réessaie les effacements en attente. (effacés, restants). S'arrête après 3 échecs de suite."""
    from .models import FichierAEffacer
    faits = echecs = 0
    fids = FichierAEffacer.objects.order_by("essais", "demande_le").values_list("fid", flat=True)
    for fid in list(fids[:maximum] if maximum else fids):
        if _essayer(fid):
            faits, echecs = faits + 1, 0
        else:
            echecs += 1
            if echecs == 3:
                break
    return faits, FichierAEffacer.objects.count()


def noter_depot(fid):
    depots = _depots.get()
    if depots is not None:
        depots.append(fid)


@contextmanager
def depot_atomique():
    """
    transaction.atomic() pour les écrans qui déposent des fichiers : si l'opération est annulée, les fichiers
    déjà déposés sont aussi retirés du stockage (la base ne sait pas le faire).
    """
    depots = []
    jeton = _depots.set(depots)
    try:
        with transaction.atomic():
            yield
    except BaseException:
        for fid in depots:
            effacer_maintenant(fid)
        raise
    finally:
        _depots.reset(jeton)
    for fid in depots:
        noter_depot(fid)                               # dépôt imbriqué : l'opération qui englobe prend le relais
