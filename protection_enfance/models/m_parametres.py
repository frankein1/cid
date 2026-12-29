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

# protection_enfance/models/m_parametres.py
"""Choix locaux des mesures de protection. Les règles légales sont dans normes.py : elles ne se règlent pas ici."""
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from protection_enfance import normes


def _au_plus(code, valeur):
    maxi = normes.valeur(code, timezone.localdate())
    if not 1 <= valeur <= maxi:
        raise ValidationError(f"De 1 à {maxi} mois ({normes.version_applicable(code, timezone.localdate()).article}).")


def limite_administrative(valeur):
    _au_plus('DUREE_ADMINISTRATIVE', valeur)


def limite_ppe(valeur):
    _au_plus('PPE', valeur)


def limite_rapport(valeur):
    _au_plus('RAPPORT', valeur)


class ParametresEnfance(models.Model):
    """Paramètres uniques (une seule ligne : ParametresEnfance.courant()). Un choix local précise la loi, il ne la
    dépasse jamais : contrôlé à la saisie, à l'import CSV et dans les calculs."""
    duree_aed_mois = models.PositiveSmallIntegerField(
        "AED : durée proposée (mois)", default=12, validators=[limite_administrative],
        help_text="Selon votre règlement d'aide sociale (ex. : 6, 8 ou 12 mois).")
    duree_tisf_mois = models.PositiveSmallIntegerField(
        "TISF : durée proposée (mois)", default=3, validators=[limite_administrative],
        help_text="Selon votre règlement d'aide sociale.")
    delai_ppe_mois = models.PositiveSmallIntegerField(
        "Projet pour l'enfant : délai local, plus court que la loi (mois)", null=True, blank=True,
        validators=[limite_ppe], help_text="Vide : délai légal.")
    rapport_mois = models.PositiveSmallIntegerField(
        "Rapport de situation : rythme local, plus fréquent que la loi (mois)", null=True, blank=True,
        validators=[limite_rapport], help_text="Vide : rythme légal.")
    alerte_jours = models.PositiveSmallIntegerField(
        "Alerte avant une échéance (jours)", default=60,
        help_text="Les échéances apparaissent en orange à partir de ce nombre de jours, en rouge une fois dépassées.")

    class Meta:
        verbose_name = "Paramètres des mesures de protection"
        verbose_name_plural = "Paramètres des mesures de protection"

    def __str__(self):
        return "Paramètres des mesures de protection"

    @classmethod
    def courant(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
