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

# AidFi/views/v_afase.py

from django.db import transaction
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.utils import timezone
import base64

from AidFi.forms.afase_workflow_form import AFASEWorkflowForm
from AidFi.forms.f_afase import EvaluationSocialeAFASEForm, DecisionAFASEForm
from AidFi.models.m_afase import DemandeAFASE
from AidFi.models.m_generique import PieceJustificative
from AidFi.services.afase_pdf import generer_pdf_afase
from AidFi.services import afase_circuit as circuit, plafonds_aides
from ged.services import stocker_pdf_afase
from ged.forms import DocumentGEDForm
from ged.effacement import depot_atomique
from ged.storage import StockageIndisponible, texte_echec
from beneficiaire.models import Beneficiaire


# =============================================================================
# CRÉATION / MODIFICATION D'UNE DEMANDE AFASE
# =============================================================================

@login_required
def afase_creer_ou_modifier(request, beneficiaire_id=None, demande_id=None):
    demande = None
    beneficiaire = None
    budget = None

    if demande_id:
        demande = get_object_or_404(DemandeAFASE, pk=demande_id)
        beneficiaire = demande.beneficiaire
        action = "modification"
        budget = getattr(demande, "budget", None)
    elif beneficiaire_id:
        beneficiaire = get_object_or_404(Beneficiaire, pk=beneficiaire_id)
        action = "création"
    else:
        return HttpResponseForbidden("Paramètres manquants")

    if action == "création":
        if not request.user.peut_agir_sur_objet(beneficiaire, "peut_creer"):
            return HttpResponseForbidden("Accès refusé")
    else:
        if not request.user.peut_agir_sur_objet(demande, "peut_modifier"):
            return HttpResponseForbidden("Accès refusé")
        if not demande.est_modifiable:
            messages.error(request, "Cette demande a fait l'objet d'une décision : elle n'est plus modifiable.")
            return redirect("AidFi:afase_detail", demande_id=demande.id)

    if request.method == "POST":
        form = AFASEWorkflowForm(
            data=request.POST,
            beneficiaire=beneficiaire,
            user=request.user,
            demande=demande,
        )
        if form.is_valid():
            demande = form.save()
            messages.success(request, "Demande AFASE enregistrée avec succès.")
            return redirect("AidFi:afase_detail", demande_id=demande.id)
        messages.error(request, "Veuillez corriger les erreurs ci-dessous.")
    else:
        form = AFASEWorkflowForm(
            beneficiaire=beneficiaire,
            user=request.user,
            demande=demande,
        )
        if not demande and beneficiaire.numero_dossier_ase:
            form.fields["numero_dossier_ase"].initial = beneficiaire.numero_dossier_ase

    from AidFi.forms.afase_workflow_form import enfants_proposes
    from AidFi.services.aide_decision import referentiel as referentiel_afase
    from AidFi.services import budget_afase
    budget_repris = None
    if request.method == "POST":
        # Formulaire réaffiché après une erreur : on garde ce qui a été saisi
        ressources, charges, dettes = budget_afase.depuis_post(request.POST)
        enfants_lignes = form._enfants_post() if hasattr(form, "_enfants_post") else []
    else:
        ressources = budget.ressources if budget else {}
        charges = budget.charges if budget else {}
        dettes = list(budget.dettes or []) if budget else []
        enfants_lignes = enfants_proposes(beneficiaire, demande)
        if not budget:
            # Nouvelle demande : le budget du foyer déjà établi sur la fiche sert de point de départ
            from beneficiaire.budget import budget_en_cours
            budget_repris = budget_en_cours(beneficiaire)
            if budget_repris:
                ressources, charges = budget_repris.ressources, budget_repris.charges
                dettes = list(budget_repris.dettes or [])
                form.initial["nb_personnes_foyer"] = budget_repris.nb_personnes_foyer
    enfants_lignes = list(enfants_lignes) + [
        {"nom": "", "prenom": "", "date_naissance": None, "sexe": "", "situation": "", "a_naitre": False,
         "concerne": False, "beneficiaire_id": None} for _ in range(2)]
    dettes = dettes + [{"creancier": "", "montant": ""} for _ in range(max(3 - len(dettes), 1))]
    ancien_budget = bool(budget) and not (budget_afase.est_nouveau(budget.ressources)
                                          or budget_afase.est_nouveau(budget.charges)) and bool(budget.ressources or budget.charges)

    return render(
        request,
        "AidFi/f_afase.html",
        {
            "form": form,
            "beneficiaire": beneficiaire,
            "demande": demande,
            "action": action,
            "enfants_lignes": enfants_lignes,
            "grille": budget_afase.grille(ressources, charges),
            "dettes": dettes,
            "rubriques_ressources": budget_afase.RESSOURCES,
            "rubriques_charges": budget_afase.CHARGES,
            "colonnes_ressources": budget_afase.COLONNES_RESSOURCES,
            "colonnes_charges": budget_afase.COLONNES_CHARGES,
            "a_preciser": budget_afase.A_PRECISER,
            "ancien_budget": budget.affichage if ancien_budget else None,
            "budget_repris": budget_repris,
            "referentiel": referentiel_afase(),
            "aides_cochees": (request.POST.getlist("aides_prealables") if request.method == "POST"
                              else (demande.aides_prealables_sollicitees if demande else [])),
        },
    )


