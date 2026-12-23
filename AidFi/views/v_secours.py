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

# AidFi/views/v_secours.py
"""
Secours aux adultes : le TS instruit la demande (éligibilité, plafond, montant d'urgence),
le cadre décide. Le versement se fait ensuite par la régie, hors de ce module.
"""
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from beneficiaire.models import Beneficiaire
from AidFi.forms.f_secours import DecisionSecoursForm, DemandeSecoursForm
from AidFi.models.m_generique import TypeAide
from AidFi.models.m_secours import DemandeSecoursAdulte
from AidFi.services import plafonds_aides
from AidFi.services.secours_adultes import controle_demande, eligibilite, montant_urgence, total_accorde_annee

DECIDER = 'peut_valider_cheque_aidfi'


def _peut_voir(user, d):
    return user.peut_agir_sur_objet(d, 'peut_voir') or user.peut_agir_sur_objet(d, DECIDER)


@login_required
def secours_create(request, beneficiaire_id):
    beneficiaire = get_object_or_404(Beneficiaire, pk=beneficiaire_id)
    if not request.user.peut_agir_sur_objet(beneficiaire, 'peut_instruire'):
        return HttpResponseForbidden("Seul(e) un(e) assistant(e) social(e) de la MDS de l'usager peut demander un secours.")
    form = DemandeSecoursForm(request.POST or None)
    eligible, motif_inelig = eligibilite(beneficiaire)
    if request.method == "POST" and form.is_valid():
        cd = form.cleaned_data
        erreurs = controle_demande(beneficiaire, cd['montant'])
        if erreurs:
            for e in erreurs:
                messages.error(request, e)
        else:
            type_secours, _ = TypeAide.objects.get_or_create(
                code='SECOURS_ADULTES', defaults={'nom': "Secours aux adultes",
                                                  'description': "Secours aux adultes (règlement d'aide sociale)", 'actif': True,
                                                  'cree_par': request.user})
            demande = DemandeSecoursAdulte(
                beneficiaire=beneficiaire, demandeur=beneficiaire, type_aide=type_secours,
                montant_sollicite=cd['montant'], motivation=cd['motivation'],
                evaluation_charges_ressources=cd['evaluation_charges_ressources'],
                avis_ts_montant=cd['avis_ts_montant'],
                crise_exceptionnelle=cd['crise_exceptionnelle'],
                motif_majoration=cd['motif_majoration'] if cd['crise_exceptionnelle'] else "",
                statut='DEPOSEE', cree_par=request.user)
            demande._acteur = request.user
            demande.save()
            messages.success(request, "Demande de secours aux adultes transmise au cadre.")
            return redirect("AidFi:secours_detail", demande_id=demande.pk)
    return render(request, "AidFi/secours_form.html", {
        "form": form, "beneficiaire": beneficiaire, "eligible": eligible, "motif_inelig": motif_inelig,
        "montant_urgence": montant_urgence(),
        "deja_accorde": total_accorde_annee(beneficiaire, timezone.localdate().year),
    })


@login_required
def secours_detail(request, demande_id):
    d = get_object_or_404(DemandeSecoursAdulte.objects.select_related('beneficiaire__mds'), pk=demande_id)
    if not _peut_voir(request.user, d):
        return HttpResponseForbidden("Accès refusé")
    return render(request, "AidFi/secours_detail.html", {
        "demande": d, "beneficiaire": d.beneficiaire, "reperes": plafonds_aides.reperes(d),
        "can_decider": d.statut == 'DEPOSEE' and request.user.peut_agir_sur_objet(d, DECIDER),
        "decision_form": DecisionSecoursForm(initial={'decision': 'ACCORD', 'montant_accorde': d.montant_sollicite}),
    })


@login_required
@require_POST
def secours_decision(request, demande_id):
    d = get_object_or_404(DemandeSecoursAdulte, pk=demande_id)
    if d.statut != 'DEPOSEE' or not request.user.peut_agir_sur_objet(d, DECIDER):
        return HttpResponseForbidden("Accès refusé")
    form = DecisionSecoursForm(request.POST)
    if not form.is_valid():
        for erreurs in form.errors.values():
            for e in erreurs:
                messages.error(request, e)
        return redirect("AidFi:secours_detail", demande_id=d.pk)
    d.decide_par, d.date_decision = request.user, timezone.now()
    if form.cleaned_data['decision'] == 'ACCORD':
        d.montant_accorde = form.cleaned_data['montant_accorde']
        d.statut = 'ACCORDEE'
    else:
        d.motif_refus = form.cleaned_data['motif_refus']
        d.statut = 'REFUSEE'
    d._acteur = request.user
    d.save()
    plafonds_aides.prevenir(request, d)
    messages.success(request, "Décision enregistrée.")
    return redirect("AidFi:secours_detail", demande_id=d.pk)
