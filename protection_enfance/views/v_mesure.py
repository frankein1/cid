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

# protection_enfance/views/v_mesure.py
"""Mesures de protection : liste et échéances, saisie, fiche, lieux d'accueil, suivi, renouvellement, fin, lien avec l'IP."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from protection_enfance.forms.f_mesure import FinForm, LieuAccueilForm, MesureForm, SuiviForm
from protection_enfance.models import MesureProtection, ParametresEnfance
from protection_enfance.models.m_mesure import (A_COMPLETER, AVEC_ACCUEIL, CAP_PIEF, CAP_PILOTER_ASE,
                                                CAP_REFERENT_ASE, EN_COURS, STATUTS_MESURE, TYPES)
from protection_enfance.services import mesures as services
from protection_enfance.services.mesures import MesureError
from protection_enfance.views.v_ip import get_ip


def acces_mesures(user):
    return user.is_superuser or any(user.a_la_capacite(c) for c in (CAP_PIEF, CAP_PILOTER_ASE, CAP_REFERENT_ASE))


def peut_creer(user):
    return user.is_superuser or user.a_la_capacite(CAP_PIEF) or user.a_la_capacite(CAP_PILOTER_ASE)


def _refus(texte="Accès réservé aux personnes en charge de cette mesure."):
    return HttpResponseForbidden(texte)


def _mesure(numero):
    return get_object_or_404(MesureProtection.objects.select_related(
        'enfant', 'mds', 'referent', 'ip', 'precedente', 'cree_par').prefetch_related('accueils', 'suivis'), numero=numero)


@login_required
def mesure_liste(request):
    user = request.user
    if not acces_mesures(user):
        return _refus("Module réservé aux inspecteurs, aux cadres et aux référents des mesures.")
    base = MesureProtection.visibles_par(user)
    p = ParametresEnfance.courant()
    # Échéances calculées une fois pour toutes les mesures en cours visibles : compteurs et filtre
    niveaux = {}
    en_cours = base.filter(statut=EN_COURS).select_related('enfant', 'precedente').prefetch_related(
        'suivis', 'precedente__suivis')
    confies = set()
    for m in en_cours:
        if m.type_mesure in AVEC_ACCUEIL:
            confies.add(m.enfant_id)
        prochaines = services.echeances(m, p=p)
        niveaux[m.pk] = prochaines[0].niveau if prochaines else 'ok'
    compteurs = {'en_cours': len(niveaux), 'confies': len(confies),
                 'a_completer': base.filter(statut=A_COMPLETER).count(),
                 'proche': sum(n == 'proche' for n in niveaux.values()),
                 'retard': sum(n == 'retard' for n in niveaux.values())}

    qs = base.select_related('enfant', 'mds', 'referent', 'precedente').prefetch_related(
        'accueils', 'suivis', 'precedente__suivis')
    statut, type_mesure = request.GET.get('statut', 'ouvertes'), request.GET.get('type', '')
    alerte, q = request.GET.get('alerte', ''), (request.GET.get('q') or '').strip()
    if statut == 'ouvertes':
        qs = qs.filter(statut__in=(A_COMPLETER, EN_COURS))
    elif statut in dict(STATUTS_MESURE):
        qs = qs.filter(statut=statut)
    if type_mesure:
        qs = qs.filter(type_mesure=type_mesure)
    if request.GET.get('mes') == 'oui':
        qs = qs.filter(referent=user)
    if alerte in ('proche', 'retard'):
        qs = qs.filter(pk__in=[pk for pk, n in niveaux.items() if n == alerte])
    if q:
        qs = qs.filter(Q(numero__icontains=q) | Q(enfant__nom__icontains=q) | Q(enfant__prenom__icontains=q)
                       | Q(enfant__code_interne__iexact=q))
    page = Paginator(qs.order_by('date_fin_prevue', 'pk'), 25).get_page(request.GET.get('page'))
    for m in page:
        m.prochaines = services.echeances(m, p=p)[:2]
    from protection_enfance.services.dossiers import sorties_a_revoir
    from protection_enfance.views.v_dossiers import onglets
    params = request.GET.copy()
    params.pop('page', None)
    return render(request, 'protection_enfance/mesure_liste.html', {
        'page_obj': page, 'compteurs': compteurs, 'types': TYPES, 'statuts': STATUTS_MESURE, 'statut': statut,
        'type_mesure': type_mesure, 'alerte': alerte, 'q': q, 'mes': request.GET.get('mes') == 'oui',
        'peut_creer': peut_creer(user), 'query': params.urlencode(), 'parametres': p,
        'sorties': sorties_a_revoir(base), 'onglets': onglets(user, 'mesures')})


@login_required
def mesure_saisie(request, numero=None):
    """Nouvelle mesure, ou modification. Bouton « mettre en cours » : décision et dates obligatoires."""
    user = request.user
    mesure = _mesure(numero) if numero else None
    if mesure is None and not peut_creer(user):
        return _refus("Seuls un inspecteur ou un cadre ouvrent une mesure.")
    if mesure is not None and not mesure.peut_gerer(user):
        return _refus()
    activer = 'activer' in request.POST
    initial = {} if mesure else {'code_enfant': request.GET.get('enfant', '')}
    if mesure is None:
        rattachement = user.profils_mds.filter(actif=True).order_by('-principale').first()
        initial['mds'] = rattachement.mds_id if rattachement else None
    ancien_referent = mesure.referent_id if mesure else None
    form = MesureForm(request.POST or None, instance=mesure, user=user, activer=activer, initial=initial)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            m = form.save(commit=False)
            if mesure is None:
                m.cree_par = user
            m.save()
            services.journal(m, user, "Mesure enregistrée" if mesure is None else "Mesure modifiée",
                             ", ".join(str(form.fields[c].label or c) for c in form.changed_data))
            if activer and m.statut == A_COMPLETER:
                services.activer(m, user)
            if m.referent_id and m.referent_id != ancien_referent:
                services.prevenir_referent(m, user)
        messages.success(request, f"Mesure {m.numero} enregistrée." + (
            " Il reste à saisir la décision et les dates." if m.statut == A_COMPLETER else ""))
        return redirect('protection_enfance:mesure_detail', numero=m.numero)
    return render(request, 'protection_enfance/mesure_form.html', {'form': form, 'mesure': mesure})


@login_required
def mesure_detail(request, numero):
    mesure = _mesure(numero)
    user = request.user
    if not mesure.peut_voir(user):
        return _refus()
    return _fiche(request, mesure)


def _fiche(request, mesure, status=200, **formulaires):
    user = request.user
    p = ParametresEnfance.courant()
    autres = [m for m in MesureProtection.objects.filter(enfant=mesure.enfant).exclude(pk=mesure.pk)
              .select_related('mds')]
    ctx = {
        'm': mesure, 'echeances': services.echeances(mesure, p=p), 'attentions': services.attentions(mesure),
        'accueils': mesure.accueils.select_related('assistant'),
        'acces_af': user.is_superuser or user.a_la_capacite('af_gerer'), 'suivis': mesure.suivis.select_related('auteur'),
        'historique': mesure.historique.select_related('user')[:40],
        'autres': [(m, m.peut_voir(user)) for m in autres],
        'suivante': MesureProtection.objects.filter(precedente=mesure).first(),
        'ip_visible': bool(mesure.ip) and mesure.ip.peut_voir(user),
        'dossier_visible': mesure.enfant.peut_etre_vu_par(user),
        'peut_gerer': mesure.peut_gerer(user), 'peut_suivre': mesure.peut_suivre(user),
        'accueil_form': LieuAccueilForm(prefix='acc'), 'fin_form': FinForm(prefix='fin'),
        'suivi_form': SuiviForm(prefix='suivi', initial={'date': timezone.localdate()}),
    }
    ctx.update(formulaires)
    return render(request, 'protection_enfance/mesure_detail.html', ctx, status=status)


@login_required
@require_POST
def mesure_accueil(request, numero):
    mesure = _mesure(numero)
    if not mesure.peut_suivre(request.user):
        return _refus()
    if not mesure.avec_accueil or mesure.statut != EN_COURS:
        messages.error(request, "Un lieu d'accueil se saisit sur une mesure d'accueil ou de placement en cours.")
        return redirect('protection_enfance:mesure_detail', numero=numero)
    form = LieuAccueilForm(request.POST, prefix='acc')
    if form.is_valid():
        try:
            services.ajouter_accueil(mesure, request.user, form.save(commit=False))
            messages.success(request, "Lieu d'accueil enregistré.")
            return redirect('protection_enfance:mesure_detail', numero=numero)
        except MesureError as e:
            form.add_error('date_debut', str(e))
    return _fiche(request, mesure, status=422, accueil_form=form)


@login_required
@require_POST
def accueil_avis(request, pk):
    """Date à laquelle le Département d'accueil a été prévenu (accueil hors du département)."""
    from django.utils.dateparse import parse_date
    from protection_enfance.models import LieuAccueil
    accueil = get_object_or_404(LieuAccueil.objects.select_related('mesure'), pk=pk)
    if not accueil.mesure.peut_suivre(request.user):
        return _refus()
    try:
        jour = parse_date(request.POST.get('date') or '')
    except ValueError:
        jour = None
    if not jour or jour > timezone.localdate():
        messages.error(request, "Indiquez la date de l'avis (aujourd'hui ou avant).")
    else:
        accueil.date_avis_departement = jour
        accueil.save(update_fields=['date_avis_departement'])
        services.journal(accueil.mesure, request.user, f"Département d'accueil prévenu le {jour:%d/%m/%Y}",
                         accueil.designation)
        messages.success(request, "Avis au Département d'accueil enregistré.")
    return redirect('protection_enfance:mesure_detail', numero=accueil.mesure.numero)


