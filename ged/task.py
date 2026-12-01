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

# ged/task.py
from datetime import timedelta

from django.utils import timezone

from ged.models import DocumentGED


def check_expiration_documents():
    """Marque les documents qui arrivent à expiration sous 30 jours."""
    limite = timezone.now().date() + timedelta(days=30)
    
    # On ne cible que les documents actifs de dossiers actifs
    docs_a_notifier = DocumentGED.objects.filter(
        statut='VALIDE',
        alerte_active=True,
        date_expiration__lte=limite,
        notification_envoyee=False
    )
    
    for doc in docs_a_notifier:
        # On vérifie si le bénéficiaire est toujours "Actif" avant de notifier
        if hasattr(doc.content_object, 'est_actif') and doc.content_object.est_actif:
            doc.notification_envoyee = True
            doc.save()
            doc.log_action('ALERTE_EXPIRATION', None, "Document arrivant à expiration.")

    return docs_a_notifier.count()
