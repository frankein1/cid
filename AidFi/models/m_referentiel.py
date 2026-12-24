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

# AidFi/models/m_referentiel.py
"""
Référentiel d'aide à la décision des AFASE et paramètres des aides financières.

Rien n'est écrit en dur dans le code : les seuils, montants indicatifs et conditions viennent de la note
de service en vigueur et sont saisis (ou importés) dans l'administration de CID. Tant qu'un paramètre
est vide, l'alerte ou l'indication correspondante n'est simplement pas affichée.
"""
from django.core.exceptions import ValidationError
from django.db import models

from core.plafonds import Regle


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
        help_text="Selon votre règlement d'aide sociale (ex. : personnes isolées dès 21 ans ; ménages sans enfant de moins de 21 ans à charge).")
    secours_montant_urgence = models.DecimalField(
        "Secours aux adultes : montant d'urgence (€)", max_digits=8, decimal_places=2, null=True, blank=True,
        help_text="Montant fixé par votre règlement ou par délibération (ex. : 46 € en espèces par la régie). Obligatoire pour instruire.")
    cap_coupures = models.CharField(
        "CAP : coupures des chèques service (€)", max_length=60, default="10",
        help_text="Valeurs séparées par des points-virgules (ex. : coupures de 10 €), selon votre règlement.")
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
        "MASP : âge minimum (ans révolus)", default=18, help_text="Selon votre règlement d'aide sociale (MASP : 18 ans révolus).")
    masp_duree_min_mois = models.PositiveSmallIntegerField(
        "MASP : durée minimale du contrat (mois)", default=6, help_text="Selon votre règlement d'aide sociale (ex. : 6 mois à 2 ans).")
    masp_duree_max_mois = models.PositiveSmallIntegerField(
        "MASP : durée maximale du contrat (mois)", default=24, help_text="Selon votre règlement d'aide sociale (ex. : 2 ans).")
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


class PlafondAide(models.Model):
    """Une règle « plafonds et fréquence » d'une aide financière (moteur commun core/plafonds.py).

    CID compare et prévient, il ne bloque pas. Sans règle saisie, rien ne s'affiche.
    """
    AFASE, REGIE, SECOURS, CAP = "AFASE", "REGIE", "SECOURS_ADULTES", "CAP"
    AIDES = [(AFASE, "AFASE"), (REGIE, "Régie d'urgence"), (SECOURS, "Secours aux adultes"),
             (CAP, "Chèques service (CAP)")]

    aide = models.CharField("Aide", max_length=20, choices=AIDES, default=AFASE)
    motif = models.ForeignKey(
        ReferentielMotifAFASE, on_delete=models.CASCADE, null=True, blank=True, related_name="plafonds",
        verbose_name="Motif AFASE",
        help_text="Pour une règle propre à un motif (cantine, colonies…). Vide : toutes les demandes de cette aide.")
    libelle = models.CharField("Libellé", max_length=120, blank=True,
                               help_text="Affiché dans les repères. Vide : le nom de l'aide ou du motif.")
    plafond_montant = models.DecimalField(
        "Maximum par demande (€)", max_digits=9, decimal_places=2, null=True, blank=True,
        help_text="Pour une AFASE : montant mensuel × durée.")
    montant_min = models.DecimalField("Montant minimum (€)", max_digits=9, decimal_places=2, null=True, blank=True)
    delai_entre_mois = models.PositiveSmallIntegerField("Une aide au plus tous les … mois", null=True, blank=True)
    cumul_max = models.DecimalField("Cumul maximum (€)", max_digits=9, decimal_places=2, null=True, blank=True)
    cumul_periode_mois = models.PositiveSmallIntegerField("… sur … mois glissants", null=True, blank=True)
    actif = models.BooleanField(default=True)

    class Meta:
        ordering = ["aide", "motif", "pk"]
        verbose_name = "Plafond d'une aide financière"
        verbose_name_plural = "Plafonds et fréquence des aides financières"

    def __str__(self):
        return self.nom

    @property
    def nom(self):
        return self.libelle or (self.motif.libelle if self.motif else self.get_aide_display())

    def clean(self):
        if self.motif_id and self.aide != self.AFASE:
            raise ValidationError({"motif": "Le motif ne concerne que les AFASE."})
        if (self.cumul_max is None) != (not self.cumul_periode_mois):
            raise ValidationError({"cumul_max": "Indiquez à la fois le cumul maximum et sa période en mois."})
        if not (self.plafond_montant is not None or self.montant_min is not None or self.delai_entre_mois
                or self.cumul_max is not None):
            raise ValidationError("Renseignez au moins un maximum, un minimum, un délai ou un cumul.")

    def regle(self):
        return Regle(self.nom, self.plafond_montant, self.montant_min, self.delai_entre_mois, self.cumul_max,
                     self.cumul_periode_mois)
