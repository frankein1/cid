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


# core/utils/arrondissements.py
"""Paris, Lyon et Marseille sont découpées en arrondissements : un code postal = un arrondissement.

Sert à rattacher une adresse au bon secteur (MDS, opérateur ASELL…) quand le secteur est décrit par arrondissement.
Les codes INSEE des arrondissements sont différents des codes postaux : Marseille 1er = 13001 (postal) = 13201 (INSEE).
Paris 16e a deux codes postaux (75016 et 75116).
"""

import re
from dataclasses import dataclass

# ville (normée), motif du code postal, numéro d'arrondissement à partir du code postal, code INSEE
VILLES = {
    "PARIS": (re.compile(r"75(0(0[1-9]|1[0-9]|20)|116)"), lambda cp: 16 if cp == "75116" else int(cp[-2:]),
              lambda n: f"751{n:02d}"),
    "LYON": (re.compile(r"6900[1-9]"), lambda cp: int(cp[-1]), lambda n: f"6938{n}"),
    "MARSEILLE": (re.compile(r"130(0[1-9]|1[0-6])"), lambda cp: int(cp[-2:]), lambda n: f"132{n:02d}"),
}


@dataclass(frozen=True)
class Arrondissement:
    ville: str      # « PARIS », « LYON », « MARSEILLE »
    numero: int
    insee: str

    def libelles(self):
        """Toutes les façons courantes de l'écrire (normées en majuscules) : « MARSEILLE 1ER », « MARSEILLE 1 »…"""
        n = self.numero
        return {f"{self.ville} {n}", f"{self.ville} {n}E", f"{self.ville} {n}ER", f"{self.ville} {n}EME", self.insee}


def arrondissement(code_postal):
    """Arrondissement d'un code postal de Paris, Lyon ou Marseille ; None ailleurs."""
    cp = (code_postal or "").strip()
    for ville, (motif, numero, insee) in VILLES.items():
        if motif.fullmatch(cp):
            n = numero(cp)
            return Arrondissement(ville, n, insee(n))
    return None


def ville_a_arrondissements(ville_normee):
    """« PARIS », « LYON » ou « MARSEILLE » si la ville (normée) en est une, sinon ''."""
    return ville_normee if ville_normee in VILLES else ""
