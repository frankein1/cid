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
# AidFi/models/m_referentiel.py
"""
Référentiel d'aide à la décision des AFASE et paramètres des aides financières.

Rien n'est écrit en dur dans le code : les seuils, montants indicatifs et conditions viennent de la note
de service en vigueur et sont saisis (ou importés) dans l'administration de CID. Tant qu'un paramètre
est vide, l'alerte ou l'indication correspondante n'est simplement pas affichée.
"""
from django.db import models


class ParametresAides(models.Model):
    """Paramètres uniques (une seule ligne) : seuils de la note de service en vigueur."""
    reference_note = models.CharField("Note de service en vigueur", max_length=200, blank=True,
                                      help_text="Ex. : numéro et date de la note.")
    seuil_montant_controle = models.DecimalField(
        "Montant au-delà duquel le contrôle UAGAF est renforcé (€)", max_digits=8, decimal_places=2,
        null=True, blank=True)
    seuil_nb_aides_12_mois = models.PositiveSmallIntegerField(
        "Nombre d'AFASE accordées sur 12 mois à partir duquel le contrôle est renforcé", null=True, blank=True)
    rav_seuil_accord = models.DecimalField(
        "Soutien alimentaire : reste à vivre en dessous duquel l'aide peut être accordée (€/jour/personne)",
        max_digits=6, decimal_places=2, null=True, blank=True)
    rav_seuil_parentalite = models.DecimalField(
        "Soutien alimentaire : reste à vivre au-dessus duquel l'aide relève seulement du soutien à la parentalité",
        max_digits=6, decimal_places=2, null=True, blank=True)
    participation_famille_pct = models.PositiveSmallIntegerField(
        "Participation minimale de la famille (%)", null=True, blank=True,
        help_text="Rappel affiché au cadre (sauf versement à un tiers, au centime près).")
    fondement_juridique = models.TextField(
        "Fondement juridique (courriers de notification)", blank=True,
        default="Articles L.222-2 à L.222-4 du code de l'action sociale et des familles ; règlement départemental "
                "d'aide sociale.")
    texte_voies_recours = models.TextField(
        "Voies et délais de recours (courriers de notification)", blank=True,
        default="Vous pouvez contester cette décision dans un délai de deux mois à compter de sa notification : "
                "par un recours gracieux adressé au Président du Conseil départemental, ou par un recours contentieux "
                "devant le tribunal administratif territorialement compétent.")
    regie_montant_max = models.DecimalField(
        "Régie d'urgence : montant maximum (€)", max_digits=8, decimal_places=2, null=True, blank=True,
        help_text="Facultatif. Vide : seul le rappel « se conformer au maximum prévu par la note » s'affiche.")
    secours_age_minimum = models.PositiveSmallIntegerField(
        "Secours aux adultes : âge minimum (ans)", default=21,
        help_text="RDAS fiche 6-5 : personnes isolées dès 21 ans ; ménages sans enfant de moins de 21 ans à charge.")
    secours_montant_urgence = models.DecimalField(
        "Secours aux adultes : montant d'urgence (€)", max_digits=8, decimal_places=2, null=True, blank=True,
        help_text="Montant fixé par délibération (RDAS : 46 € en espèces par la régie). Obligatoire pour instruire.")
    cap_coupures = models.CharField(
        "CAP : coupures des chèques service (€)", max_length=60, default="10",
        help_text="Valeurs séparées par des points-virgules. RDAS fiche 6-6 : coupures de 10 €.")
    cap_plafond_fois_1 = models.DecimalField(
        "CAP : plafond par fois, 1 personne (€)",
        max_digits=8, decimal_places=2, null=True, blank=True)
    cap_plafond_annee_1 = models.DecimalField(
        "CAP : plafond par année civile, 1 personne (€)",
        max_digits=8, decimal_places=2, null=True, blank=True)
    cap_plafond_fois_2 = models.DecimalField(
        "CAP : plafond par fois, 2 personnes (€)",
        max_digits=8, decimal_places=2, null=True, blank=True)
    cap_plafond_annee_2 = models.DecimalField(
        "CAP : plafond par année civile, 2 personnes (€)",
        max_digits=8, decimal_places=2, null=True, blank=True)
    cap_plafond_fois_3 = models.DecimalField(
        "CAP : plafond par fois, 3 personnes et plus (€)",
        max_digits=8, decimal_places=2, null=True, blank=True)
    cap_plafond_annee_3 = models.DecimalField(
        "CAP : plafond par année civile, 3 personnes et plus (€)",
        max_digits=8, decimal_places=2, null=True, blank=True)
    masp_age_minimum = models.PositiveSmallIntegerField(
        "MASP : âge minimum (ans révolus)", default=18, help_text="RDAS fiche 6-4.")
    masp_duree_min_mois = models.PositiveSmallIntegerField(
        "MASP : durée minimale du contrat (mois)", default=6, help_text="RDAS fiche 6-4 : 6 mois à 2 ans.")
    masp_duree_max_mois = models.PositiveSmallIntegerField(
        "MASP : durée maximale du contrat (mois)", default=24, help_text="RDAS fiche 6-4 : 2 ans.")
    secours_plafond_annuel = models.DecimalField(
        "Secours aux adultes : plafond annuel par personne (€)", max_digits=8, decimal_places=2, null=True, blank=True,
        help_text="Fixé par délibération de la Commission permanente. Obligatoire pour instruire.")

    class Meta:
        verbose_name = "Paramètres des aides financières"
        verbose_name_plural = "Paramètres des aides financières"

    def __str__(self):
        return "Paramètres des aides financières" + (f" – {self.reference_note}" if self.reference_note else "")

    @classmethod
    def actuels(cls):
        return cls.objects.first() or cls()


