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
# core/phonetique.py
"""Clé phonétique simplifiée pour le français : deux orthographes qui se prononcent pareil donnent la même clé.
Frederik, Frédéric, Frederick, Frédérique → « FREDERIK » ; Mickaël, Michaël, Mikael → « MIKAEL ».

Elle sert à proposer des « orthographes proches » quand on cherche un usager. Ce n'est pas une identification :
l'agent vérifie toujours la date de naissance. Les clés sont enregistrées sur l'usager (champs indexés), la
recherche reste donc rapide quelle que soit la taille de la base."""
import re
import unicodedata

# Remplacements appliqués dans l'ordre (du plus long au plus court)
_REGLES = [
    (r"ph", "f"), (r"sch", "ch"), (r"ch(?=[lr])", "k"), (r"^chae", "kae"), (r"(?<=i)chae", "kae"), (r"qu", "k"), (r"q", "k"), (r"ck", "k"), (r"cc(?=[eiy])", "ks"), (r"cc", "k"),
    (r"c(?=[eiy])", "s"), (r"ch", "§"), (r"c", "k"), (r"gu(?=[eiy])", "g"), (r"g(?=[eiy])", "j"),
    (r"ge(?=[aou])", "j"), (r"th", "t"), (r"h", ""), (r"§", "ch"), (r"w", "v"), (r"y", "i"), (r"z", "s"),
    (r"x", "ks"), (r"eau", "o"), (r"au", "o"), (r"ai|ei", "e"), (r"(?<=[aeiou])s(?=[aeiou])", "z"),
    (r"[ae][nm](?=[^aeiou]|$)", "an"), (r"(ai|ei|i|u)[nm](?=[^aeiou]|$)", "in"),
]


def sans_accents(texte):
    return "".join(c for c in unicodedata.normalize("NFD", texte or "") if unicodedata.category(c) != "Mn")


def cle(texte):
    """Clé phonétique d'un nom ou d'un prénom (les mots composés sont accolés : « Jean-Pierre » → « JEANPIER »)."""
    s = re.sub(r"[^a-z]", "", sans_accents(texte).lower().replace("œ", "oe").replace("æ", "ae"))
    if not s:
        return ""
    s = re.sub(r"(.)\1+", r"\1", s)                 # lettres doublées
    for motif, rempl in _REGLES:
        s = re.sub(motif, rempl, s)
    s = re.sub(r"(.)\1+", r"\1", s)
    s = re.sub(r"ier$", "i", s)                      # Garnier, Garnié
    s = re.sub(r"(e|es|s|t|ts|d|ds|x)$", "", s) or s  # finales muettes
    s = re.sub(r"(.)\1+", r"\1", s)
    return s.upper()[:40]


def chiffres(telephone):
    """Numéro de téléphone réduit à ses 9 derniers chiffres (+33 6…, 06 …, 06.…, 0033… se comparent)."""
    d = re.sub(r"\D", "", telephone or "")
    return d[-9:] if len(d) >= 9 else d


def norme(texte):
    """Forme comparable d'un texte libre (ville, adresse) : sans accents, en minuscules, sans tirets, espaces ni
    ponctuation. « Port-de-Bouc », « port de bouc » et « portdebouc » donnent « portdebouc »."""
    t = unicodedata.normalize("NFKD", texte or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", t.lower())