# =============================================================================
# DÉTAIL D'UNE DEMANDE AFASE
# =============================================================================

@login_required
def afase_detail(request, demande_id):
    demande = get_object_or_404(DemandeAFASE, pk=demande_id)

    vue_controle = circuit.controle_peut_voir(request.user, demande) or circuit.inspecteur_peut_voir(request.user, demande)
    if not (request.user.peut_agir_sur_objet(demande, "peut_voir") or vue_controle):
        return HttpResponseForbidden("Accès refusé")

    decision = getattr(demande, "decision", None)
    from AidFi.services import afase_delais, afase_recours
    try:
        afase_delais.envoyer_rappels(demande)   # rappels de délais dus (une seule fois chacun)
    except Exception:  # un rappel manqué ne doit jamais bloquer la consultation
        pass
    from AidFi.services.afase_alertes import alertes
    from AidFi.services.aide_decision import analyse as analyse_decision

    return render(
        request,
        "AidFi/afase_detail.html",
        {
            "demande": demande,
            "decision": decision,
            "alertes": (alertes(demande) + [('attention', a) for a in analyse_decision(demande)['alertes']])
                       if not decision else [],
            "reperes": plafonds_aides.reperes(demande),
            "beneficiaire": demande.beneficiaire,
            "can_modifier": demande.est_modifiable and request.user.peut_agir_sur_objet(demande, "peut_modifier"),
            "can_decider": demande.peut_etre_decidee_par(request.user),
            "can_instruire": request.user.peut_agir_sur_objet(demande, "peut_instruire"),
            "can_paiement": _peut_suivre_paiement(request.user, demande, decision),
            # Circuit du paiement (contrôle → comptabilité → paierie)
            "pieces_requises": circuit.etat_pieces(demande),
            "pieces_manquantes": circuit.pieces_manquantes(demande),
            "can_transmettre": circuit.peut_transmettre(request.user, demande),
            "vue_controle": vue_controle,
            "pieces_lisibles": {p.pk for p in demande.pieces_justificatives.select_related("document_ged")
                                if p.document_ged and p.document_ged.peut_etre_vu_par(request.user)},
            "can_ajouter_piece": _peut_ajouter_piece(request.user, demande),
            "delais": afase_delais.etat(demande),
            "recours": getattr(demande, "recours", None),
            "recours_origine": afase_recours.recours_origine(demande),
            "can_recours": afase_recours.peut_gerer(request.user, demande),
            "aujourdhui": timezone.localdate(),
            "piece_decision_recours": demande.pieces_justificatives.filter(type_piece="DECISION_RECOURS",
                                                                           document_ged__isnull=False).exists(),
            "can_notifier": bool(decision and decision.type_decision in ("ACCORD", "REFUS")),
        },
    )


