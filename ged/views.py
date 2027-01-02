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

# 📁 Emplacement : ged/views.py
# =============================================================================
# © AGPL3 - CID - Developpeur : Frederic COTTA
# Assistance technique: l'IA
# Interdiction de réutilisation commerciale
# =============================================================================

"""
ged/views.py - VERSION CONVERTIE CID 2026
Gestion Electronique des Documents avec stockage SeaweedFS
"""

import logging
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import (
    CreateView, DetailView, ListView, UpdateView, DeleteView
)
from django.db import transaction
from django.urls import reverse_lazy
from django.http import FileResponse, HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.views import View
from django.core.exceptions import PermissionDenied
from django.contrib.contenttypes.models import ContentType

from .models import (
    DocumentGED,
    DocumentType,
    HistoriqueDocument,
)
from .forms import DocumentGEDForm, DocumentTypeForm
from .effacement import depot_atomique
from .storage import LectureIndisponible, SeaweedFSStorage, texte_echec

from beneficiaire.models import Beneficiaire

logger = logging.getLogger(__name__)


class AccesVerifie(LoginRequiredMixin):
    """Connexion d'abord (sinon page de connexion), puis le contrôle propre à la page : une réponse de refus ou None."""
    def verifier(self):
        raise NotImplementedError

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        return self.verifier() or super().dispatch(request, *args, **kwargs)


# =============================================================================
# UPLOAD DOCUMENT
# =============================================================================

class DocumentUploadView(AccesVerifie, CreateView):
    """
    Téléversement de documents liés à un bénéficiaire.
    Sécurité :
    - capacité 'peut_creer'
    - barrière territoriale MDS
    """
    model = DocumentGED
    form_class = DocumentGEDForm
    template_name = 'ged/document_upload.html'

    def verifier(self):
        if not self.request.user.a_la_capacite('peut_creer'):
            raise PermissionDenied("Vous n'avez pas la capacité d'ajouter des documents.")
        self.beneficiaire = get_object_or_404(Beneficiaire, code_interne=self.kwargs.get('code_interne'))
        if not self.beneficiaire.peut_etre_vu_par(self.request.user):
            return HttpResponseForbidden("Accès refusé : périmètre territorial non autorisé.")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        return super().get_context_data(beneficiaire=self.beneficiaire, **kwargs)

    def form_valid(self, form):
        fichier = form.cleaned_data['file']
        document = form.save(commit=False)
        document.content_object = self.beneficiaire
        document.uploaded_by = self.request.user
        try:
            with depot_atomique():
                document.save()
                form.save_m2m()
                document.add_new_version(buffer=fichier, filename=fichier.name, user=self.request.user,
                                         raison="Dépôt sur la fiche de l'usager", request=self.request)
        except Exception as e:
            logger.exception("GED : dépôt refusé")
            document.pk = None                         # rien n'a été créé : le formulaire reste un nouveau dépôt
            form.add_error('file', texte_echec(e, "Erreur technique de stockage."))
            return self.form_invalid(form)

        messages.success(self.request, "Document archivé avec succès.")
        return redirect('ged:document_detail', pk=document.pk)


# =============================================================================
# CONSULTATION DOCUMENT
# =============================================================================

class DocumentDetailView(AccesVerifie, DetailView):
    """Affichage du document + historique."""
    model = DocumentGED
    template_name = 'ged/document_detail.html'
    context_object_name = 'document'

    def verifier(self):
        if not self.get_object().peut_etre_vu_par(self.request.user):
            return HttpResponseForbidden("Vous n'avez pas les droits pour consulter ce document.")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['historique'] = (
            self.object.historique.all()
            .order_by('-date_action')
        )
        return context


# =============================================================================
# LISTE DOCUMENTS
# =============================================================================

