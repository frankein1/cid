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

# planning/views_referent.py
"""Page du cadre : file d'attente (référent absent, RDV pris ailleurs), absences longues, astreintes d'urgence."""
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_time
from django.views.decorators.http import require_POST

from beneficiaire.models import Beneficiaire

from . import referent as regles
from .models_referent import (
    AbsenceReferent,
    Astreinte,
    DemandeCadre,
    ParametresReferent,
)

User = get_user_model()


def _mds(user):
    return getattr(user, 'mds_principale', None)


def _refus(request):
    messages.error(request, "Page réservée au cadre.")
    return redirect('planning:calendrier_rdv')


def _agents(mds):
    qs = User.objects.filter(is_active=True)
    return (qs.filter(mds_principale=mds) if mds else qs).order_by('last_name', 'first_name')


@login_required
def page_cadre(request):
    if not regles.est_cadre(request.user):
        return _refus(request)
    mds = _mds(request.user)
    aujourd_hui = timezone.localdate()
    demandes = DemandeCadre.objects.filter(statut__in=DemandeCadre.OUVERTS).select_related(
        'beneficiaire', 'referent', 'agent_designe', 'creneau')
    absences = AbsenceReferent.objects.select_related('agent').exclude(retour_prevu__lte=aujourd_hui)
    astreintes = Astreinte.objects.filter(date__gte=aujourd_hui).select_related('agent', 'mds')
    if mds and not request.user.is_superuser:
        demandes = demandes.filter(mds=mds)
        absences = absences.filter(agent__mds_principale=mds)
        astreintes = astreintes.filter(mds=mds)
    demandes = list(demandes)
    for d in demandes:
        d.referent_revenu = d.statut == DemandeCadre.ATTENTE_RETOUR and not regles.absence(d.referent)
    return render(request, 'planning/referent_cadre.html', {
        'demandes': demandes, 'absences': absences, 'astreintes': astreintes[:60], 'agents': _agents(mds),
        'parametres': ParametresReferent.get(), 'mds': mds,
    })


@login_required
@require_POST
def decider(request, pk):
    if not regles.est_cadre(request.user):
        return _refus(request)
    d = get_object_or_404(DemandeCadre, pk=pk)
    action = request.POST.get('action')
    texte = request.POST.get('decision', '').strip()
    if action == 'designer':
        agent = User.objects.filter(pk=request.POST.get('agent')).first()
        if not agent:
            messages.error(request, "Choisissez l'agent qui recevra la personne.")
            return redirect('planning:referent_cadre')
        d.decider(DemandeCadre.AGENT_DESIGNE, request.user, agent, texte)
        if d.creneau and d.creneau.agent_id != agent.pk:
            d.creneau.agent = agent
            d.creneau.save(update_fields=['agent'])
            d.decider(DemandeCadre.CLOSE, request.user, agent, texte or f"RDV confié à {agent.get_full_name()}")
        messages.success(request, f"{d.beneficiaire} : {agent.get_full_name() or agent} désigné(e).")
    elif action == 'attendre':
        d.decider(DemandeCadre.ATTENTE_RETOUR, request.user, None, texte)
        messages.success(request, f"{d.beneficiaire} : en attente du retour du référent.")
    elif action == 'clore':
        d.decider(DemandeCadre.CLOSE, request.user, d.agent_designe, texte)
        messages.success(request, f"{d.beneficiaire} : demande close.")
    return redirect('planning:referent_cadre')


@login_required
@require_POST
def absence_ajouter(request):
    if not regles.est_cadre(request.user):
        return _refus(request)
    agent = User.objects.filter(pk=request.POST.get('agent')).first()
    debut = parse_date(request.POST.get('debut') or '')
    retour = parse_date(request.POST.get('retour_prevu') or '')
    if not agent or not debut or (retour and retour <= debut):
        messages.error(request, "Absence incomplète : agent, début, et retour prévu après le début.")
    else:
        AbsenceReferent.objects.create(agent=agent, debut=debut, retour_prevu=retour,
                                       motif=request.POST.get('motif', '')[:150], declaree_par=request.user)
        messages.success(request, f"Absence de {agent.get_full_name() or agent} enregistrée.")
    return redirect('planning:referent_cadre')


@login_required
@require_POST
def absence_terminer(request, pk):
    if not regles.est_cadre(request.user):
        return _refus(request)
    a = get_object_or_404(AbsenceReferent, pk=pk)
    a.retour_prevu = max(timezone.localdate(), a.debut + timedelta(days=1))
    a.save(update_fields=['retour_prevu'])
    messages.success(request, f"Retour de {a.agent.get_full_name() or a.agent} enregistré.")
    return redirect('planning:referent_cadre')


@login_required
@require_POST
def astreinte_ajouter(request):
    if not regles.est_cadre(request.user):
        return _refus(request)
    agent = User.objects.filter(pk=request.POST.get('agent')).first()
    jour = parse_date(request.POST.get('date') or '')
    debut, fin = parse_time(request.POST.get('heure_debut') or ''), parse_time(request.POST.get('heure_fin') or '')
    mds = _mds(request.user) or getattr(agent, 'mds_principale', None)
    if not (agent and jour and debut and fin and debut < fin and mds):
        messages.error(request, "Astreinte incomplète : agent, date, heures de début et de fin.")
    else:
        Astreinte.objects.create(mds=mds, agent=agent, date=jour, heure_debut=debut, heure_fin=fin,
                                 fixee_par=request.user)
        messages.success(request, f"Astreinte du {jour:%d/%m/%Y} enregistrée.")
    return redirect('planning:referent_cadre')


@login_required
@require_POST
def astreinte_supprimer(request, pk):
    if not regles.est_cadre(request.user):
        return _refus(request)
    get_object_or_404(Astreinte, pk=pk).delete()
    messages.success(request, "Astreinte retirée.")
    return redirect('planning:referent_cadre')


@login_required
@require_POST
def transmettre_cadre(request, beneficiaire_id):
    """Accueil : la personne a un référent absent (ou aucun créneau) : la demande part dans la file du cadre."""
    b = get_object_or_404(Beneficiaire, pk=beneficiaire_id)
    if not b.peut_etre_vu_par(request.user):
        messages.error(request, "Accès non autorisé à ce bénéficiaire.")
        return redirect('planning:calendrier_rdv')
    regles.transmettre(b, DemandeCadre.ACCUEIL, request.POST.get('detail', ''), par=request.user)
    messages.success(request, "Demande transmise au cadre.")
    return redirect('beneficiaire:detail_beneficiaire', code_interne=b.code_interne)