class ReferentielMotifAFASE(models.Model):
    """Une ligne par motif d'accord (codes 1 à 13) : aides à mobiliser au préalable, conditions."""
    code = models.CharField("Code d'accord", max_length=2, unique=True)
    libelle = models.CharField("Motif", max_length=150)
    aides_prealables = models.TextField("Aides mobilisables au préalable", blank=True,
                                        help_text="Une aide par ligne : le travailleur social les coche.")
    conditions = models.TextField("Conditions d'attribution et montants indicatifs", blank=True)
    actif = models.BooleanField(default=True)

    class Meta:
        ordering = ('id',)
        verbose_name = "Motif du référentiel AFASE"
        verbose_name_plural = "Référentiel d'aide à la décision AFASE"

    def __str__(self):
        return f"{self.code} – {self.libelle}"

    @property
    def liste_aides(self):
        return [l.strip(" -•\t") for l in self.aides_prealables.splitlines() if l.strip(" -•\t")]


class MontantIndicatifAFASE(models.Model):
    """Montant indicatif d'un motif, selon le nombre d'enfants ou un autre critère (niveau scolaire…)."""
    motif = models.ForeignKey(ReferentielMotifAFASE, on_delete=models.CASCADE, related_name='montants')
    critere = models.CharField("Critère", max_length=100, help_text="Ex. : « 2 enfants », « collège », « par enfant ».")
    nb_enfants = models.PositiveSmallIntegerField(
        "Nombre d'enfants", null=True, blank=True,
        help_text="Pour un montant selon le nombre d'enfants ; la plus grande valeur vaut « et plus ».")
    montant = models.DecimalField("Montant (€)", max_digits=8, decimal_places=2)
    par_mois = models.BooleanField("Par mois", default=True)

    class Meta:
        ordering = ('motif', 'nb_enfants', 'id')
        verbose_name = "Montant indicatif"

    def __str__(self):
        return f"{self.motif.code} – {self.critere} : {self.montant} €"


class MotifRefusAFASE(models.Model):
    """Codes de refus et texte du courrier de notification correspondant (à saisir d'après la note)."""
    code = models.CharField("Code de refus", max_length=2, unique=True)
    libelle = models.CharField("Motif", max_length=150)
    texte_notification = models.TextField(
        "Texte du courrier de notification", blank=True,
        help_text="« {precision} » est remplacé par la précision saisie par le cadre (dispositif à solliciter, date…).")

    class Meta:
        ordering = ('id',)
        verbose_name = "Motif de refus AFASE"
        verbose_name_plural = "Motifs de refus AFASE (textes de notification)"

    def __str__(self):
        return f"{self.code} – {self.libelle}"


class DestinataireUAGAF(models.Model):
    """Adresse de l'UAGAF pour l'envoi des AFASE par mail. Saisie ou importée (CSV) dans l'administration."""
    nom = models.CharField("Service ou agent", max_length=200)
    email = models.EmailField("Adresse mail", unique=True)
    actif = models.BooleanField("Reçoit les envois", default=True)

    class Meta:
        ordering = ['nom']
        verbose_name = "Destinataire de l'UAGAF (envoi par mail)"
        verbose_name_plural = "Destinataires de l'UAGAF (envoi par mail)"

    def __str__(self):
        return f"{self.nom} <{self.email}>"
