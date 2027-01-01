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

# protection_enfance/views/v_dossiers.py
"""Jeunes majeurs, assistants familiaux, adoption, pupilles : mêmes écrans (liste, saisie, fiche, décision, étapes)."""
from dataclasses import dataclass
from typing import Callable

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.contenttypes.models import ContentType
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.journal import JournalConsultationMiddleware
from protection_enfance.forms import f_dossiers as F
from protection_enfance.models import AssistantFamilial, CandidatureAdoption, DemandeJeuneMajeur, Pupille
from protection_enfance.models.m_dossiers import CAP_ACCUEIL_FAMILIAL, CAP_ADOPTION
from protection_enfance.models.m_mesure import (CAP_PAR_TYPE, CAP_PIEF, CAP_PILOTER_ASE, CAP_REFERENT_ASE,
                                                JEUNE_MAJEUR)
from protection_enfance.services import dossiers as S
from protection_enfance.services.mesures import MesureError


CAPS_JM = (CAP_REFERENT_ASE, CAP_PAR_TYPE[JEUNE_MAJEUR])


def _cap(user, *capacites):
    return user.is_superuser or any(user.a_la_capacite(c) for c in capacites)


# ---------------------------------------------------------------------- droits
def _jm_visibles(user):
    qs = DemandeJeuneMajeur.objects.all()
    if _cap(user, CAP_PIEF):
        return qs
    filtre = Q(referent=user)
    if user.a_la_capacite(CAP_PILOTER_ASE):
        from mds.models import UserMDSProfile
        filtre |= Q(mds_id__in=UserMDSProfile.objects.filter(user=user, actif=True).values('mds_id'))
    if _cap(user, *CAPS_JM):
        filtre |= Q(cree_par=user)
    return qs.filter(filtre)


def _jm_decider(user, d):
    return _cap(user, CAP_PIEF) or (user.a_la_capacite(CAP_PILOTER_ASE) and user.a_acces_mds(d.mds))


# ---------------------------------------------------------------------- lignes affichées sur les fiches
def _oui(b):
    return "oui" if b else "non"


def _date(d):
    return f"{d:%d/%m/%Y}" if d else ""


def _infos_jm(d):
    genre, texte = S.analyse_jeune_majeur(d)
    return [("Demande du", _date(d.date_demande)), ("Référent", d.referent and (d.referent.get_full_name() or d.referent.username)),
            ("Confié à l'ASE avant sa majorité", _oui(d.ase_avant_majorite)), ("Ressources insuffisantes", _oui(d.ressources_insuffisantes)),
            ("Soutien familial insuffisant", _oui(d.soutien_insuffisant)), ("Obligation de quitter le territoire", _oui(d.oqtf)),
            ("Besoins à couvrir", d.besoins_libelles), ("Analyse", texte if d.statut == 'INSTRUCTION' else ""),
            ("Décision", f"{d.get_statut_display()} le {_date(d.date_decision)}. {d.motif_decision}" if d.date_decision else ""),
            ("Projet d'accès à l'autonomie", d.projet)]


def _infos_af(a):
    enfants = {x.mesure.enfant_id: x.mesure.enfant for x in a.accueils_en_cours()}.values()
    fin = "sans limitation de durée" if a.sans_limite else f"jusqu'au {_date(a.date_fin)}"
    return [("Type d'agrément", a.get_type_agrement_display()), ("Employeur", a.employeur),
            ("Coordonnées", " ".join(x for x in (a.adresse, a.code_postal, a.ville, a.telephone, a.email) if x)),
            ("Demande", f"reçue le {_date(a.date_demande)}" + (f", complète le {_date(a.date_dossier_complet)}" if a.date_dossier_complet else "")),
            ("Agrément", f"du {_date(a.date_debut)}, {fin}" if a.date_debut else ""),
            ("Places", f"{a.places_occupees()} occupée(s) sur {a.places}" if a.places else ""), ("Dérogation", a.derogation),
            ("Enfants accueillis", ", ".join(f"{e.prenom} {e.nom.upper()}" for e in enfants))]


