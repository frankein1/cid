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

# planning/models_referent.py
"""
Référent social : qui reçoit une personne déjà connue (règles dans planning/referent.py).

Chaque Département règle son organisation en administration (ParametresReferent) :
- référent exclusif ou simplement prioritaire ;
- qui peut changer le référent ;
- astreintes d'urgence et critères d'urgence rappelés à l'accueil.
Par défaut, CID garde le fonctionnement historique (référent prioritaire, astreintes désactivées).
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


class ParametresReferent(models.Model):
    """Règles du référent social (une seule ligne)."""
    PRIORITAIRE, EXCLUSIF = 'PRIORITAIRE', 'EXCLUSIF'
    MODES = [
        (PRIORITAIRE, "Prioritaire : les créneaux du référent sont proposés en premier, les autres restent possibles"),
        (EXCLUSIF, "Exclusif : une personne connue n'est reçue que par son référent ; en son absence, le cadre décide"),
    ]
    CADRE, TOUT_AGENT = 'CADRE', 'TOUT_AGENT'
    QUI_CHANGE = [(CADRE, "Le cadre seulement"), (TOUT_AGENT, "Tout agent qui peut modifier la fiche")]

    mode = models.CharField("Rôle du référent", max_length=12, choices=MODES, default=PRIORITAIRE)
    qui_change = models.CharField("Qui peut changer le référent", max_length=12, choices=QUI_CHANGE,
                                  default=TOUT_AGENT)
    astreintes = models.BooleanField(
        "Astreintes d'urgence", default=False,
        help_text="Le cadre fixe des journées ou demi-journées d'astreinte : l'accueil peut y placer, en urgence, "
                  "une personne dont le référent n'est pas disponible")
    criteres_urgence = models.TextField(
        "Critères d'urgence", blank=True,
        help_text="Rappelés à l'accueil quand il coche « urgence » (ex. : expulsion imminente, absence de ressources…)")

    class Meta:
        verbose_name = "Règles du référent social"
        verbose_name_plural = "Règles du référent social"

    def __str__(self):
        return "Règles du référent social"

    @classmethod
    def get(cls):
        return cls.objects.get_or_create(pk=1)[0]

    @property
    def exclusif(self):
        return self.mode == self.EXCLUSIF


class HistoriqueReferent(models.Model):
    """Chaque changement de référent : qui, quand, pourquoi (par=None : CID lui-même, ex. 1er RDV reçu)."""
    beneficiaire = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.CASCADE,
                                     related_name='historique_referents')
    ancien = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                               related_name='+')
    nouveau = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='+')
    motif = models.CharField(max_length=255)
    par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                            related_name='+')
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']
        verbose_name = "Changement de référent"
        verbose_name_plural = "Historique des référents"


class AbsenceReferent(models.Model):
    """Absence longue d'un agent, déclarée par le cadre : ses personnes passent par la file du cadre."""
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='absences_referent')
    debut = models.DateField()
    retour_prevu = models.DateField(null=True, blank=True, help_text="Vide : date de retour inconnue")
    motif = models.CharField(max_length=150, blank=True, help_text="Sans détail médical")
    declaree_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                     related_name='+')
    declaree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-debut']
        verbose_name = "Absence longue d'un référent"
        verbose_name_plural = "Absences longues des référents"

    def __str__(self):
        fin = f" au {self.retour_prevu:%d/%m/%Y}" if self.retour_prevu else ""
        return f"{self.agent} absent(e) du {self.debut:%d/%m/%Y}{fin}"

    def couvre(self, jour):
        return self.debut <= jour and (self.retour_prevu is None or jour < self.retour_prevu)


class Astreinte(models.Model):
    """Journée ou demi-journée d'astreinte d'urgence fixée par le cadre."""
    mds = models.ForeignKey('mds.MDS', on_delete=models.CASCADE, related_name='astreintes')
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='astreintes')
    date = models.DateField()
    heure_debut = models.TimeField()
    heure_fin = models.TimeField()
    fixee_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+')

    class Meta:
        ordering = ['date', 'heure_debut']
        verbose_name = "Astreinte d'urgence"
        verbose_name_plural = "Astreintes d'urgence"

    def __str__(self):
        return f"{self.agent} – {self.date:%d/%m/%Y} {self.heure_debut:%H:%M}-{self.heure_fin:%H:%M}"


class DemandeCadre(models.Model):
    """
    Demande de RDV qui attend la décision du cadre (référent absent, ou RDV pris chez un autre agent).
    Le cadre désigne un agent (urgence) ou met la personne en attente du retour de son référent.
    """
    ACCUEIL, RDV_SOCIAL, RDV_INSERTION = 'ACCUEIL', 'RDV_SOCIAL', 'RDV_INSERTION'
    ORIGINES = [(ACCUEIL, "Accueil ou téléphone"), (RDV_SOCIAL, "RDV social en ligne"),
                (RDV_INSERTION, "rdv-insertion")]
    A_TRAITER, AGENT_DESIGNE, ATTENTE_RETOUR, CLOSE = 'A_TRAITER', 'AGENT_DESIGNE', 'ATTENTE_RETOUR', 'CLOSE'
    STATUTS = [(A_TRAITER, "À traiter"), (AGENT_DESIGNE, "Agent désigné"),
               (ATTENTE_RETOUR, "En attente du retour du référent"), (CLOSE, "Close")]
    OUVERTS = (A_TRAITER, AGENT_DESIGNE, ATTENTE_RETOUR)

    beneficiaire = models.ForeignKey('beneficiaire.Beneficiaire', on_delete=models.CASCADE,
                                     related_name='demandes_cadre')
    mds = models.ForeignKey('mds.MDS', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    referent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='+')
    origine = models.CharField(max_length=15, choices=ORIGINES)
    detail = models.CharField(max_length=255, blank=True)
    creneau = models.ForeignKey('planning.CreneauRdv', on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='demandes_cadre', help_text="RDV déjà pris, s'il y en a un")
    creee_le = models.DateTimeField(auto_now_add=True)
    creee_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='+')
    statut = models.CharField(max_length=15, choices=STATUTS, default=A_TRAITER)
    agent_designe = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='demandes_designees')
    decision = models.CharField(max_length=255, blank=True)
    decide_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='+')
    decide_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['statut', 'creee_le']
        verbose_name = "Demande en attente du cadre"
        verbose_name_plural = "File d'attente du cadre"

    def __str__(self):
        return f"{self.beneficiaire} – {self.get_origine_display()} – {self.get_statut_display()}"

    def decider(self, statut, par, agent=None, decision=""):
        self.statut, self.agent_designe, self.decision = statut, agent, decision[:255]
        self.decide_par, self.decide_le = par, timezone.now()
        self.save()