def _peut_ajouter_piece(user, demande):
    """Avant décision : l'agent ; après un accord et avant transmission : aussi le cadre (compléter le dossier)."""
    if demande.est_modifiable and user.peut_agir_sur_objet(demande, "peut_modifier"):
        return True
    # Recours : le décideur joint la décision sur le recours (pièce facultative) à la nouvelle AFASE,
    # ou à l'AFASE refusée quand le refus est confirmé
    from AidFi.services import afase_recours
    if demande.statut in ("DEPOSEE", "ACCORDEE") and afase_recours.recours_origine(demande) \
            and demande.peut_etre_decidee_par(user):
        return True
    if getattr(demande, "recours", None) and afase_recours.peut_gerer(user, demande):
        return True
    return demande.statut == "ACCORDEE" and (
        user.peut_agir_sur_objet(demande, "peut_modifier") or circuit.peut_transmettre(user, demande))


@login_required
def afase_transmettre(request, demande_id):
    """Le cadre (ou le secrétariat) transmet le dossier complet au service de contrôle."""
    demande = get_object_or_404(DemandeAFASE, pk=demande_id)
    if request.method != "POST":
        return HttpResponseForbidden()
    try:
        mode = "IMPRIME" if request.POST.get("mode_envoi") == "IMPRIME" else "MAIL"
        circuit.transmettre(demande, request.user, request.POST.get("paiement_a"),
                            request.POST.get("organisme_paiement", ""), request.POST.get("identites") == "on", mode)
        messages.success(request, "Dossier transmis à l'UAGAF" + (" par mail." if mode == "MAIL" else " (imprimé)."))
    except circuit.CircuitErreur as e:
        messages.error(request, str(e))
    return redirect("AidFi:afase_detail", demande_id=demande.id)


@login_required
def afase_controle_action(request, demande_id, action):
    """Service de contrôle : paiement demandé (logiciel comptable), paiement effectué, renvoi à la MDS."""
    from django.utils.dateparse import parse_date
    from decimal import InvalidOperation
    demande = get_object_or_404(DemandeAFASE, pk=demande_id)
    if request.method != "POST" or not circuit.controle_peut_voir(request.user, demande):
        return HttpResponseForbidden("Accès réservé à l'UAGAF.")
    try:
        if action == "paiement-demande":
            circuit.demander_paiement(demande, request.user, parse_date(request.POST.get("date") or ""),
                                      request.POST.get("reference"))
            messages.success(request, "Demande de paiement enregistrée.")
        elif action == "paiement-effectue":
            circuit.enregistrer_paiement(demande, request.user, parse_date(request.POST.get("date") or ""),
                                         circuit.lire_montant(request.POST.get("montant")))
            messages.success(request, "Paiement enregistré : dossier clôturé, la MDS est prévenue.")
        elif action == "renvoi":
            circuit.renvoyer(demande, request.user, request.POST.get("motif"))
            messages.success(request, "Dossier renvoyé à la MDS.")
            return redirect("AidFi:afase_controle")
        else:
            return HttpResponseForbidden()
    except (circuit.CircuitErreur, InvalidOperation) as e:
        messages.error(request, str(e) if isinstance(e, circuit.CircuitErreur) else "Montant invalide.")
    return redirect("AidFi:afase_detail", demande_id=demande.id)


@login_required
def afase_controle(request):
    """File du service de contrôle : dossiers AFASE transmis par toutes les MDS."""
    if not circuit.est_controle(request.user):
        return HttpResponseForbidden("Accès réservé à l'UAGAF.")
    demandes = (DemandeAFASE.objects.filter(statut__in=('TRANSMISE_CONTROLE', 'PAIEMENT_DEMANDE'))
                .select_related('beneficiaire__mds', 'decision').order_by('decision__date_transmission_controle'))
    return render(request, "AidFi/afase_controle.html", {"demandes": demandes, "maintenant": timezone.now()})


def _peut_suivre_paiement(user, demande, decision):
    """Suivi du paiement d'une AFASE accordée : cadre, secrétariat ou gestion financière de la MDS."""
    if not decision or decision.type_decision != "ACCORD":
        return False
    return any(user.peut_agir_sur_objet(demande, cap)
               for cap in ("peut_decider", "peut_valider_cheque_aidfi", "peut_gerer_finance"))


