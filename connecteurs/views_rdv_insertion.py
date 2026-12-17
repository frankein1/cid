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

# connecteurs/views_rdv_insertion.py
"""
Passerelle rdv-insertion (connecteurs/rdv_insertion.py) :
- réception des avis signés (webhooks), sans connexion mais avec vérification de signature ;
- invitation d'un usager depuis son parcours RSA ;
- page d'état et rapprochement manuel (administrateurs).
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpResponseForbidden, HttpResponseNotFound, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from beneficiaire.models import Beneficiaire

from . import rdv_insertion as rdvi
from .models import (
    AppelRdvInsertion,
    AvisRdvInsertion,
    InvitationRdvInsertion,
    LienUsagerRdvInsertion,
    MdsRdvInsertion,
    ParticipationRdvInsertion,
)


@csrf_exempt
@require_POST
def avis(request):
    """Avis de rdv-insertion : refusé si la signature (X-RDVI-Signature, HMAC SHA-256 du corps) ne correspond pas."""
    if not rdvi.reception_active():
        return HttpResponseNotFound("Passerelle désactivée.")
    corps = request.body
    if not rdvi.signature_valide(corps, request.headers.get("X-RDVI-Signature", "")):
        return HttpResponseForbidden("Signature invalide.")
    a = rdvi.recevoir_avis(corps)
    # 200 même si le traitement a échoué : l'avis est conservé pour reprise, inutile que rdv-insertion le renvoie
    return JsonResponse({"recu": True, "traite": a.traite})


@login_required
@require_POST
def inviter(request, code_interne):
    b = get_object_or_404(Beneficiaire, code_interne=code_interne)
    retour = reverse("insertion:contrats_beneficiaire", args=[b.code_interne]) + "#rdv-insertion"
    if not b.peut_etre_modifie_par(request.user):
        messages.error(request, "Seuls les agents qui suivent ce dossier peuvent inviter.")
        return redirect(retour)
    categorie = request.POST.get("categorie") or None
    if categorie and categorie not in dict(rdvi.ParametresRdvInsertion.CATEGORIES):
        categorie = None
    try:
        formats = rdvi.inviter(b, request.user, categorie)
    except rdvi.RdvInsertionErreur as e:
        messages.error(request, str(e))
    else:
        libelles = {"sms": "SMS", "email": "courriel", "postal": "courrier"}
        envoi = " et ".join(libelles.get(f, f) for f in formats) or "aucun canal (à vérifier dans rdv-insertion)"
        messages.success(request, f"Invitation envoyée par rdv-insertion : {envoi}.")
    return redirect(retour)


def _admin(u):
    return u.is_superuser


@login_required
@user_passes_test(_admin)
def etat(request):
    conf = rdvi.configuration()
    return render(request, "connecteurs/rdv_insertion_etat.html", {
        "conf": conf, "p": conf["parametres"],
        "manques_reception": rdvi.manques_reception(conf), "manques_invitations": rdvi.manques_invitations(conf),
        "adresse_avis": request.build_absolute_uri(reverse("connecteurs:rdvi_avis")),
        "structures": MdsRdvInsertion.objects.select_related("mds").order_by("mds__nom"),
        "nb_liens": LienUsagerRdvInsertion.objects.count(),
        "nb_rdvs": ParticipationRdvInsertion.objects.count(),
        "nb_invitations": InvitationRdvInsertion.objects.count(),
        "rdvs_a_rapprocher": ParticipationRdvInsertion.objects.filter(a_rapprocher=True)[:30],
        "invitations_a_rapprocher": InvitationRdvInsertion.objects.filter(a_rapprocher=True)[:30],
        "avis_erreur": AvisRdvInsertion.objects.exclude(erreur="")[:10],
        "appels": AppelRdvInsertion.objects.select_related("utilisateur", "beneficiaire")[:20],
    })


@login_required
@user_passes_test(_admin)
@require_POST
def rapprocher(request, nature, pk):
    modele = {"rdv": ParticipationRdvInsertion, "invitation": InvitationRdvInsertion}.get(nature)
    if modele is None:
        return HttpResponseNotFound()
    ligne = get_object_or_404(modele, pk=pk)
    code = (request.POST.get("code_interne") or "").strip()
    b = Beneficiaire.objects.filter(code_interne=code).first()
    if not b:
        messages.error(request, f"Aucune fiche avec le code « {code} ».")
    else:
        rdvi.rattacher_manuellement(ligne, b)
        messages.success(request, f"Rattaché à {b}.")
    return redirect("connecteurs:rdvi_etat")


@login_required
@user_passes_test(_admin)
@require_POST
def tester(request):
    """Vérifie le compte de service en lisant les organisations du Département."""
    p = rdvi.ParametresRdvInsertion.get()
    if not p.numero_departement:
        messages.error(request, "Renseigner d'abord le numéro du Département dans les réglages.")
        return redirect("connecteurs:rdvi_etat")
    try:
        d = rdvi.Client().departement(p.numero_departement)
    except rdvi.RdvInsertionErreur as e:
        messages.error(request, str(e))
    else:
        orgs = d.get("organisations") or []
        liste = ", ".join(f"{o.get('name')} ({o.get('rdv_solidarites_organisation_id')})" for o in orgs[:30])
        messages.success(request, f"Connexion réussie. Organisations : {liste or 'aucune'}.")
    return redirect("connecteurs:rdvi_etat")
