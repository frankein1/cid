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
"""Délais des mesures de protection, réglables en administration (aucun délai écrit en dur dans les écrans)."""
from django.db import models


class ParametresEnfance(models.Model):
    """Paramètres uniques (une seule ligne : ParametresEnfance.courant())."""
    date_loi_2026 = models.DateField(
        "Loi « protection des enfants » (votée le 17/12/2026) applicable à partir du", null=True, blank=True,
        help_text="Vide tant que la loi n'est pas publiée au Journal officiel : CID garde les règles actuelles. Une fois "
                  "la date saisie, les mesures décidées à partir de ce jour suivent les nouvelles règles.")
    # Durées maximales
    duree_administrative_mois = models.PositiveSmallIntegerField(
        "Mesure administrative (AED, TISF, accueil provisoire) : durée maximale (mois)", default=12,
        help_text="Un an au plus, renouvelable (art. L. 223-5 du CASF).")
    duree_aed_mois = models.PositiveSmallIntegerField(
        "AED : durée proposée (mois)", default=12, help_text="Selon votre règlement d'aide sociale (ex. : 6, 8 ou 12 mois).")
    duree_tisf_mois = models.PositiveSmallIntegerField(
        "TISF : durée proposée (mois)", default=3, help_text="Selon votre règlement d'aide sociale.")
    duree_judiciaire_mois = models.PositiveSmallIntegerField(
        "Mesure judiciaire (AEMO, placement) : durée maximale (mois)", default=24,
        help_text="Deux ans, renouvelable (art. 375 du code civil).")
    duree_placement_jeune_mois = models.PositiveSmallIntegerField(
        "Loi de 2026 – placement d'un jeune enfant : durée maximale (mois)", default=12)
    age_placement_jeune = models.PositiveSmallIntegerField(
        "Loi de 2026 – jeune enfant : moins de (ans)", default=3,
        help_text="Âge au jour de la décision. Sert à la durée du placement et au rapport tous les six mois.")
    # Suivi
    delai_ppe_mois = models.PositiveSmallIntegerField("Projet pour l'enfant : à établir dans les (mois)", default=3)
    rapport_mois = models.PositiveSmallIntegerField("Rapport de situation : tous les (mois)", default=12)
    rapport_jeune_mois = models.PositiveSmallIntegerField("Rapport de situation, jeune enfant : tous les (mois)", default=6)
    age_rapport_jeune = models.PositiveSmallIntegerField(
        "Rapport de situation : jeune enfant, moins de (ans)", default=2, help_text="Avant la loi de 2026.")
    delai_entourage_mois = models.PositiveSmallIntegerField(
        "Loi de 2026 – accueil en urgence : évaluation de l'entourage dans les (mois)", default=3)
    preavis_departement_mois = models.PositiveSmallIntegerField(
        "Loi de 2026 – accueil hors du département : prévenir l'autre Département avant (mois)", default=1)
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

    def loi_2026(self, jour):
        """Les nouvelles règles s'appliquent-elles à une décision prise ce jour-là ?"""
        return bool(self.date_loi_2026 and jour and jour >= self.date_loi_2026)
