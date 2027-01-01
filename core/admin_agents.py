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

# core/admin_agents.py
"""Administration → Utilisateurs → « Importer des agents (CSV) » : voir core/agents_import.py."""

from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import path

from core import agents_import
from core.missions import MISSIONS

SESSION = "import_agents_csv"
TAILLE_MAX = 2 * 1024 * 1024


class FichierAgentsForm(forms.Form):
    fichier = forms.FileField(label="Fichier CSV des agents")

    def clean_fichier(self):
        f = self.cleaned_data["fichier"]
        if f.size > TAILLE_MAX:
            raise forms.ValidationError("Fichier trop volumineux (2 Mo au plus).")
        return f


class ImportAgentsMixin:
    """Pages d'import et d'export des agents, à ajouter à l'administration des utilisateurs."""

    def _peut_importer(self, request):
        return self.has_add_permission(request) and self.has_change_permission(request)

    def get_urls(self):
        vue = self.admin_site.admin_view
        return [
            path("importer/", vue(self.vue_importer), name="core_user_importer"),
            path("importer/modele.csv", vue(self.vue_modele), name="core_user_importer_modele"),
            path("importer/agents.csv", vue(self.vue_exporter), name="core_user_importer_agents"),
        ] + super().get_urls()

    def changelist_view(self, request, extra_context=None):
        return super().changelist_view(request, {**(extra_context or {}), "peut_importer": self._peut_importer(request)})

    def _telecharger(self, request, contenu, nom):
        if not self._peut_importer(request):
            raise PermissionDenied
        r = HttpResponse(contenu(), content_type="text/csv; charset=utf-8")
        r["Content-Disposition"] = f'attachment; filename="{nom}"'
        return r

    def vue_modele(self, request):
        return self._telecharger(request, agents_import.modele, "CID_modele_agents.csv")

    def vue_exporter(self, request):
        return self._telecharger(request, agents_import.exporter, "CID_agents.csv")

    def vue_importer(self, request):
        """Deux temps : le fichier est analysé et montré, puis enregistré après confirmation."""
        from mds.models import MDS
        if not self._peut_importer(request):
            raise PermissionDenied
        enregistrer = request.method == "POST" and request.POST.get("etape") == "enregistrer"
        form = FichierAgentsForm(*((request.POST, request.FILES) if request.method == "POST" and not enregistrer else ()))
        erreur, lignes = "", None
        try:
            if enregistrer:
                texte = request.session.pop(SESSION, None)
                if not texte:
                    raise agents_import.ErreurImport("Analyse expirée : déposez de nouveau le fichier.")
                bilan = agents_import.importer(texte, request.user)
                messages.success(request, f"Import terminé : {bilan['creation']} compte(s) créé(s), "
                                          f"{bilan['modification']} complété(s), {bilan['inchange']} inchangé(s).")
                if bilan["creation"]:
                    messages.info(request, "Les comptes créés n'ont pas encore de mot de passe. Le jour de la remise, "
                                           "cochez les agents ci-dessous, puis action « Réinitialiser le mot de passe ». "
                                           "Avec ProConnect, rien à faire.")
                return redirect("admin:core_user_changelist")
            if form.is_bound and form.is_valid():
                request.session.pop(SESSION, None)
                texte = agents_import._decoder(form.cleaned_data["fichier"].read())
                lignes = agents_import.analyser(texte, request.user)
                if not any(ligne["erreurs"] for ligne in lignes):
                    request.session[SESSION] = texte
        except agents_import.ErreurImport as exc:
            erreur = str(exc)
        resume = agents_import.resume(lignes) if lignes is not None else None
        return render(request, "admin/core/user/importer.html", {
            **self.admin_site.each_context(request), "title": "Importer des agents (CSV)", "form": form,
            "erreur": erreur, "lignes": lignes, "resume": resume, "missions": MISSIONS, "max_lignes": agents_import.MAX_LIGNES,
            "titre_structure": agents_import.titres()[agents_import.COLONNES.index("mds")],
            "a_enregistrer": bool(resume and not resume["erreur"] and (resume["creation"] or resume["modification"])),
            "profils": request.user.profils_attribuables(), "liste_mds": MDS.objects.filter(active=True)})