def _infos_ado(c):
    return [("Situation", c.get_situation_display()), ("Vie commune depuis le", _date(c.vie_commune_depuis)),
            ("Nés le", " et ".join(_date(d) for d in (c.date_naissance, c.date_naissance_2) if d)),
            ("Coordonnées", " ".join(x for x in (c.adresse, c.code_postal, c.ville, c.telephone, c.email) if x)),
            ("Demande", f"reçue le {_date(c.date_demande)}" + (f", confirmée le {_date(c.date_confirmation)}" if c.date_confirmation else "")),
            ("Projet", f"{c.nombre_enfants} enfant(s) de {c.age_min} à {c.age_max} ans, {c.get_origine_display()}"),
            ("Commission", f"avis {c.get_avis_commission_display().lower()} le {_date(c.date_commission)}" if c.avis_commission else ""),
            ("Agrément", f"du {_date(c.date_decision)} au {_date(c.date_fin)}" if c.date_fin else ""), ("Notice", c.projet)]


def _infos_pup(p):
    return [("Cas d'admission", p.get_cas_display()), ("Procès-verbal ou décision du", _date(p.date_recueil)),
            ("Arrêté d'admission du", _date(p.date_arrete)), ("Tuteur", p.tuteur), ("MDS qui suit l'enfant", p.mds and p.mds.nom),
            ("Placé en vue d'adoption le", _date(p.date_placement)), ("Projet de vie", p.projet_vie)]


@dataclass(frozen=True)
class Genre:
    cle: str
    titre: str
    nouveau: str
    aide: str
    icone: str
    modele: type
    form: type
    form_decision: type
    form_etape: type | None
    acces: Callable                 # user → bool
    visibles: Callable              # user → queryset
    decider: Callable               # user, dossier → bool
    infos: Callable
    recherche: tuple
    ouverts: tuple                  # statuts affichés par défaut


def _acces_jm(u):
    return _cap(u, CAP_PIEF, CAP_PILOTER_ASE, *CAPS_JM)


GENRES = {g.cle: g for g in (
    Genre('jeunes-majeurs', "Jeunes majeurs", "Nouvelle demande", "Demandes de prise en charge jusqu'à 21 ans. Un accord ouvre la mesure.",
          'fa-user-graduate', DemandeJeuneMajeur, F.JeuneMajeurForm, F.DecisionJeuneMajeurForm, None, _acces_jm, _jm_visibles,
          _jm_decider, _infos_jm, ('jeune__nom', 'jeune__prenom', 'jeune__code_interne'), ('INSTRUCTION',)),
    Genre('assistants-familiaux', "Assistants familiaux", "Nouvelle demande d'agrément", "Agrément, places, contrôles et renouvellement.",
          'fa-house-user', AssistantFamilial, F.AssistantForm, F.DecisionAssistantForm, F.EtapeAssistantForm,
          lambda u: _cap(u, CAP_ACCUEIL_FAMILIAL), lambda u: AssistantFamilial.objects.all(), lambda u, d: True, _infos_af,
          ('nom', 'prenom', 'ville'), ('INSTRUCTION', 'AGREE', 'SUSPENDU')),
    Genre('adoption', "Adoption", "Nouvelle candidature", "Agrément des candidats à l'adoption. Dossiers invisibles des MDS.",
          'fa-heart', CandidatureAdoption, F.CandidatureForm, F.DecisionCandidatureForm, F.EtapeCandidatureForm,
          lambda u: _cap(u, CAP_ADOPTION), lambda u: CandidatureAdoption.objects.all(), lambda u, d: True, _infos_ado,
          ('nom', 'prenom', 'nom_2', 'prenom_2'), ('INSTRUCTION', 'AGREE')),
    Genre('pupilles', "Pupilles de l'État", "Nouveau pupille", "Admission, conseil de famille, projet de vie et placement en vue d'adoption.",
          'fa-child', Pupille, F.PupilleForm, F.DecisionPupilleForm, F.EtapePupilleForm,
          lambda u: _cap(u, CAP_ADOPTION, CAP_PIEF), lambda u: Pupille.objects.all(), lambda u, d: _cap(u, CAP_ADOPTION), _infos_pup,
          ('enfant__nom', 'enfant__prenom', 'enfant__code_interne'), ('PROVISOIRE', 'ADMIS', 'PLACE')),
)}


