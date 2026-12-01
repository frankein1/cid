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

# AidFi/models/m_secours.py
"""
Secours aux adultes (RDAS, fiche 6-5) : personnes isolées dès 21 ans, ménages sans enfant de moins de 21 ans à charge.
Demande sur imprimé par un TS (évaluation charges / ressources, avis sur le montant), décision du cadre.
Montant d'urgence, âge minimum et plafond annuel : paramètres de l'administration (ParametresAides).
"""
from django.conf import settings
from django.db import models

from .m_generique import DemandeAide


class DemandeSecoursAdulte(DemandeAide):
    motivation = models.TextField("Situation et motif de la demande")
    evaluation_charges_ressources = models.TextField("Évaluation des charges et ressources")
    avis_ts_montant = models.TextField("Avis du travailleur social sur le montant")
    crise_exceptionnelle = models.BooleanField(
        "Crise exceptionnelle (montant majoré)", default=False,
        help_text="Le montant d'urgence peut être majoré en cas de crise exceptionnelle.")
    motif_majoration = models.TextField("Motif de la majoration", blank=True)

    # Décision
    montant_accorde = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    decide_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='decisions_secours_adultes')
    date_decision = models.DateTimeField(null=True, blank=True)
    motif_refus = models.TextField(blank=True)

    class Meta:
        verbose_name = "Demande de secours aux adultes"
        verbose_name_plural = "Demandes de secours aux adultes"

    def __str__(self):
        return f"SECOURS-{self.pk} – {self.beneficiaire.nom}"
