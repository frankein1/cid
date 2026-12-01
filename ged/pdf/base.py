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

# ged/pdf/base.py

from io import BytesIO
from django.core.files.base import ContentFile
from reportlab.platypus import SimpleDocTemplate
from reportlab.lib.pagesizes import A4

from ged.models import DocumentGED


def generer_pdf(builder, context):
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )

    elements = builder(context)
    doc.build(elements)

    buffer.seek(0)
    return buffer


def generer_et_stocker_pdf(
    *,
    builder,
    context,
    content_object,
    type_document,
    titre,
    uploaded_by,
    confidentialite="RESTREINT",
):
    buffer = generer_pdf(builder, context)

    file = ContentFile(buffer.read(), name=f"{titre}.pdf")

    doc = DocumentGED(
        content_object=content_object,
        type_document=type_document,
        titre=titre,
        confidentialite=confidentialite,
        uploaded_by=uploaded_by,
    )

    doc._uploaded_file = file
    doc.save()

    return doc
