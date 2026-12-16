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

# core/vocabulaire.py
"""
Les mots du Département (voir core/models/m_vocabulaire.py), avec leurs articles.

Dans un gabarit : {{ vocab.structure }} → « MDS » ; {{ vocab.structure.le }} → « la MDS » ou « le CMS » ou « l'EDS » ;
{{ vocab.structure.du }} → « de la MDS », « du CMS », « de l'EDS » ; {{ vocab.structure.au }} → « à la MDS », « au CMS ».
Une majuscule devant (Le, Du, Au…) donne la même chose avec une capitale.
En Python : from core.vocabulaire import vocab ; vocab().structure.le
Gardé en cache une minute, comme l'identité ; enregistrer la fiche vide le cache.
"""

from dataclasses import dataclass

from django.core.cache import cache
from django.db import DatabaseError

CLE_CACHE = "cid_vocabulaire"
VOYELLES = set("AEIOUYÀÂÉÈÊËÎÏÔÛÙaeiouyàâéèêëîïôûù")


def _cap(texte):
    return texte[:1].upper() + texte[1:]


@dataclass(frozen=True)
class Terme:
    """Un mot et son genre. str(terme) donne le mot seul."""
    mot: str
    feminin: bool = False

    def __str__(self):
        return self.mot

    @property
    def _elision(self):
        return self.mot[:1] in VOYELLES

    @property
    def le(self):
        return f"l'{self.mot}" if self._elision else f"{'la' if self.feminin else 'le'} {self.mot}"

    @property
    def du(self):
        if self._elision:
            return f"de l'{self.mot}"
        return f"de la {self.mot}" if self.feminin else f"du {self.mot}"

    @property
    def au(self):
        if self._elision:
            return f"à l'{self.mot}"
        return f"à la {self.mot}" if self.feminin else f"au {self.mot}"

    @property
    def un(self):
        return f"{'une' if self.feminin else 'un'} {self.mot}"

    @property
    def ce(self):
        if self.feminin:
            return f"cette {self.mot}"
        return f"cet {self.mot}" if self._elision else f"ce {self.mot}"

    @property
    def aucun(self):
        return f"{'aucune' if self.feminin else 'aucun'} {self.mot}"

    @property
    def tout_le(self):
        return f"toute {self.le}" if self.feminin else f"tout {self.le}"

    @property
    def e(self):
        """Accord : « rattaché{{ vocab.structure.e }} »."""
        return "e" if self.feminin else ""

    # mêmes formes, en début de phrase
    Le = property(lambda self: _cap(self.le))
    Du = property(lambda self: _cap(self.du))
    Au = property(lambda self: _cap(self.au))
    Un = property(lambda self: _cap(self.un))
    Ce = property(lambda self: _cap(self.ce))
    Aucun = property(lambda self: _cap(self.aucun))
    Tout_le = property(lambda self: _cap(self.tout_le))
    Mot = property(lambda self: _cap(self.mot))


@dataclass(frozen=True)
class Vocabulaire:
    structure: Terme
    structure_long: Terme
    controle: Terme
    payeur: Terme
    service_logement: Terme
    reglement: Terme
    collectivite: Terme = Terme("Département", False)
    decideur: Terme = Terme("Président du Conseil départemental", False)


DEFAUT = Vocabulaire(
    structure=Terme("MDS", True),
    structure_long=Terme("Maison départementale de la solidarité", True),
    controle=Terme("service de contrôle des aides", False),
    payeur=Terme("paierie départementale", True),
    service_logement=Terme("service logement", False),
    reglement=Terme("règlement départemental d'aide sociale", False),
)


def _lire():
    try:
        from core.models import VocabulaireTerritoire
        f = VocabulaireTerritoire.objects.filter(pk=1).first()
    except DatabaseError:  # table pas encore créée (installation, migrations en cours)
        f = None
    if f is None:
        return DEFAUT
    return Vocabulaire(
        structure=Terme(f.structure or DEFAUT.structure.mot, f.structure_feminin),
        structure_long=Terme(f.structure_long or DEFAUT.structure_long.mot, f.structure_feminin),
        controle=Terme(f.controle or DEFAUT.controle.mot, f.controle_feminin),
        payeur=Terme(f.payeur or DEFAUT.payeur.mot, f.payeur_feminin),
        service_logement=Terme(f.service_logement or DEFAUT.service_logement.mot, f.service_logement_feminin),
        reglement=Terme(f.reglement or DEFAUT.reglement.mot, False),
        collectivite=Terme(f.collectivite or DEFAUT.collectivite.mot, f.collectivite_feminin),
        decideur=Terme(f.decideur or DEFAUT.decideur.mot, f.decideur_feminin),
    )


def vocab():
    valeur = cache.get(CLE_CACHE)
    if valeur is None:
        valeur = _lire()
        cache.set(CLE_CACHE, valeur, 60)
    return valeur


def oublier_vocabulaire():
    cache.delete(CLE_CACHE)