class DocumentListView(AccesVerifie, ListView):
    """Documents que l'agent peut lire (règles : ged/droits.py), pour toute la GED ou pour un usager."""
    model = DocumentGED
    template_name = 'ged/document_list.html'
    context_object_name = 'documents'
    paginate_by = 25

    def verifier(self):
        from .utils import get_documents_for_user
        self.documents = get_documents_for_user(self.request.user)
        self.beneficiaire = None
        code_interne = self.kwargs.get('code_interne')
        if code_interne:
            self.beneficiaire = get_object_or_404(Beneficiaire, code_interne=code_interne)
            self.documents = self.documents.filter(
                content_type=ContentType.objects.get_for_model(Beneficiaire), object_id=self.beneficiaire.pk)
            # Autre structure : la page ne s'ouvre que s'il y a un document à lire (ancien site, agent nommé)
            if not self.beneficiaire.peut_etre_vu_par(self.request.user) and not self.documents.exists():
                return HttpResponseForbidden("Accès refusé : périmètre territorial non autorisé.")

    def get_queryset(self):
        return self.documents.select_related('type_document', 'uploaded_by').order_by('-date_creation')

    def get_paginate_by(self, queryset):
        # Dossier d'un usager : tout sur une page, rangé par rubriques
        return None if self.kwargs.get('code_interne') else self.paginate_by

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.beneficiaire:
            from .utils import grouper_par_rubrique
            context['beneficiaire'] = self.beneficiaire
            context['rubriques'] = grouper_par_rubrique(context['documents'])
        return context


# =============================================================================
# TÉLÉCHARGEMENT
# =============================================================================

class DownloadDocumentView(LoginRequiredMixin, View):
    def get(self, request, pk):
        document = get_object_or_404(DocumentGED, pk=pk)

        if not document.peut_etre_vu_par(request.user):
            return HttpResponseForbidden()

        version = document.versions.first()
        # Anciens documents (V1) : le fichier est référencé sur le document lui-même
        fid = version.seaweedfs_id if version else document.seaweedfs_id
        if not fid:
            messages.error(request, "Aucun fichier disponible pour ce document.")
            return redirect("ged:document_detail", pk=document.pk)

        storage = SeaweedFSStorage()
        try:
            file_data = storage.open(fid)
        except FileNotFoundError:
            messages.error(request, "Ce fichier n'existe plus dans le stockage des documents. "
                                    "Prévenez l'administrateur de CID.")
            return redirect("ged:document_detail", pk=document.pk)
        except LectureIndisponible as e:
            messages.error(request, str(e))
            return redirect("ged:document_detail", pk=document.pk)

        document.log_action(
            "TELECHARGEMENT",
            request.user,
            "Téléchargement",
            request,
        )

        return FileResponse(
            file_data,
            as_attachment=True,
            filename=document.nom_fichier,
        )



# =============================================================================
# MODIFICATION MÉTADONNÉES
# =============================================================================

class DocumentUpdateView(AccesVerifie, UpdateView):
    """Modification de la fiche du document et, si un fichier est choisi, dépôt d'une nouvelle version."""
    model = DocumentGED
    form_class = DocumentGEDForm
    template_name = 'ged/document_form.html'
    context_object_name = 'document'

    def verifier(self):
        if not self.get_object().peut_etre_modifie_par(self.request.user):
            return HttpResponseForbidden("Droits insuffisants pour modifier ce document.")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        fichier = form.cleaned_data.get('file')
        document = form.save(commit=False)
        if 'date_expiration' in form.changed_data:
            document.notification_envoyee = False      # nouvelle échéance : l'alerte repart
        try:
            with depot_atomique():
                if fichier:
                    document.add_new_version(buffer=fichier, filename=fichier.name, user=self.request.user,
                                             raison="Fichier remplacé", request=self.request)
                document.save()
                form.save_m2m()
                document.log_action('MODIFICATION', self.request.user, "Mise à jour de la fiche", self.request)
        except Exception as e:
            logger.exception("GED : modification du document %s refusée", document.pk)
            form.add_error('file', texte_echec(e, "Erreur technique : rien n'a été modifié."))
            return self.form_invalid(form)
        messages.success(self.request, "Modifications enregistrées."
                         + (" Le nouveau fichier remplace l'ancien." if fichier else ""))
        return redirect('ged:document_detail', pk=document.pk)


# =============================================================================
# SUPPRESSION
# =============================================================================

