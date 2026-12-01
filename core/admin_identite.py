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
"""Administration → Identité du Département : nom, direction, logo, code, support (une seule fiche)."""

import base64

from django import forms
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html

from core.models import IdentiteDepartement

TYPES_ACCEPTES = ("image/png", "image/jpeg")


class IdentiteDepartementForm(forms.ModelForm):
    fichier_logo = forms.ImageField(required=False, label="Logo (PNG ou JPG, 1 Mo au plus)",
                                    help_text="Utilisé sur le site et en haut des courriers PDF.")
    retirer_logo = forms.BooleanField(required=False, label="Retirer le logo (les courriers réservent alors un cadre « Espace logo »)")

    class Meta:
        model = IdentiteDepartement
        fields = ["nom", "direction", "code", "courriel_support"]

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
    fields = ["nom", "direction", "code", "courriel_support", "apercu_logo", "fichier_logo", "retirer_logo", "date_maj"]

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
