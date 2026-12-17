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


# logement/models/m_reglement_fsl.py
"""Règlement intérieur du FSL d'un gestionnaire, saisi en administration.

Chaque gestionnaire (Département, Métropole…) a son règlement, révisé souvent : on garde chaque version avec sa date
d'effet, et une demande se lit avec le règlement en vigueur le jour où elle a été créée.
Sans règlement saisi, CID garde son comportement d'origine (listes de logement/services/fsl.py).
Rien n'est bloquant : CID compare la demande au règlement et prévient l'agent, l'instance du FSL décide.
"""

from django.db import models

from .m_fsl import DemandeFSL, GestionnaireFSL


class ReglementFSL(models.Model):
    TABLEAU, PARTS, UC, AUCUN = "TABLEAU", "PARTS", "UC", "AUCUN"
    METHODES = [
        (TABLEAU, "Plafond selon le nombre de personnes du foyer"),
        (PARTS, "Quotient : ressources ÷ nombre de parts"),
        (UC, "Unités de consommation : ressources ÷ UC"),
        (AUCUN, "Pas de plafond (appréciation de l'instance)"),
    ]
    PERIODES = [("MOIS", "Mois précédant la demande"), ("MOY3", "Moyenne des 3 derniers mois"),
                ("FAVORABLE", "Le plus favorable des deux")]
    RAV_AUCUN, RAV_UC, RAV_PERSONNE = "AUCUN", "UC_JOUR", "PERSONNE_JOUR"
    RAV_MODES = [(RAV_AUCUN, "Pas de reste à vivre"), (RAV_UC, "Par unité de consommation et par jour"),
                 (RAV_PERSONNE, "Par adulte et par enfant, par jour")]

    gestionnaire = models.ForeignKey(GestionnaireFSL, on_delete=models.CASCADE, related_name="reglements")
    nom_fonds = models.CharField("Nom du fonds", max_length=80, default="FSL",
                                 help_text="Ex. « FSL », « Fonds unifié logement (FUL) ».")
    version = models.CharField(max_length=60, blank=True, help_text="Ex. « délibération du 23 mai 2022 ».")
    date_effet = models.DateField("En vigueur à partir du")
    actif = models.BooleanField(default=True)

    # Ressources
    methode_ressources = models.CharField("Plafond de ressources", max_length=10, choices=METHODES, default=AUCUN)
    bareme_ressources = models.JSONField(
        "Barème de ressources", default=dict, blank=True,
        help_text='Plafond par nombre de personnes : {"1": 1300, "2": 1600, "3": 1800, "supp": 200}. '
                  'Parts : {"premiere_personne": 1.2, "deuxieme_adulte": 0.3, "par_personne": 0.5, '
                  '"plafond_par_part": 1060}. UC : {"premier_adulte": 1, "plus_14_ans": 0.5, "moins_14_ans": 0.3, '
                  '"plafond_par_uc": 1500}. Montants mensuels en euros.')
    periode_ressources = models.CharField("Ressources prises en compte", max_length=10, choices=PERIODES,
                                          default="MOIS")
    ressources_exclues = models.CharField(
        "Ressources exclues", max_length=200, blank=True,
        help_text="Rappel affiché à l'agent. Ex. « AL/APL, ARS, AEEH, PCH, aides gracieuses ».")

    # Indicateurs
    taux_effort_avec_charges = models.BooleanField(
        "Taux d'effort charges comprises", default=True,
        help_text="Coché : (loyer + charges − AL) ÷ ressources. Décoché : (loyer − AL) ÷ ressources.")
    taux_effort_max = models.DecimalField("Taux d'effort maximum (%)", max_digits=5, decimal_places=2,
                                          null=True, blank=True)
    taux_effort_max_chauffage_inclus = models.DecimalField(
        "… si le chauffage est compris dans les charges (%)", max_digits=5, decimal_places=2, null=True, blank=True)
    reste_a_vivre_mode = models.CharField("Reste à vivre", max_length=15, choices=RAV_MODES, default=RAV_AUCUN)
    reste_a_vivre_min = models.DecimalField(
        "Reste à vivre minimum (€ par jour)", max_digits=7, decimal_places=2, null=True, blank=True,
        help_text="Par unité de consommation, ou par adulte selon le mode.")
    reste_a_vivre_min_enfant = models.DecimalField("… par enfant (€ par jour)", max_digits=7, decimal_places=2,
                                                   null=True, blank=True)

    # Prêts, garanties, équipements
    pret_duree_max_mois = models.PositiveSmallIntegerField("Prêt : durée maximale (mois)", null=True, blank=True)
    pret_mensualite_min = models.DecimalField("Prêt : mensualité minimale (€)", max_digits=7, decimal_places=2,
                                              null=True, blank=True)
    garanties = models.TextField(
        "Garanties de paiement proposées", blank=True,
        help_text="Une par ligne. Ex. « 12 mois sur 24 ». Vide : les choix livrés avec CID.")
    equipements = models.TextField(
        "Barème d'équipement", blank=True,
        help_text="Une ligne par équipement : « Réfrigérateur | 250 ». Vide : la liste livrée avec CID.")

    # Délais (rappels)
    delai_depot_acces_jours = models.PositiveSmallIntegerField(
        "Accès : demande au plus tard … jours après l'entrée dans les lieux", null=True, blank=True)
    delai_completer_jours = models.PositiveSmallIntegerField("Jours pour compléter un dossier", null=True,
                                                             blank=True)

    # Pièces (facultatif : remplace les listes livrées avec CID)
    AIDE_PIECES = ("Une pièce par ligne : « code | libellé » ou « code | libellé | condition » (conditions : prive, "
                   "garantie, equipements, concordat, surendettement, ccapex, ts, facultatif). Vide : la liste livrée.")
    pieces_acces = models.TextField("Pièces : accès", blank=True, help_text=AIDE_PIECES)
    pieces_maintien = models.TextField("Pièces : maintien", blank=True, help_text=AIDE_PIECES)
    pieces_fluides = models.TextField("Pièces : énergie et eau", blank=True, help_text=AIDE_PIECES)

    # Règles locales facultatives
    seuil_instruction_administrative = models.DecimalField(
        "Énergie, eau : instruction sans travailleur social jusqu'à (€)", max_digits=9, decimal_places=2,
        null=True, blank=True, help_text="Vide : pas d'instruction administrative dans ce règlement.")
    concordat = models.BooleanField("Concordat (convention de résorption de dette)", default=False)
    concordat_remise_min_pct = models.PositiveSmallIntegerField(
        "Concordat : remise minimale du bailleur (% de la dette)", null=True, blank=True)

    class Meta:
        verbose_name = "Règlement du FSL"
        verbose_name_plural = "Règlements du FSL"
        ordering = ["gestionnaire__nom", "-date_effet"]

    def __str__(self):
        return f"{self.nom_fonds} – {self.gestionnaire} (depuis le {self.date_effet:%d/%m/%Y})"

    @classmethod
    def en_vigueur(cls, gestionnaire, jour):
        """Version active la plus récente à cette date, ou None."""
        if gestionnaire is None:
            return None
        return (cls.objects.filter(gestionnaire=gestionnaire, actif=True, date_effet__lte=jour)
                .order_by("-date_effet", "-pk").prefetch_related("aides").first())