class DocumentDeleteView(AccesVerifie, DeleteView):
    """Suppression du document ; ses fichiers sont ensuite effacés du stockage (ged/signals.py, ged/effacement.py)."""
    model = DocumentGED
    template_name = 'ged/document_confirm_delete.html'
    context_object_name = 'document'
    success_url = reverse_lazy('ged:document_list')

    def verifier(self):
        if not self.get_object().peut_etre_modifie_par(self.request.user):
            return HttpResponseForbidden("Droits de suppression insuffisants.")

    def form_valid(self, form):
        document = self.object
        with transaction.atomic():
            document.delete()
            HistoriqueDocument.objects.create(
                document=None, document_titre_archive=document.titre, action='SUPPRESSION', utilisateur=self.request.user,
                commentaire="Document et fichier supprimés", ip_address=self.request.META.get('REMOTE_ADDR'))
        messages.success(self.request, "Document définitivement supprimé.")
        return redirect(self.success_url)


# =============================================================================
# VALIDATION (CADRES)
# =============================================================================

@login_required
@require_POST
def validate_document(request, pk):
    """Validation manuelle réservée à la capacité 'peut_valider', sur un document que le cadre peut voir (MDS)."""
    document = get_object_or_404(DocumentGED, pk=pk)

    if not request.user.a_la_capacite('peut_valider'):
        return HttpResponseForbidden(
            "Capacité de validation requise."
        )
    if not document.peut_etre_modifie_par(request.user):
        return HttpResponseForbidden("Ce document ne relève pas de vos MDS.")

    document.statut = 'VALIDE'
    document.save()
    document.log_action(
        'VALIDATION',
        request.user,
        "Validation manuelle par cadre",
        request,
    )

    messages.success(
        request,
        "Le document a été validé et archivé."
    )
    return redirect('ged:document_detail', pk=document.pk)


# =============================================================================
# ADMINISTRATION TYPES
# =============================================================================

class _GestionDesTypes(AccesVerifie):
    model = DocumentType
    success_url = reverse_lazy('ged:document_type_list')

    def verifier(self):
        if not self.request.user.a_la_capacite('peut_administrer'):
            raise PermissionDenied


class DocumentTypeListView(_GestionDesTypes, ListView):
    template_name = 'ged/admin/type_list.html'
    context_object_name = 'types'


class DocumentTypeCreateView(_GestionDesTypes, CreateView):
    form_class = DocumentTypeForm
    template_name = 'ged/admin/type_form.html'


class DocumentTypeUpdateView(_GestionDesTypes, UpdateView):
    form_class = DocumentTypeForm
    template_name = 'ged/admin/type_form.html'


# -----------------------------------------------------------------------------
# État du chiffrement de la GED (super-administrateurs)
# -----------------------------------------------------------------------------
from django.contrib.auth.decorators import login_required, user_passes_test  # noqa: E402

from . import chiffrement  # noqa: E402


LOT_CHIFFREMENT = 50   # fichiers par clic (évite de dépasser le délai d'une requête web)


@login_required
@user_passes_test(lambda u: u.is_superuser)
def etat_chiffrement(request):
    g, erreur = None, None
    try:
        g = chiffrement.gestionnaire()
    except chiffrement.ErreurChiffrement as e:
        erreur = str(e)
    if request.method == "POST" and g and g.actif:
        from io import StringIO
        from django.core.management import call_command
        sortie, erreurs = StringIO(), StringIO()
        try:
            call_command("chiffrer_ged", max=LOT_CHIFFREMENT, stdout=sortie, stderr=erreurs)
            messages.success(request, sortie.getvalue().strip())
        except Exception as e:
            messages.error(request, f"Chiffrement interrompu : {e}")
        if erreurs.getvalue().strip():
            messages.error(request, erreurs.getvalue().strip()[:500])
        return redirect("ged:etat_chiffrement")
    return render(request, "ged/etat_chiffrement.html", {
        "actif": bool(g and g.actif), "gestionnaire": g.nom if g else "—", "cle_id": g.cle_id if g else "—",
        "erreur": erreur, "algo": chiffrement.ALGO,
    })