def onglets(user, actif):
    """Onglets de l'aide sociale à l'enfance que l'agent peut ouvrir : [(url, libellé, icône, actif)]"""
    from django.urls import reverse
    res = []
    if _acces_jm(user):
        res.append((reverse('protection_enfance:mesure_liste'), "Mesures", 'fa-children', actif == 'mesures'))
    res += [(reverse('protection_enfance:dossier_liste', args=[g.cle]), g.titre, g.icone, actif == g.cle)
            for g in GENRES.values() if g.acces(user)]
    if res:
        res.append((reverse('protection_enfance:regles'), "Règles légales", 'fa-scale-balanced', actif == 'regles'))
    return res


@login_required
def ase(request):
    """Entrée du menu : premier onglet accessible."""
    res = onglets(request.user, '')
    return redirect(res[0][0]) if res else HttpResponseForbidden("Module réservé aux professionnels de l'aide sociale à l'enfance.")


def _genre(request, cle):
    g = GENRES.get(cle)
    if g is None:
        raise Http404
    return g, (None if g.acces(request.user) else HttpResponseForbidden("Accès réservé aux personnes en charge de ces dossiers."))


def _dossier(request, g, numero):
    return get_object_or_404(g.visibles(request.user), numero=numero)


@login_required
def dossier_liste(request, genre):
    g, refus = _genre(request, genre)
    if refus:
        return refus
    qs, q = g.visibles(request.user), (request.GET.get('q') or '').strip()
    statut, alerte = request.GET.get('statut', 'ouverts'), request.GET.get('alerte', '')
    echeances = S.REGLES_METIER[g.modele][0]
    prefetch = ('etapes',) if g.form_etape else ()
    ouverts = list(qs.filter(statut__in=g.ouverts).prefetch_related(*prefetch))
    niveaux = {d.pk: (e[0].niveau if (e := echeances(d)) else 'ok') for d in ouverts}
    if alerte in ('proche', 'retard'):
        qs = qs.filter(pk__in=[pk for pk, n in niveaux.items() if n == alerte])
    elif statut == 'ouverts':
        qs = qs.filter(statut__in=g.ouverts)
    elif statut:
        qs = qs.filter(statut=statut)
    if q:
        filtre = Q(numero__icontains=q)
        for champ in g.recherche:
            filtre |= Q(**{f'{champ}__icontains': q})
        qs = qs.filter(filtre)
    page = Paginator(qs.prefetch_related(*prefetch), 25).get_page(request.GET.get('page'))
    for d in page:
        d.prochaines = echeances(d)[:2]
    params = request.GET.copy()
    params.pop('page', None)
    return render(request, 'protection_enfance/dossier_liste.html', {
        'g': g, 'page_obj': page, 'statuts': g.modele.STATUTS, 'statut': statut, 'alerte': alerte, 'q': q,
        'query': params.urlencode(), 'onglets': onglets(request.user, g.cle),
        'compteurs': {'ouverts': len(ouverts), 'proche': sum(n == 'proche' for n in niveaux.values()),
                      'retard': sum(n == 'retard' for n in niveaux.values())}})


@login_required
def dossier_saisie(request, genre, numero=None):
    g, refus = _genre(request, genre)
    if refus:
        return refus
    dossier = _dossier(request, g, numero) if numero else None
    if g.cle == 'jeunes-majeurs' and dossier and dossier.statut != 'INSTRUCTION':
        messages.error(request, "Cette demande est décidée : elle ne se modifie plus.")
        return redirect('protection_enfance:dossier_detail', genre=g.cle, numero=numero)
    initial = {} if dossier else {'code_personne': request.GET.get('usager', ''), 'date_demande': timezone.localdate()}
    form = g.form(request.POST or None, instance=dossier, user=request.user, initial=initial)
    if request.method == 'POST' and form.is_valid():
        d = form.save(commit=False)
        if dossier is None:
            d.cree_par = request.user
        d.save()
        messages.success(request, f"Dossier {d.numero} enregistré.")
        return redirect('protection_enfance:dossier_detail', genre=g.cle, numero=d.numero)
    return render(request, 'protection_enfance/dossier_form.html', {
        'g': g, 'form': form, 'dossier': dossier, 'onglets': onglets(request.user, g.cle)})


