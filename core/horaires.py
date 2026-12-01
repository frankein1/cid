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
# core/horaires.py
"""Saisie des heures et dates en 24 h, quel que soit l'appareil (pas de sélecteur natif 12 h / 24 h).
Les rendez-vous se saisissent par pas de 10 minutes."""
import re
from datetime import date, datetime, time

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

PATTERN_HEURE = r"([01]\d|2[0-3]):[0-5]\d"
PATTERN_DATE_HEURE = r"\d{2}/\d{2}/\d{4} " + PATTERN_HEURE
# Saisie tolérée : les deux-points sont facultatifs (1500 = 15:00), idem pour les barres (17112000 = 17/11/2000)
PATTERN_HEURE_SAISIE = r"([01]\d|2[0-3]):?[0-5]\d"
PATTERN_DATE_HEURE_SAISIE = r"\d{2}/?\d{2}/?\d{4}( \d{2}:?\d{2})?"
MESSAGE_PAS_DE_DIX = "Les horaires se saisissent par pas de 10 minutes (00, 10, 20, 30, 40 ou 50)."


class TexteHoraire(forms.TimeInput):
    """Heure HH:MM en 24 h, saisie texte (pas de sélecteur natif)."""
    input_type = 'text'

    def __init__(self, attrs=None, format=None):
        base = {'placeholder': 'HH:MM', 'pattern': PATTERN_HEURE_SAISIE, 'maxlength': '5', 'inputmode': 'numeric',
                'autocomplete': 'off'}
        super().__init__(attrs={**base, **(attrs or {})}, format='%H:%M')


class TexteDateHeure(forms.DateTimeInput):
    """Date et heure JJ/MM/AAAA HH:MM en 24 h, saisie texte."""
    input_type = 'text'

    def __init__(self, attrs=None, format=None):
        base = {'placeholder': 'JJ/MM/AAAA HH:MM', 'pattern': PATTERN_DATE_HEURE_SAISIE, 'maxlength': '16',
                'inputmode': 'numeric', 'autocomplete': 'off'}
        super().__init__(attrs={**base, **(attrs or {})}, format='%d/%m/%Y %H:%M')


def normaliser_heure(texte):
    """1500 ou 15:00 -> 15:00 ; renvoie le texte inchangé si la forme n'est pas reconnue."""
    texte = (texte or '').strip()
    m = re.fullmatch(r"(\d{2}):?(\d{2})", texte)
    return f"{m.group(1)}:{m.group(2)}" if m else texte


def normaliser_date_heure(texte):
    """17112000 1500, 17/11/2000 15:00 ou 17112000 -> 17/11/2000 15:00 (ou 17/11/2000 si pas d'heure)."""
    texte = (texte or '').strip()
    m = re.fullmatch(r"(\d{2})/?(\d{2})/?(\d{4})(?:\s+(\d{2}):?(\d{2}))?", texte)
    if not m:
        return texte
    jour, mois, annee, heure, minute = m.groups()
    base = f"{jour}/{mois}/{annee}"
    return f"{base} {heure}:{minute}" if heure else base


def lire_heure(texte):
    """Heure saisie (HH:MM ou HHMM) -> time, ou None si vide ou invalide."""
    texte = normaliser_heure(texte)
    if not re.fullmatch(PATTERN_HEURE, texte):
        return None
    return datetime.strptime(texte, '%H:%M').time()


def lire_date_heure(texte):
    """Date et heure saisies (JJ/MM/AAAA HH:MM, JJMMAAAA HHMM, ou format ISO des anciens liens) -> datetime aware (heure de Paris)."""
    texte = normaliser_date_heure(texte)
    for fmt in ('%d/%m/%Y %H:%M', '%Y-%m-%dT%H:%M'):
        try:
            naive = datetime.strptime(texte, fmt)
        except ValueError:
            continue
        return timezone.make_aware(naive) if timezone.is_naive(naive) else naive
    return None


def lire_jour(texte):
    """Date ISO (AAAA-MM-JJ, type date du navigateur) -> date, ou None."""
    try:
        return date.fromisoformat((texte or '').strip())
    except ValueError:
        return None


def verifier_pas_de_dix(heure):
    if heure is not None and heure.minute % 10:
        raise ValidationError(MESSAGE_PAS_DE_DIX)
    return heure


def verifier_pas_de_dix_date_heure(moment):
    if moment is not None and moment.minute % 10:
        raise ValidationError(MESSAGE_PAS_DE_DIX)
    return moment


class HeureSaisie(forms.TimeField):
    """Champ heure qui accepte 15:00 comme 1500."""

    def to_python(self, value):
        if isinstance(value, str):
            value = normaliser_heure(value)
        return super().to_python(value)


class DateHeureSaisie(forms.DateTimeField):
    """Champ date et heure qui accepte 17/11/2000 15:00 comme 17112000 1500."""

    def to_python(self, value):
        if isinstance(value, str):
            value = normaliser_date_heure(value)
        return super().to_python(value)
