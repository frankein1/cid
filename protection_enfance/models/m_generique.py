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

# protection_enfance/models/m_generique.py
"""
Socle commun du module protection de l'enfance (IP aujourd'hui, ASE demain) :
numérotation départementale (D + code du département, ex. D04-00000001) et journal des actions.
Repris de l'embryon (NumeroCounter, generate_numero, HistoriqueAction).
"""
from django.conf import settings
from django.db import models, transaction


class NumeroCounter(models.Model):
    """Compteur pour générer des numéros (ex. D04-00000001) de façon atomique, un compteur par préfixe."""
    prefix = models.CharField(max_length=10, unique=True, default='IP')
    last_value = models.BigIntegerField(default=0)

    def __str__(self):
        return f"{self.prefix}-{self.last_value}"


def prefixe_departement():
    """« D » + code du département (Administration → Identité du Département), ex. D04 ; « IP » s'il n'est pas réglé."""
    from core.identite import identite
    code = (identite().code or '').strip().upper()
    return f"D{code}" if code else "IP"


def generate_numero(prefix=None):
    """Génère atomiquement un numéro PREFIXE-xxxxxxxx (jamais deux fois le même). Préfixe par défaut : celui du
    Département."""
    prefix = prefix or prefixe_departement()
    with transaction.atomic():
        counter, _ = NumeroCounter.objects.select_for_update().get_or_create(prefix=prefix)
        counter.last_value += 1
        counter.save(update_fields=['last_value'])
        return f"{prefix}-{counter.last_value:08d}"


class HistoriqueAction(models.Model):
    """Journal de TOUT ce qui se passe sur une IP (traçabilité, prévention des vices de procédure)."""
    information = models.ForeignKey('protection_enfance.InformationPreoccupante',
                                    related_name='historique_actions', on_delete=models.CASCADE)
    action = models.CharField(max_length=200)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    commentaire = models.TextField(blank=True)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-date', '-id')
        verbose_name = "Historique d'action"
        verbose_name_plural = "Historiques d'actions"

    def __str__(self):
        return f"{self.information.numero} - {self.action} - {self.date:%d/%m/%Y}"


class TypeDanger(models.Model):
    """
    Référentiel des types de danger (modifiable dans l'administration, sans toucher au code).
    Désactiver un type plutôt que le supprimer : les IP qui l'utilisent le gardent.
    """
    code = models.SlugField(max_length=40, unique=True)
    libelle = models.CharField("Libellé", max_length=150)
    ordre = models.PositiveSmallIntegerField(default=100)
    actif = models.BooleanField(default=True)

    class Meta:
        ordering = ('ordre', 'libelle')
        verbose_name = "Type de danger"
        verbose_name_plural = "Types de danger"

    def __str__(self):
        return self.libelle