@login_required
def afase_paiement(request, demande_id):
    """Enregistrer l'envoi à la régie, la délivrance et le montant délivré."""
    from decimal import Decimal, InvalidOperation
    from django.utils.dateparse import parse_date
    demande = get_object_or_404(DemandeAFASE, pk=demande_id)
    decision = getattr(demande, "decision", None)
    if request.method != "POST" or not _peut_suivre_paiement(request.user, demande, decision):
        return HttpResponseForbidden("Accès refusé")
    decision.date_envoi_regie = parse_date(request.POST.get("date_envoi_regie") or "")
    decision.date_delivrance = parse_date(request.POST.get("date_delivrance") or "")
    try:
        montant = (request.POST.get("montant_delivre") or "").replace(",", ".").strip()
        decision.montant_delivre = Decimal(montant) if montant else None
    except InvalidOperation:
        messages.error(request, "Montant délivré invalide.")
        return redirect("AidFi:afase_detail", demande_id=demande.id)
    if decision.date_delivrance and decision.montant_delivre is None:
        decision.montant_delivre = decision.montant_accorde   # par défaut : le montant accordé
    decision.save(update_fields=["date_envoi_regie", "date_delivrance", "montant_delivre"])
    messages.success(request, "Suivi du paiement enregistré.")
    return redirect("AidFi:afase_detail", demande_id=demande.id)


# =============================================================================
# ÉVALUATION SOCIALE (TRAVAILLEUR SOCIAL)
# =============================================================================

@login_required
def afase_evaluation(request, demande_id):
    demande = get_object_or_404(DemandeAFASE, pk=demande_id)

    if not request.user.peut_agir_sur_objet(demande, "peut_instruire"):
        return HttpResponseForbidden("Accès refusé")

    if not demande.est_modifiable:
        messages.error(request, "Cette demande n'est pas modifiable.")
        return redirect("AidFi:afase_detail", demande_id=demande.id)

    if request.method == "POST":
        form = EvaluationSocialeAFASEForm(
            request.POST, 
            instance=getattr(demande, "evaluation_afase", None)
        )
        if form.is_valid():
            form.save()
            demande.statut = "DEPOSEE"
            demande.date_ajournement = None   # l'ajournement est levé : le délai de 15 jours s'arrête
            demande._acteur = request.user   # journal des statuts
            demande.save(update_fields=["statut", "date_ajournement"])
            messages.success(request, "Instruction finalisée et demande transmise au cadre.")
            return redirect("AidFi:afase_detail", demande_id=demande.id)
    else:
        form = EvaluationSocialeAFASEForm(
            instance=getattr(demande, "evaluation_afase", None)
        )

    return render(
        request, 
        "AidFi/afase_evaluation.html", 
        {
            "demande": demande, 
            "form": form, 
            "beneficiaire": demande.beneficiaire
        }
    )


# =============================================================================
# DÉCISION CADRE
# =============================================================================

