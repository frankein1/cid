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

# planning/referent.py
"""
Règles du référent social, communes à toutes les prises de RDV (accueil, téléphone, RDV social en ligne,
rdv-insertion). Réglages : planning.models_referent.ParametresReferent.

Mode « exclusif » :
- une personne qui a un référent n'est reçue que par lui ;
- référent en absence longue (déclarée par le cadre) : la demande part dans la file du cadre, qui désigne
  un agent (urgence) ou met la personne en attente du retour ;
- urgence : l'accueil peut placer la personne sur une astreinte fixée par le cadre ;
- le cadre peut toujours réserver chez qui il veut (il emporte la décision) ;
- une personne sans référent prend le premier créneau libre ; l'agent qui la reçoit devient son référent.
"""
from django.utils import timezone

from .models_referent import (
    AbsenceReferent,
    Astreinte,
    DemandeCadre,
    HistoriqueReferent,
    ParametresReferent,
)


def est_cadre(user):
    return bool(user and user.is_authenticated and (user.is_superuser or user.a_la_capacite('peut_valider')))


def absence(agent, jour=None):
    """Absence longue en cours pour cet agent ce jour-là (ou None)."""
    if agent is None:
        return None
    jour = jour or timezone.localdate()
    for a in AbsenceReferent.objects.filter(agent=agent, debut__lte=jour):
        if a.couvre(jour):
            return a
    return None


def en_astreinte(agent, jour, heure):
    return Astreinte.objects.filter(agent=agent, date=jour, heure_debut__lte=heure, heure_fin__gt=heure).exists()


def agent_designe(b):
    """Agent désigné par le cadre pour cette personne (demande encore ouverte), ou None."""
    d = (DemandeCadre.objects.filter(beneficiaire=b, statut=DemandeCadre.AGENT_DESIGNE)
         .exclude(agent_designe=None).order_by('-decide_le').first())
    return d.agent_designe if d else None


def verifier(b, agent, jour, heure, user, urgence=False):
    """
    Peut-on placer un RDV de la personne b avec cet agent ? Renvoie (True, "") ou (False, explication).
    """
    p = ParametresReferent.get()
    if not p.exclusif or b is None or not b.referent_mds_id or agent is None:
        return True, ""
    ref = b.referent_mds
    if agent.pk == ref.pk and not absence(ref, jour):
        return True, ""
    if est_cadre(user):
        return True, ""
    designe = agent_designe(b)
    if designe and designe.pk == agent.pk:
        return True, ""
    if urgence and p.astreintes and en_astreinte(agent, jour, heure):
        return True, ""
    abs_ = absence(ref, jour)
    if abs_:
        retour = f" (retour prévu le {abs_.retour_prevu:%d/%m/%Y})" if abs_.retour_prevu else ""
        return False, (f"Le référent, {ref.get_full_name() or ref}, est absent{retour}. "
                       "Transmettez la demande au cadre" + (" ou, en cas d'urgence, placez la personne sur une "
                                                            "astreinte" if p.astreintes else "") + ".")
    return False, (f"Cette personne a un référent : {ref.get_full_name() or ref}. Le RDV se prend dans son agenda"
                   + (" (ou sur une astreinte en cas d'urgence)" if p.astreintes else "") + ".")


def transmettre(b, origine, detail="", creneau=None, par=None):
    """Met la demande dans la file du cadre (sans doublon pour un même RDV ou une même demande ouverte)."""
    existante = DemandeCadre.objects.filter(beneficiaire=b, origine=origine, statut__in=DemandeCadre.OUVERTS)
    existante = existante.filter(creneau=creneau) if creneau else existante.filter(creneau__isnull=True)
    d = existante.first()
    if d:
        return d
    return DemandeCadre.objects.create(beneficiaire=b, mds=b.mds, referent=b.referent_mds, origine=origine,
                                       detail=detail[:255], creneau=creneau, creee_par=par)


def peut_changer(user):
    p = ParametresReferent.get()
    return est_cadre(user) if p.qui_change == ParametresReferent.CADRE else bool(user and user.is_authenticated)


def changer(b, nouveau, par, motif):
    """Change le référent et le trace. par=None : changement fait par CID lui-même."""
    if b.referent_mds_id == (nouveau.pk if nouveau else None):
        return False
    HistoriqueReferent.objects.create(beneficiaire=b, ancien=b.referent_mds, nouveau=nouveau, motif=motif[:255],
                                      par=par)
    b.referent_mds = nouveau
    b.save(update_fields=['referent_mds'])
    return True


def apres_rdv_avec(b, agent):
    """Un RDV a été placé chez l'agent désigné : la demande du cadre est close."""
    DemandeCadre.objects.filter(beneficiaire=b, statut=DemandeCadre.AGENT_DESIGNE, agent_designe=agent,
                                creneau__isnull=True).update(statut=DemandeCadre.CLOSE)


def creneaux_proposes(b, creneaux, user):
    """
    Créneaux de permanence à proposer pour b, avec la raison de l'affichage.
    Renvoie (créneaux du référent ou de l'agent désigné, créneaux d'astreinte, message, file_cadre_utile).
    """
    p = ParametresReferent.get()
    if not p.exclusif or not b.referent_mds_id or est_cadre(user):
        return list(creneaux), [], "", False
    ref = b.referent_mds
    designe = agent_designe(b)
    garder = {ref.pk} | ({designe.pk} if designe else set())
    principaux = [c for c in creneaux if c.agent_id in garder and not (c.agent_id == ref.pk and absence(ref, c.date))]
    astreintes = [c for c in creneaux if c.agent_id not in garder and p.astreintes
                  and en_astreinte(c.agent, c.date, c.heure_debut)] if p.astreintes else []
    abs_ = absence(ref)
    if abs_:
        msg = (f"Le référent, {ref.get_full_name() or ref}, est absent"
               + (f" jusqu'au {abs_.retour_prevu:%d/%m/%Y}" if abs_.retour_prevu else "") + " : le cadre décide.")
    else:
        msg = f"Personne suivie par {ref.get_full_name() or ref} : seuls ses créneaux sont proposés."
    if designe:
        msg += f" Le cadre a désigné {designe.get_full_name() or designe}."
    return principaux, astreintes, msg, bool(abs_) or not principaux
