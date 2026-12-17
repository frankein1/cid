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
"""
Les trois villes découpées en arrondissements municipaux (règle nationale, valable pour tout Département) :
Paris (75001 à 75020, plus 75116), Lyon (69001 à 69009) et Marseille (13001 à 13016).

Un code postal d'arrondissement désigne une partie de la ville : « 69003 » = « Lyon 3e » = INSEE 69383.
CID s'en sert pour savoir quelle MDS ou quel opérateur couvre une adresse.
"""
import re

# ville (normée, en majuscules) : (motif du code postal, préfixe INSEE de l'arrondissement, nombre d'arrondissements)
VILLES = {
    "PARIS": (r"75(0(0[1-9]|1\d|20)|116)", "751", 20),
    "LYON": (r"6900[1-9]", "6938", 9),
    "MARSEILLE": (r"130(0[1-9]|1[0-6])", "132", 16),
}


def arrondissement(code_postal):
    """(ville, numéro) pour un code postal d'arrondissement, sinon None. 75116 = Paris 16e."""
    cp = (code_postal or "").strip()
    for ville, (motif, _insee, _nb) in VILLES.items():
        if re.fullmatch(motif, cp):
            return ville, (16 if cp == "75116" else int(cp[-2:]))
    return None


def cles(code_postal):
    """Toutes les façons d'écrire l'arrondissement d'un code postal (« LYON 3 », « LYON 3E », INSEE 69383…).
    Vide si le code postal n'est pas celui d'un arrondissement."""
    trouve = arrondissement(code_postal)
    if not trouve:
        return set()
    ville, n = trouve
    _motif, insee, _nb = VILLES[ville]
    code_insee = f"{insee}{n:02d}" if len(insee) == 3 else f"{insee}{n}"
    return {code_insee} | {f"{ville} {n}{s}" for s in ("", "E", "ER", "EME")}