@login_required
def afase_decision(request, demande_id):
    demande = get_object_or_404(DemandeAFASE, pk=demande_id)

    if not demande.peut_etre_decidee_par(request.user):
        return HttpResponseForbidden("Accès refusé" + (" : la décision revient à l'inspecteur enfance-famille "
                                                        "(mesure ASE en cours)." if demande.decision_inspecteur else ""))

    # Une demande ajournée peut aussi être tranchée par le cadre (refus pour absence de justificatifs
    # quand le travailleur social n'a pas répondu dans les 15 jours).
    if demande.statut not in ("DEPOSEE", "AJO"):
        messages.error(request, "Cette demande n'est pas en attente de décision.")
        return redirect("AidFi:afase_detail", demande_id=demande.id)

    decision = getattr(demande, "decision", None)

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "RETOUR_INSTRUCTION":
            demande.statut = "EN_INSTRUCTION"
            demande._acteur = request.user   # journal des statuts
            demande.save(update_fields=["statut"])
            messages.success(request, "La demande a été retournée en instruction.")
            return redirect("AidFi:afase_detail", demande_id=demande.id)

        form = DecisionAFASEForm(request.POST, instance=decision)
        if form.is_valid():
            try:
                with depot_atomique():
                    decision = form.save(commit=False)
                    decision.demande = demande
                    decision.decide_par = request.user
                    decision.save()

                    demande.statut = {
                        "ACCORD": "ACCORDEE",
                        "REFUS": "REFUSEE",
                        "AJO": "AJO",   # retour au travailleur social
                    }[decision.type_decision]
                    demande.date_ajournement = timezone.now() if decision.type_decision == "AJO" else None
                    demande._acteur = request.user   # journal des statuts
                    demande.save(update_fields=["statut", "date_ajournement"])

                    buffer = generer_pdf_afase(demande)
                    stocker_pdf_afase(demande, buffer, request.user)

                    if decision.type_decision == "ACCORD":
                        plafonds_aides.prevenir(request, demande)
                    messages.success(request, "Décision enregistrée.")
                    return redirect("AidFi:afase_detail", demande_id=demande.id)
            except StockageIndisponible:
                # Le PDF de la décision n'a pas pu être archivé : tout est annulé, le formulaire reste rempli
                messages.error(request, "Décision non enregistrée : le stockage des documents ne répond pas. "
                                        "Réessayez dans quelques minutes.")
                demande.refresh_from_db()
    else:
        from AidFi.services.afase_delais import etat as _etat
        if decision and (_etat(demande) or {}).get("ajournement_echu"):
            # 15 jours sans réponse : refus pour absence de justificatifs proposé par défaut
            initial = {"type_decision": "REFUS", "code_decision": "1"}
        else:
            initial = None
        form = DecisionAFASEForm(instance=decision, initial=initial if decision else {
            "type_decision": "ACCORD", "code_decision": demande.motif_envisage,
            "montant_accorde": demande.montant_sollicite, "duree_accordee": demande.duree_demande})

    from AidFi.services import aide_decision
    from AidFi.services.afase_delais import etat as etat_delais
    return render(
        request,
        "AidFi/afase_decision.html",
        {
            "delais": etat_delais(demande),
            "recours_origine": __import__("AidFi.services.afase_recours", fromlist=["x"]).recours_origine(demande),
            "demande": demande,
            "beneficiaire": demande.beneficiaire,
            "form": form,
            "aide": aide_decision.analyse(demande),
            "reperes": plafonds_aides.reperes(demande),
            "referentiel": aide_decision.referentiel(),
        },
    )


# =============================================================================
# PRÉVISUALISATION AVANT VALIDATION FINALE
# =============================================================================

@login_required
def afase_previsualisation(request, demande_id):
    demande = get_object_or_404(DemandeAFASE, pk=demande_id)

    if not (request.user.peut_agir_sur_objet(demande, "peut_voir") or circuit.inspecteur_peut_voir(request.user, demande)):
        return HttpResponseForbidden()

    buffer = generer_pdf_afase(demande)
    b64_pdf = base64.b64encode(buffer.getvalue()).decode('utf-8')
    buffer.close()

    return render(request, "AidFi/afase_previsualisation.html", {
        "demande": demande,
        "pdf_data": b64_pdf,
    })


# =============================================================================
# AJOUT DE DOCUMENT GED À LA VOLÉE
# =============================================================================

