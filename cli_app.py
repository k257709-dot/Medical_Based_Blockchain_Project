#!/usr/bin/env python3
"""
CLI-based Interface for Clinical Diagnostic & Governance System.
Prints major backend milestones with clean timestamps and status tags.
Supports both Single-Case and Multi-Case clinical narratives and PDF reports.
Usage:
    python cli_app.py --text "Patient has severe chest pain, shortness of breath"
    python cli_app.py --pdf sample_data/single_case_test_report_text.pdf
    python cli_app.py --pdf sample_data/test_clinical_lab_report_text.pdf
    python cli_app.py --governance off
    python cli_app.py --fetch-policies
    python cli_app.py --view-chain
"""

import os
import sys
import argparse
from datetime import datetime

# Add project root to sys.path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from blockchain.chain_manager import BlockchainStreamManager
from governance.governance_agent import GovernanceAgent
from ml_engine.symptom_extractor import BioBERTSymptomExtractor, extract_text_from_pdf, parse_cases_from_text
from ml_engine.disease_predictor import DiseasePredictor
from clinical_ai.prescriber import ClinicalPrescriber
from clinical_ai.layman_briefing import brief_layman_input
from report_gen.pdf_generator import generate_clinical_report


def log_step(category: str, message: str):
    """Outputs standardized timestamped logs: [YYYY-MM-DD HH:MM:SS] [CATEGORY] Message."""
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{now_str}] [{category}] {message}")