class AideFSL(models.Model):
    """Une aide du catalogue du règlement : son plafond, sa forme et sa fréquence."""
    TYPES = DemandeFSL.TYPES
    AUCUN, MONTANT, MOIS_LOYER, PAR_PERSONNES, PAR_TYPOLOGIE = "AUCUN", "MONTANT", "MOIS_LOYER", "PERSONNES", "TYPOLOGIE"
    PLAFONDS = [(AUCUN, "Pas de plafond"), (MONTANT, "Montant fixe"), (MOIS_LOYER, "Nombre de mois de loyer"),
                (PAR_PERSONNES, "Selon le nombre de personnes"), (PAR_TYPOLOGIE, "Selon la taille du logement (T1, T2…)")]
    SUBVENTION, PRET, MIXTE = "SUBVENTION", "PRET", "MIXTE"
    FORMES = [(SUBVENTION, "Subvention"), (PRET, "Prêt"), (MIXTE, "Prêt et subvention")]

    reglement = models.ForeignKey(ReglementFSL, on_delete=models.CASCADE, related_name="aides")
    type_aide = models.CharField("Type de demande", max_length=10, choices=TYPES, default=DemandeFSL.ACCES)
    code = models.SlugField(max_length=40, help_text="Court et sans espace. Ex. « depot_garantie ».")
    libelle = models.CharField("Libellé", max_length=120)
    ordre = models.PositiveSmallIntegerField(default=0)
    plafond_mode = models.CharField("Plafond", max_length=10, choices=PLAFONDS, default=AUCUN)
    plafond_montant = models.DecimalField("Montant (€)", max_digits=9, decimal_places=2, null=True, blank=True)
    plafond_mois = models.DecimalField("Mois de loyer", max_digits=4, decimal_places=1, null=True, blank=True)
    plafond_table = models.JSONField(
        "Tableau", default=dict, blank=True,
        help_text='Par personnes : {"1": 300, "2": 320, "supp": 20}. Par taille : {"T1": 70, "T2": 85, "T5": 150}.')
    loyer_hors_charges = models.BooleanField("Mois de loyer hors charges", default=True)
    forme = models.CharField(max_length=10, choices=FORMES, default=SUBVENTION)
    part_subvention_pct = models.PositiveSmallIntegerField(
        "Part de subvention (%)", null=True, blank=True, help_text="Pour « prêt et subvention ». Ex. 50.")
    montant_min = models.DecimalField("Montant minimum (€)", max_digits=9, decimal_places=2, null=True, blank=True)
    delai_entre_mois = models.PositiveSmallIntegerField(
        "Une aide au plus tous les … mois", null=True, blank=True)
    cumul_max = models.DecimalField("Cumul maximum (€)", max_digits=9, decimal_places=2, null=True, blank=True)
    cumul_periode_mois = models.PositiveSmallIntegerField("… sur … mois glissants", null=True, blank=True)

    class Meta:
        verbose_name = "Aide du règlement FSL"
        verbose_name_plural = "Aides du règlement (catalogue)"
        ordering = ["type_aide", "ordre", "pk"]
        constraints = [models.UniqueConstraint(fields=["reglement", "code"], name="aide_fsl_code_unique")]

    def __str__(self):
        return self.libelle