def _fiche(request, g, dossier, status=200, form_decision=None, form_etape=None):
    from core.models import AuditLog
    echeances, attentions, _ = S.REGLES_METIER[g.modele]
    decision = form_decision or g.form_decision(prefix='dec', dossier=dossier, initial={'date': timezone.localdate()})
    peut_decider = g.decider(request.user, dossier) and bool(decision.fields['statut'].choices) and (
        g.cle != 'jeunes-majeurs' or dossier.statut == 'INSTRUCTION')
    candidature = getattr(dossier, 'candidature', None)
    return render(request, 'protection_enfance/dossier_detail.html', {
        'g': g, 'd': dossier, 'infos': [(a, b) for a, b in g.infos(dossier) if b], 'echeances': echeances(dossier),
        'attentions': attentions(dossier), 'peut_decider': peut_decider, 'form_decision': decision,
        'form_etape': form_etape or (g.form_etape(prefix='etape', initial={'date': timezone.localdate()}) if g.form_etape else None),
        'etapes': dossier.etapes.select_related('auteur') if g.form_etape else None,
        'mesure': getattr(dossier, 'mesure', None) if g.cle == 'jeunes-majeurs' else None,
        'candidature': candidature if GENRES['adoption'].acces(request.user) else None,
        'journal': AuditLog.objects.filter(content_type=ContentType.objects.get_for_model(dossier), object_id=dossier.pk)
                   .exclude(action='READ').order_by('-timestamp')[:20],
        'onglets': onglets(request.user, g.cle)}, status=status)


@login_required
def dossier_detail(request, genre, numero):
    g, refus = _genre(request, genre)
    if refus:
        return refus
    dossier = _dossier(request, g, numero)
    JournalConsultationMiddleware._consultation(request, dossier)
    return _fiche(request, g, dossier)


@login_required
@require_POST
def dossier_decision(request, genre, numero):
    g, refus = _genre(request, genre)
    if refus:
        return refus
    dossier = _dossier(request, g, numero)
    if not g.decider(request.user, dossier):
        return HttpResponseForbidden("Vous ne pouvez pas décider sur ce dossier.")
    if g.cle == 'jeunes-majeurs' and dossier.statut != 'INSTRUCTION':
        messages.error(request, "Cette demande est déjà décidée.")
        return redirect('protection_enfance:dossier_detail', genre=g.cle, numero=numero)
    form = g.form_decision(request.POST, prefix='dec', dossier=dossier)
    if form.is_valid():
        try:
            S.REGLES_METIER[g.modele][2](dossier, request.user, form.cleaned_data)
            messages.success(request, "Décision enregistrée.")
            return redirect('protection_enfance:dossier_detail', genre=g.cle, numero=numero)
        except MesureError as e:
            form.add_error(None, str(e))
            dossier = _dossier(request, g, numero)          # l'objet a pu être modifié avant le refus
    return _fiche(request, g, dossier, status=422, form_decision=form)


@login_required
@require_POST
def dossier_etape(request, genre, numero):
    g, refus = _genre(request, genre)
    if refus:
        return refus
    if g.form_etape is None:
        raise Http404
    dossier = _dossier(request, g, numero)
    form = g.form_etape(request.POST, prefix='etape')
    if not form.is_valid():
        return _fiche(request, g, dossier, status=422, form_etape=form)
    with transaction.atomic():
        e = form.save(commit=False)
        e.dossier, e.auteur = dossier, request.user
        e.save()
        if g.cle == 'adoption':
            S.apres_etape_candidature(dossier, request.user, e)
    messages.success(request, "Étape enregistrée : les échéances sont à jour.")
    return redirect('protection_enfance:dossier_detail', genre=g.cle, numero=numero)