def run_pipeline(
    input_text: str,
    is_governance_enabled: bool = True,
    source_name: str = "Clinical Text",
    threshold: float = 0.25
):
    print("=" * 80)
    print("   CLINICAL DIAGNOSTIC & AGENTIC GOVERNANCE PIPELINE (CLI)")
    print("   BioBERT v1.1 • MIMIC-IV-ED ML Ensemble • Blockchain PoA Stream")
    print("=" * 80)

    log_step("INGESTION", f"Received input from: {source_name} ({len(input_text)} characters)")

    # Step 1: Agent-based Governance Check
    log_step("GOVERNANCE", f"Evaluating regulatory compliance (Governance: {'ENABLED' if is_governance_enabled else 'DISABLED'})...")
    gov_agent = GovernanceAgent()
    gov_result = gov_agent.evaluate_input_governance(input_text, is_governance_enabled)

    if is_governance_enabled:
        log_step("GOVERNANCE", f"HIPAA Safe Harbor applied ({len(gov_result['redactions'])} PII types redacted).")
        log_step("GOVERNANCE", "GDPR Art. 5/9 lawful processing audit verified.")
        log_step("GOVERNANCE", "Hardcoded Policy: Pakistan DRAP Act 2012 Essential Medicines Formulary ENFORCED.")
        log_step("BLOCKCHAIN", f"Audit transaction pushed to 'clinical_governance_stream' (Block #{gov_result.get('block_index', 'N/A')}, Tx: {gov_result.get('audit_txid', '')[:16]}...)")
    else:
        log_step("GOVERNANCE", "Governance agent DISABLED: Acting as Global Healthcare AI without regional constraints.")

    # Step 2: Layman LLM Briefing (only if unstructured) & Multi-Case Parser
    brief_info = brief_layman_input(gov_result["processed_text"])
    text_for_parser = brief_info["briefed_text"]
    if brief_info["was_layman_briefed"]:
        log_step("LLM_BRIEF", f"Layman input normalized -> Clinical terms: {', '.join(brief_info['mapped_terms'])}")

    cases = parse_cases_from_text(text_for_parser)
    log_step("PARSER", f"Detected {len(cases)} clinical case(s) in input narrative.")

    # Initialize engines
    b_mgr = BlockchainStreamManager()
    extractor = BioBERTSymptomExtractor()
    predictor = DiseasePredictor()
    prescriber = ClinicalPrescriber()

    cases_results = []

    # Process each case individually
    for c_idx, case in enumerate(cases, 1):
        c_title = case.get("case_title", f"Case {c_idx}")
        p_text = case.get("prioritized_text", "")
        if not p_text.strip():
            p_text = case.get("raw_text", "")

        log_step(f"CASE_{c_idx}", f"--- Processing {c_title} ---")
        log_step(f"CASE_{c_idx}_INPUT", f"Prioritized Narrative: {p_text[:140]}...")

        # BioBERT Symptom Extraction (Sliding chunks + union max-prob)
        log_step(f"CASE_{c_idx}_BIOBERT", f"Running BioBERT (64-token chunks, 16 overlap, threshold={threshold})...")
        sym_res = extractor.predict_symptoms(
            p_text,
            threshold=threshold,
            extra_clinical_terms=brief_info["mapped_terms"] if brief_info["was_layman_briefed"] else None
        )
        log_step(f"CASE_{c_idx}_BIOBERT", f"Extracted {sym_res['total_detected']} symptoms across {sym_res['num_chunks_evaluated']} chunks.")
        log_step(f"CASE_{c_idx}_BIOBERT", f"Symptoms: {', '.join(sym_res['human_symptoms'][:8])}")

        # Fetch relative DRAP medicines & diagnostics + Update Smart Contract & Auto-Update Stream
        drap_fetch = prescriber.fetch_drap_for_symptoms(sym_res["human_symptoms"], is_governance_enabled=is_governance_enabled)
        sc_res = b_mgr.update_drap_smart_contract(
            symptoms=sym_res["human_symptoms"],
            drap_medicines=drap_fetch["drap_medicines"],
            pain_points=drap_fetch["pain_points"],
            diagnoses=drap_fetch["prescription_diagnostics"]
        )
        log_step(f"CASE_{c_idx}_DRAP_SC", f"Smart Contract {sc_res['contract_id']} v{sc_res['contract_version']} updated | Fetched {len(drap_fetch['drap_medicines'])} DRAP meds.")
        log_step(f"CASE_{c_idx}_STREAM", f"Stream '{sc_res['stream']}' AUTO-UPDATED at {sc_res['stream_update_time']} (Block #{sc_res['block_index']})")

        # Multi-Algorithm ML Prediction & Ensemble
        log_step(f"CASE_{c_idx}_ML", "Evaluating RF (80 trees), SVM (SGD), and HistGBDT on 517-symptom vector...")
        diag_res = predictor.predict(sym_res["multi_hot_vector"])

        rf = diag_res["random_forest"]
        svm = diag_res["support_vector_machine"]
        gbdt = diag_res["gradient_boosting"]
        ens = diag_res["ensemble_consolidated"]

        log_step(f"CASE_{c_idx}_RF",    f"{rf['predicted_disease']} ({rf['confidence_percent']:.1f}%) [ICD: {rf['icd_code']}]")
        log_step(f"CASE_{c_idx}_SVM",   f"{svm['predicted_disease']} ({svm['confidence_percent']:.1f}%) [ICD: {svm['icd_code']}]")
        log_step(f"CASE_{c_idx}_GBDT",  f"{gbdt['predicted_disease']} ({gbdt['confidence_percent']:.1f}%) [ICD: {gbdt['icd_code']}]")
        log_step(f"CASE_{c_idx}_ENS",   f"Consolidated Consensus: {ens['final_predicted_disease']} ({ens['confidence_percent']:.1f}%) [ICD: {ens['icd_code']}]")
        log_step(f"CASE_{c_idx}_TRIAGE",f"Acuity: Tier {ens['acuity']} ({ens['acuity_description']})")

        # Clinical Prescription & Safety Guardrails
        log_step(f"CASE_{c_idx}_DRAP", "Synthesizing DRAP formulary regimen & clinical safety guardrails...")
        rx_res = prescriber.prescribe_treatment(
            disease_title=ens["final_predicted_disease"],
            icd_code=ens["icd_code"],
            acuity=ens["acuity"],
            detected_symptoms=sym_res["human_symptoms"],
            is_governance_enabled=is_governance_enabled
        )

        p_med = rx_res["primary_medication"]
        log_step(f"CASE_{c_idx}_RX", f"Primary: {p_med.get('brand_name')} ({p_med.get('generic_molecule')}) - {p_med.get('dosage')} {p_med.get('frequency')}")
        if rx_res.get("safety_alerts"):
            for alert in rx_res["safety_alerts"]:
                log_step(f"CASE_{c_idx}_GUARDRAIL", f"ALERT: {alert}")

        # Add-on Doctor Summary Table
        doctor_table = prescriber.build_doctor_summary_table(
            detected_symptoms=sym_res["human_symptoms"],
            disease_title=ens["final_predicted_disease"],
            icd_code=ens["icd_code"],
            rx_result=rx_res,
            drap_fetch=drap_fetch
        )
        rx_res["doctor_summary_table"] = doctor_table
        print(f"\n--- CASE {c_idx} DOCTOR CLINICAL SUMMARY TABLE ---")
        print(f"{'Pain / Symptom':<24} | {'Diagnosis (Reason of Pain)':<42} | {'Medicine':<30} | {'Prescription (Short)'}")
        print("-" * 125)
        for row in doctor_table:
            print(f"{row['pain_or_symptom'][:23]:<24} | {row['diagnosis_reason'][:41]:<42} | {row['medicine'][:29]:<30} | {row['prescription_short']}")
        print("-" * 125 + "\n")

        cases_results.append({
            "case_number": c_idx,
            "case_title": c_title,
            "prioritized_text": p_text,
            "symptom_result": sym_res,
            "diagnostic_result": diag_res,
            "prescription_result": rx_res,
            "doctor_table": doctor_table,
            "smart_contract_update": sc_res
        })

    # Step 3: Unified Clinical Report Generation
    log_step("REPORT_GEN", f"Compiling clinical report (PDF) for {len(cases_results)} case(s)...")
    b_summary = b_mgr.get_chain_summary()
    patient_info = {
        "input_type": source_name,
        "file_size_kb": len(input_text) / 1024
    }

    pdf_path = generate_clinical_report(
        patient_info=patient_info,
        governance_result=gov_result,
        symptom_result=cases_results[0]["symptom_result"],
        diagnostic_result=cases_results[0]["diagnostic_result"],
        prescription_result=cases_results[0]["prescription_result"],
        blockchain_summary=b_summary,
        cases_data=cases_results
    )
    log_step("SUCCESS", f"Downloadable clinical report generated: {pdf_path}")
    print("=" * 80 + "\n")
    return pdf_path, cases_results


