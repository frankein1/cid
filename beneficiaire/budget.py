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
# beneficiaire/budget.py
"""Budget du foyer : retrouver le budget en cours d'un foyer, et faire le lien avec le budget des demandes d'AFASE."""
from .models import LienFamilial
from .models_budget import BudgetFoyer


def membres_du_foyer(beneficiaire):
    """Personnes liées qui vivent au foyer de l'usager (liens enregistrés dans un sens ou dans l'autre)."""
    ids = set()
    for lien in (LienFamilial.objects.filter(personne_a=beneficiaire, vit_au_foyer=True)
                 | LienFamilial.objects.filter(personne_b=beneficiaire, vit_au_foyer=True)):
        ids.add(lien.personne_b_id if lien.personne_a_id == beneficiaire.pk else lien.personne_a_id)
    ids.discard(beneficiaire.pk)
    return ids


def foyer_meme_mds(beneficiaire):
    """Membres du foyer suivis par la même MDS : seuls leurs budgets sont partagés (une famille répartie entre deux
    MDS ne fait pas passer le budget établi dans l'une aux agents de l'autre)."""
    from .models import Beneficiaire
    return set(Beneficiaire.tous.filter(pk__in=membres_du_foyer(beneficiaire), mds_id=beneficiaire.mds_id)
               .values_list('pk', flat=True))


def budget_en_cours(beneficiaire):
    """Le budget le plus récent de l'usager ; à défaut, celui d'une personne de son foyer suivie par la même MDS."""
    propre = BudgetFoyer.objects.filter(beneficiaire=beneficiaire).first()
    if propre:
        return propre
    return BudgetFoyer.objects.filter(beneficiaire_id__in=foyer_meme_mds(beneficiaire)).first()


def dernier_budget_afase(beneficiaire):
    from AidFi.models import BudgetAFASE
    return (BudgetAFASE.objects.filter(demande__beneficiaire=beneficiaire).select_related('demande')
            .order_by('-demande__date_creation', '-pk').first())
