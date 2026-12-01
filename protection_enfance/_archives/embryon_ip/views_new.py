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

from django.shortcuts import render
from django.contrib.auth.decorators import login_required

# VUES TABLEAU DE BORD
@login_required
def dashboard_ase(request):
    """Tableau de bord ASE"""
    return render(request, 'protection_enfance/dashboard/ase.html')

@login_required
def dashboard_crip(request):
    """Tableau de bord CRIP"""
    return render(request, 'protection_enfance/dashboard/crip.html')

# VUES INFORMATIONS PRÉOCCUPANTES
@login_required
def ip_liste(request):
    """Liste des Informations Préoccupantes"""
    return render(request, 'protection_enfance/informations_preoccupantes/liste.html')

@login_required
def ip_creation(request):
    """Création d'une IP"""
    return render(request, 'protection_enfance/informations_preoccupantes/creation.html')

@login_required
def ip_detail(request, ip_id):
    """Détail d'une IP"""
    return render(request, 'protection_enfance/informations_preoccupantes/detail.html')

# VUES PLACEMENTS
@login_required
def placements_liste(request):
    """Liste des placements"""
    return render(request, 'protection_enfance/placements/liste.html')

@login_required
def placement_detail(request, placement_id):
    """Détail d'un placement"""
    return render(request, 'protection_enfance/placements/detail.html')