@login_required
def ajouter_document_afase(request, demande_id):
    demande = get_object_or_404(DemandeAFASE, pk=demande_id)

    if not _peut_ajouter_piece(request.user, demande):
        messages.error(request, "Vous ne pouvez plus ajouter de pièce à cette demande.")
        return redirect("AidFi:afase_detail", demande_id=demande.id)

    if request.method == "POST":
        form = DocumentGEDForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            fichier = request.FILES["file"]
            doc = form.save(commit=False)
            doc.content_object = demande.beneficiaire
            doc.uploaded_by = request.user
            doc.save()
            # Stockage physique du fichier (version 1)
            try:
                doc.add_new_version(
                    buffer=fichier, filename=fichier.name,
                    user=request.user, raison=f"Pièce AFASE dossier {demande.id}",
                    request=request,
                )
            except Exception as e:
                doc.delete()
                messages.error(request, texte_echec(e, "Le fichier n'a pas pu être stocké. Réessayez plus tard."))
                return redirect("AidFi:afase_detail", demande_id=demande.id)

            from AidFi.models.m_generique import TYPE_PIECE_CHOICES
            type_piece = request.POST.get("type_piece")
            if type_piece not in dict(TYPE_PIECE_CHOICES):
                type_piece = 'AUTRE'
            PieceJustificative.objects.get_or_create(
                demande=demande,
                document_ged=doc,
                defaults={'type_piece': type_piece, 'statut': 'VALIDE'}
            )
            messages.success(request, "Document ajouté et lié à la demande.")
            return redirect("AidFi:afase_detail", demande_id=demande.id)
    else:
        form = DocumentGEDForm(user=request.user)

    return render(
        request, 
        "AidFi/afase_ajouter_document.html", 
        {
            "form": form,
            "demande": demande,
            "types_piece": __import__('AidFi.models.m_generique', fromlist=['x']).TYPE_PIECE_CHOICES,
            "type_initial": request.GET.get("type", ""),
        }
    )


# =============================================================================
# TÉLÉCHARGEMENT DU PDF OFFICIEL
# =============================================================================

@login_required
def afase_pdf(request, demande_id):
    demande = get_object_or_404(DemandeAFASE, pk=demande_id)

    if not (request.user.peut_agir_sur_objet(demande, "peut_voir") or circuit.controle_peut_voir(request.user, demande)
            or circuit.inspecteur_peut_voir(request.user, demande)):
        return HttpResponseForbidden("Accès refusé")

    buffer = generer_pdf_afase(demande)
    return FileResponse(
        buffer, 
        as_attachment=True, 
        filename=f"afase_{demande.id}.pdf"
    )


# =============================================================================
# COURRIER DE NOTIFICATION DE LA DÉCISION À L'USAGER
# =============================================================================

@login_required
def afase_notification(request, demande_id):
    demande = get_object_or_404(DemandeAFASE, pk=demande_id)
    decision = getattr(demande, "decision", None)
    if not decision or decision.type_decision not in ("ACCORD", "REFUS"):
        messages.error(request, "Aucune décision d'accord ou de refus à notifier.")
        return redirect("AidFi:afase_detail", demande_id=demande.id)
    if not (request.user.peut_agir_sur_objet(demande, "peut_voir") or circuit.inspecteur_peut_voir(request.user, demande)):
        return HttpResponseForbidden("Accès refusé")
    from AidFi.services.afase_documents import notification_pdf
    return FileResponse(notification_pdf(demande), as_attachment=True,
                        filename=f"notification_afase_{demande.id}.pdf")


# =============================================================================
# RECOURS CONTRE UN REFUS (procédure externe : CID en garde la trace)
# =============================================================================

