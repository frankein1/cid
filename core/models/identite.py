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

# core/models/identite.py
"""
Identité du Département qui utilise CID : nom, direction, logo, code du département, support.

Une seule fiche, saisie en administration. Elle sert au site (pied de page, page de connexion)
et aux courriers PDF. Le logo est gardé en base : il survit aux redémarrages d'un hébergement sans disque.
Champ vide : CID prend la valeur par défaut des réglages (voir cid/settings.py, « IDENTITÉ DU DÉPARTEMENT »).
"""

from django.db import models


class IdentiteDepartement(models.Model):
    nom = models.CharField("Nom du Département", max_length=150, blank=True,
                           help_text="Tel qu'il doit figurer sur le site et les courriers, ex. « Département de … ». "
                                     "Vide : « Département d… ».")
    direction = models.CharField("Direction", max_length=200, blank=True,
                                 help_text="Ligne sous le nom sur les courriers, ex. « Direction de l'action sociale ».")
    code = models.CharField("Code du département", max_length=3, blank=True,
                            help_text="Ex. 13, 2A, 974. Sert à l'alerte « demandeur hors département » "
                                      "et à l'import data·inclusion.")
    courriel_support = models.EmailField("Courriel du support informatique", blank=True,
                                         help_text="Affiché sur la page de connexion. Vide : aucun courriel affiché.")
    logo = models.BinaryField(editable=False, null=True, blank=True)
    type_logo = models.CharField(max_length=30, blank=True, editable=False)
    date_maj = models.DateTimeField("Mise à jour", auto_now=True)

    class Meta:
        verbose_name = "Identité du Département"
        verbose_name_plural = "Identité du Département"

    def __str__(self):
        return self.nom or "Identité du Département"

    @property
    def a_un_logo(self):
        return bool(self.logo)

    def save(self, *args, **kwargs):
        self.pk = 1  # une seule fiche
        super().save(*args, **kwargs)
        from core.identite import oublier_identite
        oublier_identite()
