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
# AidFi/services/afase_pdf.py

from io import BytesIO
import os

from django.conf import settings
from django.utils import timezone

from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.enums import TA_CENTER
from reportlab.lib import colors
from reportlab.lib.units import cm

from AidFi.models.m_afase import DemandeAFASE
from core.signature import libelle_signature

LOGO_PATH = os.path.join(settings.BASE_DIR, "static/img/logoCD13.png")


def get_ditas_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="TitreOfficiel",
        parent=styles["Heading1"],
        alignment=TA_CENTER,
        fontSize=16,
        leading=20,
        spaceAfter=20,
        fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        name="SectionHeader",
        parent=styles["Heading2"],
        fontSize=12,
        leading=14,
        color=colors.blue,
        spaceBefore=15,
        spaceAfter=10,
        fontName="Helvetica-Bold",
        underline=True,
    ))
    styles.add(ParagraphStyle(
        name="DataLabel",
        parent=styles["Normal"],
        fontSize=10,
        fontName="Helvetica-Bold",
    ))
    return styles


def draw_page_template(canvas, doc):
    """
    Template d'en-tête et pied de page.
    Logo et ligne de séparation : UNIQUEMENT sur la première page.
    Pied de page : UNIQUEMENT sur la première page (sortie recto-verso).
    """
    canvas.saveState()
    
    if doc.page == 1:
        if os.path.exists(LOGO_PATH):
            try:
                canvas.drawImage(
                    LOGO_PATH,
                    x=1.5 * cm,
                    y=A4[1] - 3 * cm,
                    width=5 * cm,
                    preserveAspectRatio=True,
                    mask="auto",
                )
            except Exception:
                pass
        
        canvas.setLineWidth(0.5)
        canvas.line(1.5 * cm, A4[1] - 3.2 * cm, A4[0] - 1.5 * cm, A4[1] - 3.2 * cm)
        
        canvas.setFont("Helvetica", 8)
        date_gen = timezone.localtime(timezone.now()).strftime("%d/%m/%Y à %H:%M")
        canvas.drawString(1.5 * cm, 1 * cm, f"SI DITAS - Document Officiel - Généré le {date_gen}")
        canvas.drawRightString(A4[0] - 1.5 * cm, 1 * cm, f"Page {doc.page}")
    
    canvas.restoreState()


def _money(value):
    try:
        return f"{float(value):.2f} €"
    except Exception:
        return "0.00 €"


def generer_section_documents(demande, styles):
    pieces = demande.pieces_justificatives.select_related('document_ged').all()
    if not pieces:
        return [Paragraph("Aucune pièce jointe.", styles['Normal'])]

    elements = []
    elements.append(Paragraph("VI. PIÈCES JOINTES", styles['SectionHeader']))
    for piece in pieces:
        doc = piece.document_ged
        if doc:
            ligne = f"• {doc.titre} ({doc.get_confidentialite_display()})"
            if piece.obligatoire:
                ligne += " [OBLIGATOIRE]"
            elements.append(Paragraph(ligne, styles['Normal']))
    return elements


def generer_pdf_afase(demande: DemandeAFASE):
    """PDF officiel de la demande : formulaire sur le modèle de l'imprimé de la direction enfance-famille."""
    from AidFi.services.afase_documents import formulaire_pdf
    return formulaire_pdf(demande)


