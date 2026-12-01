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
