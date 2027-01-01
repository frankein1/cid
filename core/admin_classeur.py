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

# core/admin_classeur.py
"""Administration → Classeur du Département (Excel) et Directions et services : voir core/classeur.py."""

from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import path

from core import classeur
from core.agents_import import MAX_LIGNES
from core.models import ClasseurDepartement, Service
from core.parametres_import import ErreurImport

SESSION = "classeur_departement"
TAILLE_MAX = 5 * 1024 * 1024


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ["code", "nom", "type_service", "service_parent", "actif"]
    list_filter = ["type_service", "actif"]
    search_fields = ["code", "nom"]
    fields = ["code", "nom", "type_service", "service_parent", "contact_email", "contact_telephone", "adresse",
              "responsable_designation", "commentaire", "ordre", "actif"]


class FichierClasseurForm(forms.Form):
    fichier = forms.FileField(label="Classeur Excel (.xlsx)")

    def clean_fichier(self):
        f = self.cleaned_data["fichier"]
        if f.size > TAILLE_MAX:
            raise forms.ValidationError("Fichier trop volumineux (5 Mo au plus).")
        return f


@admin.register(ClasseurDepartement)
class ClasseurDepartementAdmin(admin.ModelAdmin):
    """Réservé aux super-administrateurs : le classeur touche aux structures, aux droits et aux comptes."""

    def _autorise(self, request):
        return request.user.is_active and request.user.is_superuser

    def has_module_permission(self, request):
        return self._autorise(request)

    def has_view_permission(self, request, obj=None):
        return self._autorise(request)

    def has_change_permission(self, request, obj=None):
        return self._autorise(request)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_urls(self):
        return [path("classeur.xlsx", self.admin_site.admin_view(self.vue_export),
                     name="core_classeurdepartement_export")] + super().get_urls()

    def vue_export(self, request):
        if not self._autorise(request):
            raise PermissionDenied
        r = HttpResponse(classeur.exporter(),
                         content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        r["Content-Disposition"] = 'attachment; filename="CID_classeur_departement.xlsx"'
        return r

    def changelist_view(self, request, extra_context=None):
        if not self._autorise(request):
            raise PermissionDenied
        enregistrer = request.method == "POST" and request.POST.get("etape") == "enregistrer"
        form = FichierClasseurForm(*((request.POST, request.FILES) if request.method == "POST" and not enregistrer else ()))
        erreur, compte_rendu = "", None
        try:
            if enregistrer:
                grilles = request.session.pop(SESSION, None)
                if not grilles:
                    raise ErreurImport("Analyse expirée : déposez de nouveau le classeur.")
                bilan = classeur.traiter(grilles, request.user, enregistrer=True)
                messages.success(request, "Classeur enregistré. " + " ; ".join(
                    f"{b['onglet']} : {b['resume']['creation']} créé(s), {b['resume']['modification']} complété(s)"
                    for b in bilan) + ".")
                if any(b["onglet"] == classeur.AGENTS and b["resume"]["creation"] for b in bilan):
                    messages.info(request, "Les comptes créés n'ont pas encore de mot de passe : le jour de la remise, "
                                           "liste des utilisateurs, action « Réinitialiser le mot de passe ». "
                                           "Avec ProConnect, rien à faire.")
                return redirect("admin:core_classeurdepartement_changelist")
            if form.is_bound and form.is_valid():
                request.session.pop(SESSION, None)
                grilles = classeur.lire(form.cleaned_data["fichier"].read())
                compte_rendu = classeur.traiter(grilles, request.user)
                if not any(b["resume"]["erreur"] for b in compte_rendu):
                    request.session[SESSION] = grilles
        except ErreurImport as exc:
            erreur = str(exc)
        total = {op: sum(b["resume"][op] for b in compte_rendu or []) for op in ("creation", "modification", "erreur")}
        return render(request, "admin/core/classeurdepartement/importer.html", {
            **self.admin_site.each_context(request), "title": "Classeur du Département (Excel)", "form": form,
            "erreur": erreur, "compte_rendu": compte_rendu, "total": total, "max_lignes": MAX_LIGNES,
            "a_enregistrer": not total["erreur"] and (total["creation"] or total["modification"])})
