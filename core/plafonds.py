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


# core/plafonds.py
"""Moteur commun « plafonds et fréquence » des aides (FSL et aides financières).

Les règlements disent tous la même chose avec d'autres chiffres :
  - un montant maximum par demande (« 230 € ») et parfois un minimum (« pas d'aide sous 50 € ») ;
  - un délai entre deux aides de même nature (« une fois tous les 12 mois ») ;
  - un cumul maximum sur une période glissante (« 3 000 € sur 24 mois », « 1 500 € sur 12 mois »).
Une Regle décrit cela ; controler() compare une demande à l'historique et renvoie des phrases d'alerte.
CID prévient, il ne bloque jamais : la décision appartient à l'instance qui attribue l'aide.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation


def montant(valeur):
    """Decimal à partir d'un nombre ou d'un texte saisi (« 1 200,50 ») ; 0 si vide ou illisible."""
    try:
        return Decimal(str(valeur if valeur not in (None, "") else 0).replace(",", ".").replace(" ", ""))
    except (InvalidOperation, ValueError):
        return Decimal(0)


def euros(valeur):
    v = montant(valeur)
    texte = f"{v:,.2f}".replace(",", " ").replace(".", ",")
    return texte.removesuffix(",00")


def mois_avant(jour, n):
    """La même date n mois plus tôt (le 31 devient le dernier jour du mois s'il n'existe pas)."""
    a, m = divmod(jour.year * 12 + jour.month - 1 - n, 12)
    m += 1
    for j in (jour.day, 30, 29, 28):
        try:
            return date(a, m, j)
        except ValueError:
            continue
    return date(a, m, 28)


@dataclass(frozen=True)
class Regle:
    libelle: str
    plafond: Decimal | None = None          # montant maximum pour une demande
    minimum: Decimal | None = None          # en dessous, le règlement n'intervient pas
    delai_entre_mois: int | None = None     # une aide de même nature au plus tous les N mois
    cumul_max: Decimal | None = None        # total maximum sur la période glissante…
    cumul_periode_mois: int | None = None   # … de N mois


def controler(regle, demande, historique=(), aujourd_hui=None):
    """Alertes pour un montant demandé.

    historique : aides déjà accordées de même nature, liste de (date, montant).
    """
    aujourd_hui = aujourd_hui or date.today()
    demande = montant(demande)
    nom = regle.libelle
    out = []
    if regle.plafond is not None and demande > regle.plafond:
        out.append(f"{nom} : {euros(demande)} € demandés pour un maximum de {euros(regle.plafond)} €.")
    if regle.minimum is not None and 0 < demande < regle.minimum:
        out.append(f"{nom} : {euros(demande)} € demandés, le règlement n'intervient pas sous {euros(regle.minimum)} €.")
    passees = [(j, montant(m)) for j, m in historique if j]
    if regle.delai_entre_mois:
        debut = mois_avant(aujourd_hui, regle.delai_entre_mois)
        recentes = sorted(j for j, _ in passees if j > debut)
        if recentes:
            out.append(f"{nom} : une aide a déjà été accordée le {recentes[-1]:%d/%m/%Y} ; le règlement en prévoit "
                       f"une au plus tous les {regle.delai_entre_mois} mois.")
    if regle.cumul_max is not None and regle.cumul_periode_mois:
        debut = mois_avant(aujourd_hui, regle.cumul_periode_mois)
        deja = sum((m for j, m in passees if j > debut), Decimal(0))
        if deja + demande > regle.cumul_max:
            out.append(f"{nom} : {euros(deja)} € déjà accordés sur les {regle.cumul_periode_mois} derniers mois ; "
                       f"avec cette demande, {euros(deja + demande)} € pour un maximum de {euros(regle.cumul_max)} €.")
    return out


def reste_disponible(regle, historique=(), aujourd_hui=None):
    """Ce qui reste sous le cumul glissant (None si la règle n'en a pas)."""
    if regle.cumul_max is None or not regle.cumul_periode_mois:
        return None
    debut = mois_avant(aujourd_hui or date.today(), regle.cumul_periode_mois)
    deja = sum((montant(m) for j, m in historique if j and j > debut), Decimal(0))
    return max(regle.cumul_max - deja, Decimal(0))


def repere(regle, demande, historique=(), aujourd_hui=None, complement=""):
    """Une ligne de l'encart « Repères du règlement » : {libelle, texte, etat} ; état ok, alerte ou info (rien demandé)."""
    demande = montant(demande)
    alertes = controler(regle, demande, historique, aujourd_hui)
    details = [f"{euros(demande)} €" if demande else "rien de demandé"]
    if regle.plafond is not None:
        details.append(f"maximum {euros(regle.plafond)} €")
    dispo = reste_disponible(regle, historique, aujourd_hui)
    if dispo is not None:
        details.append(f"reste {euros(dispo)} € sur {regle.cumul_periode_mois} mois")
    if complement:
        details.append(complement)
    # le dépassement du maximum se lit déjà dans « maximum … » : on n'ajoute que les autres raisons
    autres = [a.split(" : ", 1)[-1] for a in alertes if "demandés pour un maximum" not in a]
    return {"libelle": regle.libelle, "texte": " · ".join(details) + (" — " + " ".join(autres) if autres else ""),
            "etat": "info" if not demande else ("alerte" if alertes else "ok")}