def main():
    parser = argparse.ArgumentParser(description="Clinical AI & Blockchain Governance CLI")
    parser.add_argument("--text", type=str, help="Clinical complaint or patient narrative text")
    parser.add_argument("--pdf", type=str, help="Path to patient PDF report (max 2 MB)")
    parser.add_argument("--governance", choices=["on", "off"], default="on", help="Enable or disable governance agent (default: on)")
    parser.add_argument("--threshold", type=float, default=0.25, help="BioBERT sigmoid threshold (default: 0.25)")
    parser.add_argument("--fetch-policies", action="store_true", help="Fetch latest HIPAA/GDPR/DRAP compliance and update stream")
    parser.add_argument("--view-chain", action="store_true", help="Display blockchain ledger and stream summary")

    args = parser.parse_args()

    if args.view_chain:
        b_mgr = BlockchainStreamManager()
        summary = b_mgr.get_chain_summary()
        print("\n" + "=" * 60)
        print("   BLOCKCHAIN STREAM LEDGER SUMMARY")
        print("=" * 60)
        print(f"Status:       {summary['chain_status']}")
        print(f"Block Height: Block #{summary['block_height']}")
        print(f"Total Blocks: {summary['total_blocks']}")
        print(f"Stream:       {', '.join(summary['active_streams'])}")
        print(f"Total Items:  {summary['total_stream_items']}")
        print(f"Latest Hash:  {summary['latest_block_hash']}")
        print(f"Latest TxID:  {summary['latest_txid']}")
        print("=" * 60 + "\n")
        return

    if args.fetch_policies:
        gov = GovernanceAgent()
        res = gov.fetch_compliance_now()
        log_step("GOVERNANCE", f"Compliance fetch complete. Status: {res['stream_status']} ({res['network_mode']})")
        return

    # Check input
    is_gov = (args.governance.lower() == "on")
    if args.pdf:
        ok, text_or_err = extract_text_from_pdf(args.pdf)
        if not ok:
            log_step("ERROR", f"PDF Extraction Failed: {text_or_err}")
            sys.exit(1)
        run_pipeline(
            text_or_err,
            is_governance_enabled=is_gov,
            source_name=f"PDF ({os.path.basename(args.pdf)})",
            threshold=args.threshold
        )
    elif args.text:
        run_pipeline(
            args.text,
            is_governance_enabled=is_gov,
            source_name="CLI Text Input",
            threshold=args.threshold
        )
    else:
        # Default sample run
        sample_text = (
            "Patient Name: Tariq Mehmood, Age 58, MRN: PK-98421. "
            "Chief Complaint & Symptoms: Severe acute substernal chest pain, diaphoresis, shortness of breath, palpitations. "
            "Clinical Text: Chest pain, Dyspnea, Diaphoresis | Non-ST elevation (NSTEMI) myocardial infarction"
        )
        log_step("INFO", "No input specified. Executing with representative clinical sample...")
        run_pipeline(
            sample_text,
            is_governance_enabled=is_gov,
            source_name="Clinical Demo Case",
            threshold=args.threshold
        )


if __name__ == "__main__":
    main()
