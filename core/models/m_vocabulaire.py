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

# core/models/m_vocabulaire.py
"""
Vocabulaire du Département : comment il appelle ses structures et ses services.

Selon les Départements on dit « MDS », « UAGAF », « paierie », « Service Logement », ou bien « CMS », « CDAS », « EDS »,
« service financier »… Une seule fiche, saisie en administration. Les écrans et les courriers lisent ces mots
au lieu de les avoir écrits en dur. Le genre sert aux articles : « la MDS », « le CMS », « l'EDS ».
"""

from django.db import models


class VocabulaireTerritoire(models.Model):
    structure = models.CharField(
        "Nom court des structures de proximité", max_length=40, default="MDS",
        help_text="Ex. MDS, CMS, CDAS, EDS, MDSI, UTAS, « maison de la solidarité »…")
    structure_long = models.CharField(
        "Nom complet", max_length=150, default="Maison départementale de la solidarité",
        help_text="Ex. « Centre médico-social », « Espace départemental des solidarités ».")
    structure_feminin = models.BooleanField(
        "Féminin", default=True, help_text="Coché : « la MDS ». Décoché : « le CMS ».")
    controle = models.CharField(
        "Service qui contrôle les aides financières avant paiement", max_length=80,
        default="service de contrôle des aides", help_text="Ex. UAGAF, « service des aides financières ».")
    controle_feminin = models.BooleanField("Féminin", default=False)
    payeur = models.CharField(
        "Qui paie les aides", max_length=80, default="paierie départementale",
        help_text="Ex. « paierie », « service financier », « payeur départemental ».")
    payeur_feminin = models.BooleanField("Féminin", default=True)
    service_logement = models.CharField(
        "Service logement du Département", max_length=80, default="service logement",
        help_text="Ex. « Service Logement », « direction de l'habitat ».")
    service_logement_feminin = models.BooleanField("Féminin", default=False)
    collectivite = models.CharField(
        "Collectivité", max_length=80, default="Département",
        help_text="Ex. « Département », « Métropole », « Collectivité de Corse », « Collectivité européenne d'Alsace ».")
    collectivite_feminin = models.BooleanField("Féminin", default=False)
    decideur = models.CharField(
        "Qui décide (titre)", max_length=120, default="Président du Conseil départemental",
        help_text="Ex. « Présidente du Conseil départemental », « Président de la Métropole », "
                  "« Président du Conseil exécutif de Corse ».")
    decideur_feminin = models.BooleanField("Féminin", default=False, help_text="Coché : « à la Présidente ».")
    reglement = models.CharField(
        "Nom du règlement d'aide sociale", max_length=120, default="règlement départemental d'aide sociale",
        help_text="Cité dans les rappels de l'administration (« voir votre … »).")
    date_maj = models.DateTimeField("Mise à jour", auto_now=True)

    class Meta:
        verbose_name = "Vocabulaire du Département"
        verbose_name_plural = "Vocabulaire du Département"

    def __str__(self):
        return "Vocabulaire du Département"

    def save(self, *args, **kwargs):
        self.pk = 1  # une seule fiche
        super().save(*args, **kwargs)
        from core.vocabulaire import oublier_vocabulaire
        oublier_vocabulaire()
