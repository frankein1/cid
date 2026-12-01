# =============================================================================
# CID - Application web pour les Maisons départementales de la solidarité
# Copyright (C) 2026 Frederic COTTA
# Assistance technique : IA
#
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Ce programme est un logiciel libre : vous pouvez le redistribuer et/ou le
# modifier selon les termes de la Licence Publique Générale Affero GNU publiée
# par la Free Software Foundation, soit la version 3 de la licence, soit (à
# votre gré) toute version ultérieure.
#
# Ce programme est distribué dans l'espoir qu'il sera utile, mais SANS AUCUNE
# GARANTIE. Voir le fichier LICENCE.md ou <https://gnu.org> pour
# plus de détails.
# =============================================================================

# =============================================================================
# © AGPL3 - CID - Developpeur : Frederic COTTA
# Assistance technique: l'IA
# Interdiction de réutilisation commerciale
# =============================================================================

# AidFi/views/v_generique.py

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from beneficiaire.models import Beneficiaire
from AidFi.models.m_generique import DemandeAide
from AidFi.models.m_afase import DemandeAFASE

# Décision affichée à côté du statut (un dossier « Clôturé » peut avoir été accordé ou refusé)
DECISIONS = {
    'ACCORD': ("Accordé", "bg-green-100 text-green-800"),
    'REFUS': ("Refusé", "bg-red-100 text-red-800"),
    'AJO': ("Ajourné", "bg-amber-100 text-amber-800"),
}
STATUTS_ACCORD = ('VALIDE', 'ACCORDEE', 'TRANSMISE_PAIERIE', 'REMISE', 'CLOTUREE')


def _decision(demande, afase=None):
    """Retourne (code, montant accordé) ; code = ACCORD, REFUS, AJO ou None (en attente)."""
    if afase is not None and hasattr(afase, "decision"):
        return afase.decision.type_decision, afase.decision.montant_accorde
    if demande.statut == 'REFUSEE':
        return 'REFUS', None
    if demande.statut == 'AJO':
        return 'AJO', None
    if demande.statut in STATUTS_ACCORD:
        # Le montant accordé est sur la demande spécialisée (ex. DemandeCAP), pas sur le socle commun
        detail = getattr(demande, "demandecap", None) or getattr(demande, "demanderegie", None) or demande
        return 'ACCORD', getattr(detail, "montant_accorde", None)
    return None, None


@login_required
def dashboard_aidfi_beneficiaire(request, beneficiaire_id):
    beneficiaire = get_object_or_404(Beneficiaire, id=beneficiaire_id)

    # 🔒 Capacité de consultation + MDS de l'usager (CORE)
    if not beneficiaire.peut_etre_vu_par(request.user):
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden("Accès refusé")

    # 🎭 Rôles (simples, explicites)
    is_ts = request.user.a_la_capacite("peut_instruire") or request.user.a_la_capacite("peut_creer")
    is_cadre = request.user.a_la_capacite("peut_decider")

    # ➕ Actions globales possibles
    actions = {
        "can_create_afase": request.user.a_la_capacite("peut_creer"),
        "can_create_cap": request.user.peut_agir_sur_objet(beneficiaire, "peut_instruire"),
        "can_create_regie": request.user.peut_agir_sur_objet(beneficiaire, "peut_instruire"),
    }

    # 📦 Récupérer toutes les demandes (socle commun)
    demandes = (
        DemandeAide.objects
        .filter(beneficiaire=beneficiaire)
        .select_related("type_aide")
        .order_by("-date_creation")
    )

    aides = []

    for demande in demandes:
        type_code = demande.type_aide.code  # ex: AFASE, CAP, REGIE

        aide = {
            "decision": None,
            "id": demande.id,
            "type": type_code,
            "type_label": demande.type_aide.nom,
            "date": demande.date_creation,
            "montant": getattr(demande, "montant_sollicite", None),
            "statut": demande.get_statut_display(),
            "badge_classes": getattr(demande, "statut_badge_classes", "bg-gray-200 text-gray-800"),
            "urls": {},
            "can": {
                "voir": request.user.a_la_capacite("peut_voir"),
                "modifier": False,
                "decider": False,
                "pdf": False,
            },
        }

        # ==========================
        # 🔹 CAS AFASE (complet)
        # ==========================
        if type_code == "AFASE":
            afase = DemandeAFASE.objects.get(pk=demande.pk)
            

            aide["urls"]["detail"] = "AidFi:afase_detail"
            aide["urls"]["detail_args"] = [afase.id]

            if request.user.peut_agir_sur_objet(afase, "peut_modifier"):
                aide["can"]["modifier"] = True
                aide["urls"]["modifier"] = "AidFi:afase_modifier"

            if is_cadre and afase.statut in ["EVALUATION", "EN_INSTRUCTION"]:
                aide["can"]["decider"] = True
                aide["urls"]["decision"] = "AidFi:afase_decision"

            if hasattr(afase, "decision"):
                aide["can"]["pdf"] = True
                aide["urls"]["pdf"] = "AidFi:afase_pdf"

        # ==========================
        # 🔹 CAS CAP (partiel)
        # ==========================
        elif type_code == "CAP":
            aide["urls"]["detail"] = "AidFi:cap_detail"
            aide["urls"]["detail_args"] = [demande.id]
            if demande.statut == "DEPOSEE" and request.user.peut_agir_sur_objet(demande, "peut_valider_cheque_aidfi"):
                aide["can"]["decider"] = True
                aide["urls"]["decision"] = "AidFi:cap_detail"   # la décision se prend sur la fiche
            if demande.statut in ("REMISE", "CLOTUREE"):
                aide["can"]["pdf"] = True
                aide["urls"]["pdf"] = "AidFi:cap_feuille_pdf"

        # ==========================
        # 🔹 CAS RÉGIE D'URGENCE
        # ==========================
        elif type_code == "REGIE":
            aide["urls"]["detail"] = "AidFi:regie_detail"
            aide["urls"]["detail_args"] = [demande.id]
            if demande.statut == "DEPOSEE" and request.user.peut_agir_sur_objet(demande, "peut_valider_cheque_aidfi"):
                aide["can"]["decider"] = True
                aide["urls"]["decision"] = "AidFi:regie_detail"   # la décision se prend sur la fiche

        # Décision (accordé / refusé / ajourné), en plus du statut
        code, montant_accorde = _decision(demande, afase if type_code == "AFASE" else None)
        if code in DECISIONS:
            libelle, classes = DECISIONS[code]
            aide["decision"] = {"libelle": libelle, "classes": classes, "montant": montant_accorde}

        aides.append(aide)

    context = {
        "beneficiaire": beneficiaire,
        "roles": {
            "is_ts": is_ts,
            "is_cadre": is_cadre,
        },
        "actions": actions,
        "aides": aides,
    }

    return render(request, "AidFi/dashboard_beneficiaire.html", context)