@login_required
@require_POST
def mesure_suivi(request, numero):
    mesure = _mesure(numero)
    if not mesure.peut_suivre(request.user):
        return _refus()
    form = SuiviForm(request.POST, prefix='suivi')
    if not form.is_valid():
        return _fiche(request, mesure, status=422, suivi_form=form)
    s = form.save(commit=False)
    s.mesure, s.auteur = mesure, request.user
    s.save()
    services.journal(mesure, request.user, f"Suivi : {s}")
    messages.success(request, "Étape enregistrée : les échéances sont à jour.")
    return redirect('protection_enfance:mesure_detail', numero=numero)


@login_required
@require_POST
def mesure_terminer(request, numero):
    mesure = _mesure(numero)
    if not mesure.peut_gerer(request.user):
        return _refus()
    form = FinForm(request.POST, prefix='fin')
    if form.is_valid():
        try:
            services.terminer(mesure, request.user, form.cleaned_data['date_fin'], form.cleaned_data['motif'])
            messages.success(request, "Mesure terminée.")
            return redirect('protection_enfance:mesure_detail', numero=numero)
        except MesureError as e:
            form.add_error('date_fin', str(e))
    return _fiche(request, _mesure(numero), status=422, fin_form=form)


@login_required
@require_POST
def mesure_renouveler(request, numero):
    mesure = _mesure(numero)
    if not mesure.peut_gerer(request.user):
        return _refus()
    try:
        nouvelle = services.renouveler(mesure, request.user)
    except MesureError as e:
        messages.error(request, str(e))
        return redirect('protection_enfance:mesure_detail', numero=numero)
    messages.info(request, "Renouvellement préparé : saisissez la nouvelle décision, puis mettez la mesure en cours.")
    return redirect('protection_enfance:mesure_modifier', numero=nouvelle.numero)


@login_required
@require_POST
def ip_ouvrir_mesures(request, ip_id):
    """Depuis une IP clôturée (AED ou saisine du procureur) : une mesure « à compléter » par enfant choisi."""
    ip = get_ip(request, ip_id)
    if not ip.peut_voir(request.user) or not services.peut_ouvrir_depuis(ip, request.user):
        return _refus()
    ids = [i for i in request.POST.getlist('enfants') if i.isdigit()]
    try:
        creees = services.ouvrir_depuis_ip(ip, request.user, request.POST.get('type_mesure', ''),
                                           list(ip.enfants.filter(pk__in=ids).select_related('beneficiaire')))
    except MesureError as e:
        messages.error(request, str(e))
        return redirect('protection_enfance:ip_detail', ip_id=ip.numero)
    if len(creees) == 1:
        messages.success(request, "Mesure ouverte : complétez la décision et les dates.")
        return redirect('protection_enfance:mesure_modifier', numero=creees[0].numero)
    messages.success(request, f"{len(creees)} mesures ouvertes, à compléter une par une.")
    return redirect('protection_enfance:ip_detail', ip_id=ip.numero)
