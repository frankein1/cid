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

# AidFi/services/secours_adultes.py
"""Secours aux adultes (RDAS 6-5) : éligibilité, plafond annuel et montant d'urgence."""
from datetime import date
from decimal import Decimal

from django.db.models import Q, Sum
from django.utils import timezone

from beneficiaire.models import LienFamilial
from AidFi.models.m_referentiel import ParametresAides


def age_a(personne, a_la_date):
    naissance = personne.date_naissance
    return a_la_date.year - naissance.year - ((a_la_date.month, a_la_date.day) < (naissance.month, naissance.day))


def enfants_au_foyer(beneficiaire, a_la_date):
    """Personnes liées par un lien « Enfant » qui vivent au foyer et dont le lien est actif."""
    liens = LienFamilial.objects.filter(
        Q(personne_a=beneficiaire) | Q(personne_b=beneficiaire), type_lien='ENFANT', vit_au_foyer=True,
    ).filter(Q(date_fin__isnull=True) | Q(date_fin__gte=a_la_date))
    ids = set()
    for lien in liens.select_related('personne_a', 'personne_b'):
        autre = lien.personne_b if lien.personne_a_id == beneficiaire.pk else lien.personne_a
        if autre.pk != beneficiaire.pk:
            ids.add(autre.pk)
    from beneficiaire.models import Beneficiaire
    return Beneficiaire.objects.filter(pk__in=ids)


def eligibilite(beneficiaire, a_la_date=None):
    """(True, '') si éligible, sinon (False, motif)."""
    a_la_date = a_la_date or timezone.localdate()
    minimum = ParametresAides.actuels().secours_age_minimum
    if age_a(beneficiaire, a_la_date) < minimum:
        return False, f"L'usager a moins de {minimum} ans : le secours aux adultes n'est pas ouvert."
    for enfant in enfants_au_foyer(beneficiaire, a_la_date):
        if age_a(enfant, a_la_date) < minimum:
            return False, (f"Un enfant de moins de {minimum} ans vit au foyer : le ménage ne relève pas du "
                           "secours aux adultes.")
    return True, ""


def total_accorde_annee(beneficiaire, annee):
    from AidFi.models.m_secours import DemandeSecoursAdulte
    total = DemandeSecoursAdulte.objects.filter(
        beneficiaire=beneficiaire, statut='ACCORDEE', date_decision__year=annee,
    ).aggregate(t=Sum('montant_accorde'))['t']
    return Decimal(total or 0)


def controle_demande(beneficiaire, montant, a_la_date=None):
    """
    Liste des points bloquants pour une nouvelle demande (vide si la demande peut être instruite).
    Les paramètres manquants bloquent : ils viennent de la délibération, jamais d'une valeur en dur.
    """
    a_la_date = a_la_date or timezone.localdate()
    params = ParametresAides.actuels()
    erreurs = []
    ok, motif = eligibilite(beneficiaire, a_la_date)
    if not ok:
        erreurs.append(motif)
    if params.secours_montant_urgence is None or params.secours_plafond_annuel is None:
        erreurs.append("Montant d'urgence ou plafond annuel non paramétré : à saisir dans l'administration "
                       "(Paramètres des aides financières).")
        return erreurs
    if montant > params.secours_plafond_annuel:
        erreurs.append(f"Le montant demandé dépasse le plafond annuel ({params.secours_plafond_annuel} €).")
    deja = total_accorde_annee(beneficiaire, a_la_date.year)
    if deja + montant > params.secours_plafond_annuel:
        erreurs.append(f"Plafond annuel atteint : {deja} € déjà accordés cette année, plafond "
                       f"{params.secours_plafond_annuel} €.")
    return erreurs


def montant_urgence():
    return ParametresAides.actuels().secours_montant_urgence
