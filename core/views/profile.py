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

# core/views/profile.py

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import IntegrityError
from core.forms import UserProfileForm
try:
    from mds.models import UserMDSProfile
except ImportError:
    UserMDSProfile = None

@login_required
def mon_profil(request):
    """Page affichant et permettant de modifier le profil de l'utilisateur connecté."""
    utilisateur = request.user
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=utilisateur)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, "Votre profil a été mis à jour avec succès.")
                return redirect('core:mon_profil')
            except IntegrityError as e:
                messages.error(request, f"Erreur lors de la sauvegarde : {e}")
        else:
            messages.error(request, "Veuillez corriger les erreurs dans le formulaire.")
    else:
        form = UserProfileForm(instance=utilisateur)

    context = {
        'utilisateur': utilisateur,
        'title': 'Mon profil',
        'form': form,
    }
    return render(request, 'core/mon_profil.html', context)