def generer_pdf_afase_v1(demande: DemandeAFASE):
    """Ancienne mise en page (conservée, plus appelée)."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=3.5 * cm,
        bottomMargin=2 * cm,
    )
    elements = []
    styles = get_ditas_styles()

    benef = demande.beneficiaire
    evaluation = getattr(demande, "evaluation_afase", None)
    budget = getattr(demande, "budget", None)
    decision = getattr(demande, "decision", None)

    elements.append(Paragraph("DEMANDE D'AIDE FINANCIÈRE AFASE", styles["TitreOfficiel"]))
   
    info_dossier = [
        [
            Paragraph(f"<b>Dossier ID :</b> {demande.id}", styles["Normal"]),
            Paragraph(
                f"<b>Date :</b> {demande.date_creation.strftime('%d/%m/%Y') if getattr(demande, 'date_creation', None) else '-'}",
                styles["Normal"],
            ),
        ]
    ]
    elements.append(Table(info_dossier, colWidths=[9 * cm, 9 * cm]))
    elements.append(Spacer(1, 10))

    elements.append(Paragraph("I. IDENTITÉ DU BÉNÉFICIAIRE", styles["SectionHeader"]))
    data_identite = [
        ["Nom de famille :", (benef.nom or "").upper()],
        ["Prénom :", benef.prenom or ""],
        ["Date de naissance :", benef.date_naissance.strftime("%d/%m/%Y") if benef.date_naissance else "Non renseignée"],
        ["N° GENESIS :", demande.numero_genesis or "Néant"],
        ["Code interne :", getattr(benef, "code_interne", None) or "N/C"],
    ]
    t_identite = Table(data_identite, colWidths=[5 * cm, 13 * cm])
    t_identite.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.2, colors.lightgrey),
    ]))
    elements.append(t_identite)

    enfants = list(demande.enfants.all()) if hasattr(demande, 'enfants') else []
    if enfants:
        elements.append(Paragraph("Enfants concernés par la demande", styles["SectionHeader"]))
        elements.append(Paragraph("<br/>".join(
            f"{'☒' if e.concerne else '☐'} {e}" + (f" – {e.date_naissance:%d/%m/%Y}" if e.date_naissance else "")
            + (" (date d'accouchement prévue)" if e.a_naitre else "") + (f" – {e.sexe}" if e.sexe else "")
            + (f" – {e.situation}" if e.situation else "") for e in enfants), styles["Normal"]))

    elements.append(Paragraph("II. CONTEXTE ET ÉVALUATION", styles["SectionHeader"]))
    elements.append(Paragraph(f"<b>Avis du travailleur social :</b> {demande.get_avis_ts_display()}", styles["Normal"]))
    elements.append(Spacer(1, 5))
    elements.append(Paragraph("<b>Code instruction :</b>", styles["DataLabel"]))
    elements.append(Paragraph(getattr(evaluation, "code_instruction", "") or "Non renseigné", styles["Normal"]))
    elements.append(Spacer(1, 5))
    if getattr(evaluation, "situation_sociale", ""):
        elements.append(Paragraph("<b>Situation familiale et problématique budgétaire :</b>", styles["DataLabel"]))
        elements.append(Paragraph(evaluation.situation_sociale, styles["Normal"]))
        elements.append(Spacer(1, 5))
    elements.append(Paragraph("<b>Analyse de la situation :</b>", styles["DataLabel"]))
    elements.append(Paragraph(getattr(evaluation, "analyse_problematique", "") or "Aucune analyse détaillée fournie.", styles["Normal"]))
    elements.append(Spacer(1, 5))
    elements.append(Paragraph("<b>Justification de la demande :</b>", styles["DataLabel"]))
    elements.append(Paragraph(getattr(evaluation, "justification_demande", "") or "Néant.", styles["Normal"]))
    elements.append(Spacer(1, 5))
    for libelle, attr in (("Plan d'action élaboré avec la famille", "plan_action"),
                          ("Affectation ciblée de l'aide", "affectation_aide"),
                          ("Parcours d'insertion (16-21 ans)", "parcours_insertion")):
        if getattr(evaluation, attr, ""):
            elements.append(Paragraph(f"<b>{libelle} :</b>", styles["DataLabel"]))
            elements.append(Paragraph(getattr(evaluation, attr), styles["Normal"]))
            elements.append(Spacer(1, 5))
    if getattr(evaluation, "adhesion_famille", ""):
        elements.append(Paragraph(f"<b>Adhésion de la famille au plan d'aide :</b> {evaluation.get_adhesion_famille_display()}", styles["Normal"]))
        elements.append(Spacer(1, 5))
    elements.append(Paragraph("<b>Commentaire familial :</b>", styles["DataLabel"]))
    elements.append(Paragraph(getattr(evaluation, "commentaire_familial", "") or "Aucun commentaire.", styles["Normal"]))

    elements.append(Paragraph("III. ÉLÉMENTS BUDGÉTAIRES (MENSUELS)", styles["SectionHeader"]))

    def bloc_budget(blocs, colonnes):
        if not blocs:
            return Paragraph("Aucune donnée.", styles["Normal"])
        rows = []
        for titre, lignes in blocs:
            rows.append(f"<b>{titre}</b>")
            for libelle, valeurs in lignes:
                montants = " / ".join(f"{lib.lower()} {float(valeurs.get(col) or 0):.2f} €" for col, lib in colonnes
                                      if valeurs.get(col))
                rows.append(f"• {libelle} : {montants}")
        return Paragraph("<br/>".join(rows), styles["Normal"])

    from AidFi.services import budget_afase
    affichage = budget.affichage if budget else {'ancien': True, 'ressources': [], 'charges': []}
    if affichage['ancien']:
        cell_r = Paragraph("<br/>".join(f"• {k} : {float(v):.2f} €" for k, v in affichage['ressources']) or "Aucune donnée.", styles["Normal"])
        cell_c = Paragraph("<br/>".join(f"• {k} : {float(v):.2f} €" for k, v in affichage['charges']) or "Aucune donnée.", styles["Normal"])
    else:
        cell_r = bloc_budget(affichage['ressources'], budget_afase.COLONNES_RESSOURCES)
        cell_c = bloc_budget(affichage['charges'], budget_afase.COLONNES_CHARGES)
    data_budget = [
        [Paragraph("<b>RESSOURCES</b>", styles["Normal"]), Paragraph("<b>CHARGES</b>", styles["Normal"])],
        [cell_r, cell_c],
    ]
    t_budget = Table(data_budget, colWidths=[9 * cm, 9 * cm])
    t_budget.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (1, 0), colors.whitesmoke),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    elements.append(t_budget)
    elements.append(Spacer(1, 10))
    if budget:
        t = budget.totaux
        elements.append(Paragraph(
            f"<b>Total des ressources :</b> {_money(t['ressources'])} &nbsp; <b>Charges payées :</b> {_money(t['charges_payees'])}"
            f" &nbsp; <b>Charges non payées :</b> {_money(t['charges_non_payees'])} &nbsp; "
            f"<b>Personnes au foyer :</b> {t['nb_personnes']}", styles["Normal"]))
        if budget.dettes:
            elements.append(Paragraph("<b>Dettes du ménage :</b> " + ", ".join(
                f"{d.get('creancier') or '?'} {float(d.get('montant') or 0):.2f} €" for d in budget.dettes), styles["Normal"]))
    elements.append(Paragraph(f"<b>Reste à vivre journalier :</b> {_money(getattr(budget, 'reste_a_vivre', 0))} / jour / personne", styles["Normal"]))

    elements.append(Paragraph("IV. DEMANDE FINANCIÈRE", styles["SectionHeader"]))
    elements.append(Paragraph(f"Montant sollicité : <b>{_money(demande.montant_sollicite)}</b>", styles["Normal"]))
    elements.append(Paragraph(f"Durée demandée : {demande.duree_demande or 0} mois", styles["Normal"]))

    # Saut de page avant la décision
    elements.append(PageBreak())

    if decision:
        elements.append(Paragraph("V. DÉCISION ADMINISTRATIVE", styles["SectionHeader"]))
        
        data_dec = [
            ["Type de décision :", decision.get_type_decision_display()],
            ["Code de décision :", decision.code_decision or "-"],
            ["Libellé :", decision.libelle_decision or "-"],
            ["Montant accordé :", _money(decision.montant_accorde)],
            ["Durée accordée :", f"{decision.duree_accordee or 0} mois"],
            ["Date de commission :", decision.date_decision.strftime("%d/%m/%Y") if decision.date_decision else "-"],
            ["Observations :", Paragraph(decision.motivation or "-", styles["Normal"])],
        ]
        t_dec = Table(data_dec, colWidths=[5 * cm, 13 * cm])
        t_dec.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.2, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))
        elements.append(t_dec)
        elements.append(Spacer(1, 20))

        # Signatures en deux colonnes
        elements.append(Paragraph("VI. SIGNATURES", styles["SectionHeader"]))

        ts = demande.cree_par
        ts_nom = f"{ts.first_name} {ts.last_name}".strip() or ts.username or "Non renseigné"
        date_depot = timezone.localtime(demande.date_creation).strftime("%d/%m/%Y à %H:%M") if demande.date_creation else "Date inconnue"

        decideur = decision.decide_par
        if decideur:
            nom_complet = libelle_signature(decideur)
            date_decision = timezone.localtime(decision.date_decision).strftime("%d/%m/%Y à %H:%M") if decision.date_decision else "Date inconnue"
        else:
            nom_complet = "Non renseigné"
            date_decision = "Date inconnue"

        data_signatures = [
            [Paragraph("<b>Travailleur social</b>", styles["DataLabel"]),
             Paragraph("<b>Pour la Présidence du Département</b>", styles["DataLabel"])],
            [Paragraph(ts_nom, styles["Normal"]),
             Paragraph("<i>Par délégation,</i>", styles["Normal"])],
            [Paragraph(f"<i>Demande déposée le :<br/>{date_depot}</i>", styles["Normal"]),
             Paragraph(nom_complet, styles["Normal"])],
            ["", Paragraph(f"<i>Décision prise le :<br/>{date_decision}</i>", styles["Normal"])],
        ]

        t_signatures = Table(data_signatures, colWidths=[7.5*cm, 7.5*cm])
        t_signatures.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, 0), 'Helvetica-Bold'),
            ('LINEBELOW', (0, 0), (1, 0), 0.5, colors.grey),
        ]))
        elements.append(t_signatures)
        elements.append(Spacer(1, 20))

    elements.extend(generer_section_documents(demande, styles))

    doc.build(elements, onFirstPage=draw_page_template, onLaterPages=draw_page_template)
    buffer.seek(0)
    return buffer
