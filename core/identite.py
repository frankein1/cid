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

# core/identite.py
"""
Lecture de l'identité du Département : la fiche saisie en administration d'abord,
puis les réglages (variables d'environnement), puis les valeurs neutres par défaut.

Le résultat est gardé en cache une minute : le pied de page de chaque écran le lit.
Enregistrer la fiche en administration vide le cache.
"""

from dataclasses import dataclass

from django.conf import settings
from django.core.cache import cache
from django.db import DatabaseError

CLE_CACHE = "cid_identite_departement"
SIGNATURE_DEFAUT = "Pour le Président du Conseil départemental, et par délégation,"


@dataclass(frozen=True)
class Identite:
    nom: str
    direction: str
    code: str
    courriel_support: str
    logo: bytes | None
    type_logo: str
    signature_delegation: str = SIGNATURE_DEFAUT
    tribunaux: tuple = ()
    adresse_ars: str = ""

    @property
    def a_un_logo(self):
        return bool(self.logo)


def _lire():
    fiche = None
    try:
        from core.models import IdentiteDepartement
        fiche = IdentiteDepartement.objects.filter(pk=1).first()
    except DatabaseError:  # table pas encore créée (installation, migrations en cours)
        fiche = None
    return Identite(
        nom=(fiche and fiche.nom) or settings.CID_DEPARTEMENT_NOM,
        direction=(fiche and fiche.direction) or settings.CID_DEPARTEMENT_DIRECTION,
        code=(fiche and fiche.code) or settings.CID_DEPARTEMENT_CODE,
        courriel_support=(fiche and fiche.courriel_support) or settings.CID_SUPPORT_EMAIL,
        logo=bytes(fiche.logo) if fiche and fiche.logo else None,
        type_logo=(fiche and fiche.type_logo) or "",
        signature_delegation=(fiche and fiche.signature_delegation.strip()) or SIGNATURE_DEFAUT,
        tribunaux=tuple(l.strip() for l in ((fiche and fiche.tribunaux) or "").splitlines() if l.strip()),
        adresse_ars=((fiche and fiche.adresse_ars) or "").strip(),
    )


def identite():
    valeur = cache.get(CLE_CACHE)
    if valeur is None:
        valeur = _lire()
        cache.set(CLE_CACHE, valeur, 60)
    return valeur


def oublier_identite():
    cache.delete(CLE_CACHE)
