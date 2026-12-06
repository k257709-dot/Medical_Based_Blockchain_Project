"""
Clinical Diagnostic & Governance PDF Report Generator.
Formats findings, BioBERT symptoms, ML algorithm comparisons, ensemble consensus,
Pakistan DRAP / Global prescription, and Blockchain Stream audit hashes.
Supports both Single-Case and Multi-Case clinical reports with clean, noise-free formatting.
"""

import os
from datetime import datetime
from typing import Dict, Any, List, Union

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, PageBreak
)

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_DIR = os.path.join(PROJECT_ROOT, "reports")


def generate_clinical_report(
    patient_info: Dict[str, Any],
    governance_result: Dict[str, Any],
    symptom_result: Union[Dict[str, Any], List[Dict[str, Any]]],
    diagnostic_result: Union[Dict[str, Any], List[Dict[str, Any]]],
    prescription_result: Union[Dict[str, Any], List[Dict[str, Any]]],
    blockchain_summary: Dict[str, Any],
    output_filename: str = None,
    cases_data: List[Dict[str, Any]] = None
) -> str:
    """
    Creates a downloadable clinical report in PDF format.
    Supports single-case and multi-case reports with dedicated sections for:
    - BioBERT 517-feature symptom extraction
    - Multi-algorithm ML predictions (RF, SVM, GBDT) & Ensemble Consensus
    - DRAP Act 2012 / Global Prescribed Therapeutic Regimen & Safety Guardrails
    - Blockchain Stream audit ledger verification
    """
    os.makedirs(REPORTS_DIR, exist_ok=True)
    if not output_filename:
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"Clinical_Report_{timestamp_str}.pdf"

    pdf_path = os.path.join(REPORTS_DIR, output_filename)

    # Document setup with compact 24pt margins
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        leftMargin=24,
        rightMargin=24,
        topMargin=20,
        bottomMargin=20
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=14,
        textColor=colors.HexColor("#1A365D")
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        fontName="Helvetica",
        fontSize=7.5,
        leading=9.5,
        textColor=colors.HexColor("#4A5568")
    )
    meta_style = ParagraphStyle(
        "ReportMeta",
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9,
        textColor=colors.HexColor("#2D3748")
    )
    case_heading = ParagraphStyle(
        "CaseHeading",
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=11.5,
        textColor=colors.HexColor("#1A365D"),
        spaceBefore=2,
        spaceAfter=2
    )
    section_heading = ParagraphStyle(
        "SectionHeading",
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=9.5,
        textColor=colors.HexColor("#2B6CB0"),
        spaceBefore=1,
        spaceAfter=1
    )
    body_style = ParagraphStyle(
        "CompactBody",
        fontName="Helvetica",
        fontSize=6.8,
        leading=8.2,
        textColor=colors.HexColor("#1A202C")
    )
    bold_style = ParagraphStyle(
        "CompactBold",
        fontName="Helvetica-Bold",
        fontSize=6.8,
        leading=8.2,
        textColor=colors.HexColor("#1A202C")
    )
    alert_style = ParagraphStyle(
        "AlertStyle",
        fontName="Helvetica-Bold",
        fontSize=6.8,
        leading=8.2,
        textColor=colors.HexColor("#C53030")
    )

    story = []

    # 1. TOP HEADER SECTION
    header_data = [
        [
            Paragraph("CLINICAL DIAGNOSTIC & AGENTIC GOVERNANCE REPORT", title_style),
            Paragraph(f"<b>Report ID:</b> CR-{datetime.now().strftime('%Y%m%d%H%M')}<br/><b>Date/Time:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", meta_style)
        ],
        [
            Paragraph("BioBERT v1.1 NLP Engine • MIMIC-IV-ED Multi-Algorithm Ensemble • PoA Blockchain Stream Ledger", subtitle_style),
            Paragraph(f"<b>Source:</b> {patient_info.get('input_type', 'Clinical Narrative')} ({patient_info.get('file_size_kb', 0):.1f} KB)", meta_style)
        ]
    ]
    t_header = Table(header_data, colWidths=[4.4 * inch, 3.2 * inch])
    t_header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
    ]))
    story.append(t_header)
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#2B6CB0"), spaceAfter=3, spaceBefore=2))

    # 2. GOVERNANCE & BLOCKCHAIN AUDIT BANNER
    is_gov_on = governance_result.get("governance_enabled", True)
    gov_badge_color = "#2E8540" if is_gov_on else "#718096"
    gov_label = "PAKISTAN DRAP FORMULARY ENFORCED" if is_gov_on else "GLOBAL HEALTHCARE (UNCONSTRAINED)"

    tx_hash = governance_result.get("audit_txid", "N/A")
    if len(tx_hash) > 28:
        tx_hash_short = tx_hash[:14] + "..." + tx_hash[-12:]
    else:
        tx_hash_short = tx_hash

    gov_data = [
        [
            Paragraph(f"<b>GOVERNANCE STATUS:</b> <font color='{gov_badge_color}'><b>{gov_label}</b></font>", bold_style),
            Paragraph(f"<b>HIPAA De-identification:</b> {governance_result.get('hipaa_status', 'Safe Harbor Verified')}", body_style),
            Paragraph(f"<b>GDPR Compliance:</b> {governance_result.get('gdpr_status', 'Art. 5/9 Lawful')}", body_style)
        ],
        [
            Paragraph(f"<b>Blockchain Stream:</b> clinical_governance_stream", body_style),
            Paragraph(f"<b>Block Index:</b> Block #{governance_result.get('block_index', blockchain_summary.get('block_height', '0'))}", body_style),
            Paragraph(f"<b>Audit TxID:</b> <font face='Courier' size=6>{tx_hash_short}</font>", body_style)
        ]
    ]
    t_gov = Table(gov_data, colWidths=[2.8 * inch, 2.4 * inch, 2.4 * inch])
    t_gov.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EDF2F7")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(t_gov)
    story.append(Spacer(1, 3))

    # Normalize cases list
    if cases_data and len(cases_data) > 0:
        case_items = cases_data
    else:
        # Single case wrapped
        case_items = [{
            "case_number": 1,
            "case_title": "Case 1: Clinical Narrative",
            "prioritized_text": patient_info.get("prioritized_text", ""),
            "symptom_result": symptom_result if isinstance(symptom_result, dict) else symptom_result[0],
            "diagnostic_result": diagnostic_result if isinstance(diagnostic_result, dict) else diagnostic_result[0],
            "prescription_result": prescription_result if isinstance(prescription_result, dict) else prescription_result[0]
        }]

    # RENDER EACH CASE
    for idx, c_data in enumerate(case_items):
        if idx > 0:
            story.append(PageBreak())

        c_title = c_data.get("case_title", f"Case {idx + 1}")
        s_res = c_data.get("symptom_result", {})
        d_res = c_data.get("diagnostic_result", {})
        p_res = c_data.get("prescription_result", {})

        # Case Header Bar
        story.append(Table(
            [[Paragraph(f"<b>PATIENT CASE EVALUATION #{idx + 1}: {c_title.upper()}</b>", case_heading)]],
            colWidths=[7.6 * inch],
            style=[
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#E2E8F0")),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
            ]
        ))
        story.append(Spacer(1, 2))

        # Prioritized Text Summary
        prioritized = c_data.get("prioritized_text", "")
        if prioritized:
            if len(prioritized) > 280:
                p_snippet = prioritized[:280] + "..."
            else:
                p_snippet = prioritized
            story.append(Paragraph(f"<b>Ingested Clinical Narrative:</b> <font color='#4A5568'>{p_snippet}</font>", body_style))
            story.append(Spacer(1, 2))

        # 3. BIOBERT SYMPTOM EXTRACTION TABLE
        human_syms = s_res.get("human_symptoms", [])
        sym_text = ", ".join(human_syms[:12]) if human_syms else "No dominant clinical symptoms detected"
        if len(human_syms) > 12:
            sym_text += f" (+{len(human_syms) - 12} more)"

        sym_data = [
            [
                Paragraph("<b>BioBERT Clinical Symptom Extraction (517 Features):</b>", section_heading),
                Paragraph(f"<b>Sigmoid Threshold:</b> {s_res.get('threshold_used', 0.25)} | <b>Total Detected:</b> {s_res.get('total_detected', len(human_syms))} features", meta_style)
            ],
            [
                Paragraph(f"<b>Extracted Symptoms:</b> {sym_text}", body_style),
                Paragraph(f"<b>Sliding Chunks:</b> {s_res.get('num_chunks_evaluated', 1)} chunks (64-token / 16 overlap)", subtitle_style)
            ]
        ]
        t_sym = Table(sym_data, colWidths=[5.4 * inch, 2.2 * inch])
        t_sym.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EBF8FF")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#BEE3F8")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        story.append(t_sym)
        story.append(Spacer(1, 2))

        # 4. MULTI-ALGORITHM PREDICTIONS & ENSEMBLE CONSENSUS TABLE
        rf = d_res.get("random_forest", {})
        svm = d_res.get("support_vector_machine", {})
        gbdt = d_res.get("gradient_boosting", {})
        ens = d_res.get("ensemble_consolidated", {})

        ml_rows = [
            [
                Paragraph("<b>Algorithm / Architecture</b>", bold_style),
                Paragraph("<b>Predicted Disease (ICD Title)</b>", bold_style),
                Paragraph("<b>ICD Code</b>", bold_style),
                Paragraph("<b>Confidence</b>", bold_style),
                Paragraph("<b>Acuity Tier</b>", bold_style)
            ],
            [
                Paragraph("Random Forest (80 Trees, Balanced)", body_style),
                Paragraph(rf.get("predicted_disease", "N/A"), body_style),
                Paragraph(rf.get("icd_code", "N/A"), body_style),
                Paragraph(f"{rf.get('confidence_percent', 0):.1f}%", body_style),
                Paragraph(f"Tier {rf.get('acuity', 3)}", body_style)
            ],
            [
                Paragraph("Support Vector Machine (SGD LogLoss)", body_style),
                Paragraph(svm.get("predicted_disease", "N/A"), body_style),
                Paragraph(svm.get("icd_code", "N/A"), body_style),
                Paragraph(f"{svm.get('confidence_percent', 0):.1f}%", body_style),
                Paragraph(f"Tier {svm.get('acuity', 3)}", body_style)
            ],
            [
                Paragraph("Gradient Boosting (HistGBDT Regularized)", body_style),
                Paragraph(gbdt.get("predicted_disease", "N/A"), body_style),
                Paragraph(gbdt.get("icd_code", "N/A"), body_style),
                Paragraph(f"{gbdt.get('confidence_percent', 0):.1f}%", body_style),
                Paragraph(f"Tier {gbdt.get('acuity', 3)}", body_style)
            ],
            [
                Paragraph("<b>ENSEMBLE CONSENSUS (SOFT-VOTED)</b>", bold_style),
                Paragraph(f"<b>{ens.get('final_predicted_disease', 'N/A')}</b>", bold_style),
                Paragraph(f"<b>{ens.get('icd_code', 'N/A')}</b>", bold_style),
                Paragraph(f"<b>{ens.get('confidence_percent', 0):.1f}%</b>", bold_style),
                Paragraph(f"<b>Tier {ens.get('acuity', 3)}</b>", bold_style)
            ]
        ]
        t_ml = Table(ml_rows, colWidths=[2.1 * inch, 2.9 * inch, 0.9 * inch, 0.9 * inch, 0.8 * inch])
        t_ml.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B6CB0")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
            ("BACKGROUND", (0, 4), (-1, 4), colors.HexColor("#E2E8F0")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 1.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
        ]))
        story.append(t_ml)
        story.append(Spacer(1, 2))

        # 5. PRESCRIBED THERAPEUTIC REGIMEN
        story.append(Paragraph(
            f"<b>Prescribed Therapeutic Regimen & Clinical Formulary:</b> <font size=6.5 color='#4A5568'>({p_res.get('formulary_compliance_stamp', '')})</font>",
            section_heading
        ))

        # Safety alerts banner if present
        safety_alerts = p_res.get("safety_alerts", [])
        if safety_alerts:
            alert_text = "<br/>".join([f"• {a}" for a in safety_alerts])
            t_alert = Table([[Paragraph(f"<b>CLINICAL SAFETY GUARDRAIL ENFORCED:</b><br/>{alert_text}", alert_style)]], colWidths=[7.6 * inch])
            t_alert.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF5F5")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#FEB2B2")),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]))
            story.append(t_alert)
            story.append(Spacer(1, 2))

        p_med = p_res.get("primary_medication", {})
        a_med = p_res.get("adjunct_medication", {})

        rx_data = [
            [
                Paragraph(f"<b>Primary Medication:</b> {p_med.get('brand_name', 'N/A')}<br/>"
                          f"<b>Generic Molecule:</b> {p_med.get('generic_molecule', 'N/A')}<br/>"
                          f"<b>Dosing:</b> {p_med.get('dosage', '')} ({p_med.get('frequency', '')}) • {p_med.get('duration', '')}<br/>"
                          f"<b>Instructions:</b> {p_med.get('instructions', '')}", body_style),
                Paragraph(f"<b>Adjunct Therapy:</b> {a_med.get('brand_name', 'N/A')}<br/>"
                          f"<b>Molecule:</b> {a_med.get('generic_molecule', 'N/A')}<br/>"
                          f"<b>Schedule:</b> {a_med.get('dosage', '')} ({a_med.get('frequency', '')})<br/>"
                          f"<b>Supportive Care:</b> {p_res.get('symptomatic_support', 'Hydration and close monitoring')}", body_style)
            ],
            [
                Paragraph(f"<b>Dietary & Lifestyle:</b> {p_res.get('lifestyle_diet_guidance', 'Standard clinical nutrition')}", body_style),
                Paragraph(f"<b>EMERGENCY WARNING SIGNS:</b> <font color='#C53030'><b>{p_res.get('emergency_warning_signs', 'Emergency return if unstable')}</b></font>", body_style)
            ]
        ]
        t_rx = Table(rx_data, colWidths=[3.8 * inch, 3.8 * inch])
        t_rx.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7FAFC")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        story.append(t_rx)
        story.append(Spacer(1, 3))

        # 5b. DOCTOR QUICK-REFERENCE TABLE (Pain -> Reason/Diagnosis -> Medicine -> Short Rx)
        doc_table_rows = c_data.get("doctor_table") or p_res.get("doctor_summary_table", [])
        if doc_table_rows:
            story.append(Paragraph("<b>Doctor Clinical Summary Table (Pain • Etiology/Diagnosis • Medicine • Short Rx):</b>", section_heading))
            dt_data = [[
                Paragraph("<b>Pain / Symptom</b>", bold_style),
                Paragraph("<b>Diagnosis (Reason of Pain)</b>", bold_style),
                Paragraph("<b>Medicine</b>", bold_style),
                Paragraph("<b>Prescription (Short)</b>", bold_style)
            ]]
            for r in doc_table_rows:
                dt_data.append([
                    Paragraph(r.get("pain_or_symptom", ""), body_style),
                    Paragraph(r.get("diagnosis_reason", ""), body_style),
                    Paragraph(r.get("medicine", ""), body_style),
                    Paragraph(r.get("prescription_short", ""), body_style)
                ])
            t_doc = Table(dt_data, colWidths=[1.3 * inch, 2.5 * inch, 1.9 * inch, 1.9 * inch])
            t_doc.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2C5282")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#FFFFFF")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 1.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
            ]))
            story.append(t_doc)
            story.append(Spacer(1, 3))

    # 6. VERIFICATION FOOTER
    footer_text = Paragraph(
        "<b>CLINICAL DISCLAIMER & REGULATORY NOTICE:</b> This diagnostic report was generated by an offline Agentic AI system "
        "(BioBERT v1.1 + MIMIC-IV-ED Ensemble) with PoA Blockchain audit verification. All prescriptions are subject to physical clinical "
        "examination and confirmation by a certified medical practitioner.",
        subtitle_style
    )
    story.append(footer_text)

    # Build PDF
    doc.build(story)
    return pdf_path
