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

# protection_enfance/management/commands/migrate_signalements_crip.py
from django.core.management.base import BaseCommand
from protection_enfance.models.signalements import SignalementCRIP
from protection_enfance.models.informations_preoccupantes import InformationPreoccupante, HistoriqueAction


class Command(BaseCommand):
help = "Migrer SignalementCRIP -> InformationPreoccupante"


def handle(self, *args, **options):
total = SignalementCRIP.objects.count()
self.stdout.write(f"Migration de {total} signalements CRIP")
for s in SignalementCRIP.objects.all():
ip = InformationPreoccupante.create_with_numero(
auteur = getattr(s, 'auteur', None),
enfant_nom = getattr(s, 'enfant_nom', '') or getattr(s, 'nom_enfant', ''),
enfant_date_naissance = getattr(s, 'enfant_date_naissance', None),
origine = 'PARTENAIRE' if getattr(s, 'auteur', '') else 'AUTRE',
description = getattr(s, 'detail', '') or getattr(s, 'description', ''),
)
HistoriqueAction.objects.create(
information=ip,
action="Migré depuis SignalementCRIP",
commentaire=f"Origine id {s.pk}"
)
self.stdout.write(f"Migré {s.pk} -> {ip.numero}")
self.stdout.write("Terminé")
