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

# core/admin_identite.py
"""Administration → Identité du Département : nom, direction, logo, code, support, signature, tribunaux, ARS
(une seule fiche)."""

import base64

from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils.html import format_html

from core import parametres_import
from core.identite import oublier_identite
from core.models import IdentiteDepartement, ImportGeneralParametres

TYPES_ACCEPTES = ("image/png", "image/jpeg")


class IdentiteDepartementForm(forms.ModelForm):
    fichier_logo = forms.ImageField(required=False, label="Logo (PNG ou JPG, 1 Mo au plus)",
                                    help_text="Utilisé sur le site et en haut des courriers PDF.")
    retirer_logo = forms.BooleanField(required=False, label="Retirer le logo (les courriers réservent alors un cadre « Espace logo »)")

    class Meta:
        model = IdentiteDepartement
        fields = ["nom", "direction", "code", "courriel_support", "signature_delegation", "tribunaux", "adresse_ars"]

    def clean_fichier_logo(self):
        f = self.cleaned_data.get("fichier_logo")
        if f:
            if f.size > 1024 * 1024:
                raise forms.ValidationError("Image trop lourde (1 Mo au plus).")
            if getattr(f, "content_type", "") not in TYPES_ACCEPTES:
                raise forms.ValidationError("Format accepté : PNG ou JPG.")
        return f

    def save(self, commit=True):
        obj = super().save(commit=False)
        f = self.cleaned_data.get("fichier_logo")
        if f:
            obj.logo, obj.type_logo = f.read(), f.content_type
        elif self.cleaned_data.get("retirer_logo"):
            obj.logo, obj.type_logo = None, ""
        if commit:
            obj.save()
        return obj


@admin.register(IdentiteDepartement)
class IdentiteDepartementAdmin(admin.ModelAdmin):
    form = IdentiteDepartementForm
    readonly_fields = ["apercu_logo", "date_maj"]
    fields = ["nom", "direction", "code", "courriel_support", "apercu_logo", "fichier_logo", "retirer_logo",
              "signature_delegation", "tribunaux", "adresse_ars", "date_maj"]

    @admin.display(description="Logo actuel")
    def apercu_logo(self, obj):
        if not obj or not obj.logo:
            return "Aucun : les courriers réservent un cadre « Espace logo »."
        donnees = base64.b64encode(bytes(obj.logo)).decode()
        return format_html('<img src="data:{};base64,{}" alt="Logo du Département" style="max-height:80px;max-width:240px">',
                           obj.type_logo or "image/png", donnees)

    def has_add_permission(self, request):
        return not IdentiteDepartement.objects.exists() and super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        # une seule fiche : on ouvre directement sa page
        fiche = IdentiteDepartement.objects.first()
        if fiche:
            return redirect(reverse("admin:core_identitedepartement_change", args=[fiche.pk]))
        return redirect(reverse("admin:core_identitedepartement_add"))


class FichierParametresForm(forms.Form):
    fichier = forms.FileField(label="Fichier CSV (modele;champ;valeur)")


@admin.register(ImportGeneralParametres)
class ImportGeneralParametresAdmin(admin.ModelAdmin):
    """Administration → Import général des paramètres : un seul CSV pour tout ce qui est propre au Département
    (identité, signature, tribunaux, ARS, règles du RDAS, plafonds). Voir core/parametres_import.py."""

    def _autorise(self, request):
        return request.user.is_active and request.user.has_perm("core.change_identitedepartement")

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
        return [path("parametres.csv", self.admin_site.admin_view(self.vue_export),
                     name="core_importgeneralparametres_export")] + super().get_urls()

    def vue_export(self, request):
        if not self._autorise(request):
            raise PermissionDenied
        r = HttpResponse(parametres_import.exporter(), content_type="text/csv; charset=utf-8")
        r["Content-Disposition"] = 'attachment; filename="CID_parametres_departement.csv"'
        return r

    def changelist_view(self, request, extra_context=None):
        if not self._autorise(request):
            raise PermissionDenied
        form = FichierParametresForm(request.POST or None, request.FILES or None)
        erreur = ""
        if request.method == "POST" and form.is_valid():
            try:
                n = parametres_import.importer(form.cleaned_data["fichier"].read())
            except parametres_import.ErreurImport as exc:
                erreur = str(exc)
            else:
                oublier_identite()
                messages.success(request, f"{n} paramètre(s) importé(s).")
                return redirect("admin:core_importgeneralparametres_changelist")
        return render(request, "admin/core/importgeneralparametres/importer.html", {
            "form": form, "erreur": erreur, "title": "Import général des paramètres",
            "modeles": list(parametres_import.MODELES), **self.admin_site.each_context(request)})