@login_required
def afase_recours(request, demande_id):
    from datetime import date as _date
    from AidFi.models.m_recours import RecoursAFASE
    from AidFi.services import afase_recours as svc
    demande = get_object_or_404(DemandeAFASE, pk=demande_id)
    if request.method != "POST":
        return redirect("AidFi:afase_detail", demande_id=demande.id)
    if not svc.peut_gerer(request.user, demande):
        return HttpResponseForbidden("Accès refusé : réservé au décideur (cadre de la MDS ou inspecteur), "
                                     "sur une AFASE refusée.")

    def _jour(nom):
        try:
            return _date.fromisoformat(request.POST.get(nom, ""))
        except ValueError:
            return None

    recours = getattr(demande, "recours", None)
    action = request.POST.get("action")
    if action == "enregistrer" and not recours:
        date_recours = _jour("date_recours")
        type_recours = request.POST.get("type_recours")
        if not date_recours or date_recours > timezone.localdate() or type_recours not in dict(RecoursAFASE.TYPES):
            messages.error(request, "Indiquez le type et la date du recours (pas dans le futur).")
        else:
            RecoursAFASE.objects.create(demande=demande, type_recours=type_recours, date_recours=date_recours,
                                        commentaire=request.POST.get("commentaire", "").strip(),
                                        enregistre_par=request.user)
            messages.success(request, "Recours enregistré.")
    elif action == "issue" and recours and recours.issue == "EN_COURS":
        issue = request.POST.get("issue")
        date_issue = _jour("date_issue")
        if issue not in ("ACCORD", "REJET", "DESISTEMENT") or not date_issue or date_issue < recours.date_recours \
                or date_issue > timezone.localdate():
            messages.error(request, "Indiquez l'issue et sa date (postérieure au recours, pas dans le futur).")
        else:
            with transaction.atomic():
                recours.issue, recours.date_issue = issue, date_issue
                commentaire = request.POST.get("commentaire", "").strip()
                if commentaire:
                    recours.commentaire = (recours.commentaire + "\n" if recours.commentaire else "") + commentaire
                recours.save()
                if issue == "ACCORD":
                    nouvelle = svc.creer_nouvelle_demande(recours, request.user)
                    messages.success(request, f"Recours abouti : la nouvelle AFASE n° {nouvelle.pk} est déposée, "
                                              "prête pour la décision.")
                    return redirect("AidFi:afase_detail", demande_id=nouvelle.id)
            messages.success(request, "Issue du recours enregistrée.")
    else:
        messages.error(request, "Action impossible.")
    return redirect("AidFi:afase_detail", demande_id=demande.id)


# Alias pour compatibilité
afase_creer = afase_creer_ou_modifier


# =============================================================================
# INSPECTEUR ENFANCE-FAMILLE : AFASE des familles avec une mesure ASE
# =============================================================================

@login_required
def afase_inspecteur(request):
    if not request.user.a_la_capacite("ip_pief"):
        return HttpResponseForbidden("Accès réservé aux inspecteurs enfance-famille.")
    qs = (DemandeAFASE.objects.filter(mesure_ase__in=("ENFANT_CONFIE", "ASSISTANCE_EDUCATIVE"))
          .exclude(statut="BROUILLON").select_related("beneficiaire", "beneficiaire__mds").order_by("-date_creation"))
    return render(request, "AidFi/afase_inspecteur.html", {
        "a_decider": [d for d in qs if d.statut == "DEPOSEE"],
        "traitees": [d for d in qs if d.statut != "DEPOSEE"][:50],
    })


# =============================================================================
# RÉFÉRENTIEL D'AIDE À LA DÉCISION (import / export JSON)
# =============================================================================

@login_required
def referentiel_afase(request):
    """Consultation par les cadres ; import et export par l'administration."""
    import json
    from django.http import HttpResponse
    from AidFi.services import aide_decision
    from AidFi.models.m_referentiel import ParametresAides, ReferentielMotifAFASE
    user = request.user
    admin = user.is_superuser or user.a_la_capacite("peut_administrer")
    if not (admin or user.a_la_capacite("peut_decider") or user.a_la_capacite("ip_pief")):
        return HttpResponseForbidden("Accès refusé")
    if request.GET.get("export") and admin:
        r = HttpResponse(json.dumps(aide_decision.exporter(), ensure_ascii=False, indent=2),
                         content_type="application/json; charset=utf-8")
        r["Content-Disposition"] = 'attachment; filename="referentiel_afase.json"'
        return r
    if request.method == "POST":
        if not admin:
            return HttpResponseForbidden("Import réservé à l'administration.")
        fichier = request.FILES.get("fichier")
        try:
            if not fichier or fichier.size > 512 * 1024:
                raise ValueError("Choisissez un fichier JSON (512 Ko au maximum).")
            messages.success(request, aide_decision.importer(json.loads(fichier.read().decode("utf-8"))))
        except (ValueError, UnicodeDecodeError) as e:
            messages.error(request, f"Import impossible : {e}")
        return redirect("AidFi:referentiel_afase")
    return render(request, "AidFi/referentiel_afase.html", {
        "parametres": ParametresAides.actuels(), "admin": admin,
        "motifs": ReferentielMotifAFASE.objects.prefetch_related("montants"),
    })
