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

# protection_enfance/informations_preoccupantes/models/signalements.py

class SignalementCRIP(models.Model):
    """Signalement conforme au processus CD13"""
    
    # Identification
    numero_signalement = models.CharField(max_length=20, unique=True)  # Format: IP-2024-001234
    date_reception = models.DateTimeField(auto_now_add=True)
    
    # Origine (conforme aux catégories du guide)
    ORIGINES = [
        ('PROFESSIONNEL', 'Professionnel'),
        ('PARTICULIER', 'Particulier'),
        ('SIGNALEMENT_AUTO', 'Signalement automatique'),
        ('AUTRE_SERVICE', 'Autre service départemental'),
    ]
    origine = models.CharField(max_length=50, choices=ORIGINES)
    
    # Signalant (si professionnel)
    signalant_nom = models.CharField(max_length=100, blank=True)
    signalant_qualite = models.CharField(max_length=100, blank=True)
    signalant_structure = models.CharField(max_length=200, blank=True)
    signalant_contact = models.TextField(blank=True)
    
    # Confidentialité
    confidentialite_signalant = models.BooleanField(
        default=False,
        verbose_name="Signalant demande la confidentialité"
    )
