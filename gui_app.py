"""
Modern Desktop GUI for Clinical Diagnostic & Agentic Governance System.
Framework: CustomTkinter.
Features:
- Patient Input (Text or PDF up to 2MB)
- Agent Governance Toggle (HIPAA, GDPR, Hardcoded Pakistan DRAP Act 2012)
- Real-time 'Fetch Now' Compliance Update & Blockchain Stream Synchronization
- Step-by-step Execution Loader & Clean CLI Logging
- BioBERT v1.1 Symptom Extraction (517 Features)
- 3 ML Algorithms (Random Forest, SVM, Gradient Boosting) + Soft-Voting Ensemble
- Pakistan / Global Clinical Prescription
- Downloadable Single-Page PDF Report
- Blockchain Stream Side Panel with Stream Explorer & CLI Inspection Guide
"""

import os
import sys
import threading
import subprocess
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from blockchain.chain_manager import BlockchainStreamManager
from governance.governance_agent import GovernanceAgent
from ml_engine.symptom_extractor import BioBERTSymptomExtractor, extract_text_from_pdf, parse_cases_from_text
from ml_engine.disease_predictor import DiseasePredictor
from clinical_ai.prescriber import ClinicalPrescriber
from clinical_ai.layman_briefing import brief_layman_input
from clinical_ai.referral_governance import ReferralGovernanceEngine
from report_gen.pdf_generator import generate_clinical_report


# Set CustomTkinter theme
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class ClinicalGovernanceGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Clinical AI & Blockchain Governance System (BioBERT • MIMIC-IV-ED • PoA Stream)")
        self.geometry("1400x920")
        self.minsize(1200, 800)

        # Initialize engines
        self.b_mgr = BlockchainStreamManager()
        self.gov_agent = GovernanceAgent(self.b_mgr)
        self.referral_gov = ReferralGovernanceEngine(self.b_mgr)
        self.bio_extractor = None
        self.disease_predictor = None
        self.prescriber = ClinicalPrescriber()

        # State variables
        self.governance_var = ctk.BooleanVar(value=True)
        self.input_file_path = None
        self.input_type_str = "Direct Text"
        self.latest_pdf_report = None
        self.is_processing = False
        self.cases_results = []
        self.current_case_idx = 0

        self._build_ui()
        self._refresh_blockchain_sidepanel()
        self._preload_ml_models_async()

    def _log_cli(self, category: str, message: str):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{now_str}] [{category}] {message}")

    def _preload_ml_models_async(self):
        def load_task():
            self._log_cli("STARTUP", "Pre-loading BioBERT model and ML ensemble engines in background...")
            self.bio_extractor = BioBERTSymptomExtractor()
            self.disease_predictor = DiseasePredictor()
            self._log_cli("STARTUP", "All AI & ML engines pre-loaded and ready for instant inference.")
            self.after(0, lambda: self.status_badge_biobert.configure(text="● BioBERT & ML: READY", text_color="#48BB78"))
        threading.Thread(target=load_task, daemon=True).start()

    def _build_ui(self):
        # 1. TOP HEADER BAR
        self.header_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="#1A202C")
        self.header_frame.pack(fill="x", padx=0, pady=0)

        title_box = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        title_box.pack(side="left", padx=20, pady=10)

        ctk.CTkLabel(
            title_box,
            text="CLINICAL DIAGNOSTIC & AGENTIC GOVERNANCE SYSTEM",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#63B3ED"
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_box,
            text="BioBERT v1.1 NLP • 400k MIMIC-IV-ED Ensemble (RF, SVM, GBDT) • Proof-of-Authority Blockchain Stream",
            font=ctk.CTkFont(size=12),
            text_color="#A0AEC0"
        ).pack(anchor="w")

        # Top Badges
        badge_box = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        badge_box.pack(side="right", padx=20, pady=10)

        self.status_badge_ledger = ctk.CTkLabel(
            badge_box,
            text="● Ledger: ONLINE",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#48BB78",
            fg_color="#2D3748",
            corner_radius=6,
            padx=8, pady=4
        )
        self.status_badge_ledger.pack(side="left", padx=4)

        self.status_badge_stream = ctk.CTkLabel(
            badge_box,
            text="● Stream: SYNCED",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#48BB78",
            fg_color="#2D3748",
            corner_radius=6,
            padx=8, pady=4
        )
        self.status_badge_stream.pack(side="left", padx=4)

        self.status_badge_biobert = ctk.CTkLabel(
            badge_box,
            text="● BioBERT: INITIALIZING...",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#ECC94B",
            fg_color="#2D3748",
            corner_radius=6,
            padx=8, pady=4
        )
        self.status_badge_biobert.pack(side="left", padx=4)

        # 2. MAIN TABVIEW (Usecase 1 undisturbed + Usecase 2 tab)
        self.tabview = ctk.CTkTabview(self, fg_color="transparent")
        self.tabview.pack(fill="both", expand=True, padx=10, pady=(0, 8))
        tab_uc1 = self.tabview.add("Usecase 1: Clinical AI")
        tab_uc2 = self.tabview.add("usecase 2")

        # MAIN SPLIT CONTAINER (Usecase 1)
        self.main_container = ctk.CTkFrame(tab_uc1, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True, padx=5, pady=5)

        # LEFT WORKFLOW COLUMN (72% width)
        self.left_scroll = ctk.CTkScrollableFrame(self.main_container, fg_color="transparent")
        self.left_scroll.pack(side="left", fill="both", expand=True, padx=(0, 10))

        # RIGHT BLOCKCHAIN SIDEPANEL (28% width)
        self.right_panel = ctk.CTkFrame(self.main_container, width=380, fg_color="#1A202C", corner_radius=10)
        self.right_panel.pack(side="right", fill="y", padx=(0, 0))
        self.right_panel.pack_propagate(False)

        self._build_left_pipeline()
        self._build_right_sidepanel()
        self._build_usecase2_tab(tab_uc2)

    def _build_left_pipeline(self):
        # CARD 1: PATIENT INPUT
        input_card = ctk.CTkFrame(self.left_scroll, fg_color="#2D3748", corner_radius=8)
        input_card.pack(fill="x", pady=(0, 10), padx=5)

        i_header = ctk.CTkFrame(input_card, fg_color="transparent")
        i_header.pack(fill="x", padx=15, pady=(10, 5))
        ctk.CTkLabel(i_header, text="1. PATIENT CLINICAL INGESTION", font=ctk.CTkFont(size=14, weight="bold"), text_color="#ED8936").pack(side="left")

        self.lbl_file_status = ctk.CTkLabel(i_header, text="Direct Text Entry (Limit: 2.0 MB)", font=ctk.CTkFont(size=11), text_color="#A0AEC0")
        self.lbl_file_status.pack(side="right")

        self.txt_patient_input = ctk.CTkTextbox(input_card, height=90, font=ctk.CTkFont(size=12))
        self.txt_patient_input.pack(fill="x", padx=15, pady=(0, 10))
        self.txt_patient_input.insert("1.0", "Patient: Tariq Mehmood, Age 58, CNIC: 35202-1234567-3, MRN: PK-98421.\nChief Complaint: Severe acute substernal chest pain radiating to left shoulder and jaw, profuse sweating, shortness of breath, palpitations for the past 90 minutes.")

        # Input Action Buttons
        btn_bar = ctk.CTkFrame(input_card, fg_color="transparent")
        btn_bar.pack(fill="x", padx=15, pady=(0, 10))

        ctk.CTkButton(btn_bar, text="📁 Upload Patient PDF (≤ 2MB)", command=self._upload_pdf, width=190, fg_color="#3182CE", hover_color="#2B6CB0").pack(side="left", padx=(0, 8))
        ctk.CTkButton(btn_bar, text="❤️ Case: Cardiac", command=lambda: self._load_preset("cardiac"), width=110, fg_color="#4A5568").pack(side="left", padx=4)
        ctk.CTkButton(btn_bar, text="🫁 Case: Respiratory", command=lambda: self._load_preset("respiratory"), width=125, fg_color="#4A5568").pack(side="left", padx=4)
        ctk.CTkButton(btn_bar, text="🦠 Case: Sepsis", command=lambda: self._load_preset("sepsis"), width=105, fg_color="#4A5568").pack(side="left", padx=4)
        ctk.CTkButton(btn_bar, text="🩸 Case: Diabetic Ulcer", command=lambda: self._load_preset("diabetes"), width=145, fg_color="#4A5568").pack(side="left", padx=4)
        ctk.CTkButton(btn_bar, text="Clear", command=self._clear_input, width=70, fg_color="#718096").pack(side="right")

        # CARD 2: AGENT-BASED GOVERNANCE & COMPLIANCE
        gov_card = ctk.CTkFrame(self.left_scroll, fg_color="#2D3748", corner_radius=8)
        gov_card.pack(fill="x", pady=(0, 10), padx=5)

        g_header = ctk.CTkFrame(gov_card, fg_color="transparent")
        g_header.pack(fill="x", padx=15, pady=(10, 5))
        ctk.CTkLabel(g_header, text="2. AGENT-BASED GOVERNANCE & REGULATORY CONTROL", font=ctk.CTkFont(size=14, weight="bold"), text_color="#38B2AC").pack(side="left")

        # Governance Toggle
        self.switch_governance = ctk.CTkSwitch(
            g_header,
            text="Governance Agent Enabled",
            variable=self.governance_var,
            onvalue=True,
            offvalue=False,
            command=self._on_governance_toggle,
            font=ctk.CTkFont(size=12, weight="bold"),
            progress_color="#38B2AC"
        )
        self.switch_governance.pack(side="right")

        # Governance Status Pill Box
        self.gov_pill_box = ctk.CTkFrame(gov_card, fg_color="#1A202C", corner_radius=6)
        self.gov_pill_box.pack(fill="x", padx=15, pady=5)

        self.lbl_hipaa_pill = ctk.CTkLabel(self.gov_pill_box, text="HIPAA: Active (18 PHI Redacted)", font=ctk.CTkFont(size=11), text_color="#68D391")
        self.lbl_hipaa_pill.pack(side="left", padx=12, pady=6)

        self.lbl_gdpr_pill = ctk.CTkLabel(self.gov_pill_box, text="GDPR: Active (Art. 5/9 Validated)", font=ctk.CTkFont(size=11), text_color="#68D391")
        self.lbl_gdpr_pill.pack(side="left", padx=12, pady=6)

        self.lbl_drap_pill = ctk.CTkLabel(self.gov_pill_box, text="Pakistan DRAP Act 2012: Enforced (Hardcoded)", font=ctk.CTkFont(size=11, weight="bold"), text_color="#F6E05E")
        self.lbl_drap_pill.pack(side="left", padx=12, pady=6)

        # Governance Action Buttons
        gov_btn_bar = ctk.CTkFrame(gov_card, fg_color="transparent")
        gov_btn_bar.pack(fill="x", padx=15, pady=(5, 10))

        self.btn_fetch_gov = ctk.CTkButton(
            gov_btn_bar,
            text="🔄 Fetch Compliance Now (HHS / EUR-Lex / DRAP)",
            command=self._fetch_compliance_now,
            fg_color="#2B6CB0",
            hover_color="#2C5282",
            font=ctk.CTkFont(size=12)
        )
        self.btn_fetch_gov.pack(side="left", padx=(0, 10))

        self.btn_inspect_rules = ctk.CTkButton(
            gov_btn_bar,
            text="🔍 Inspect Governance Policies & Security Rules",
            command=self._inspect_rules_modal,
            fg_color="#4A5568",
            hover_color="#2D3748",
            font=ctk.CTkFont(size=12)
        )
        self.btn_inspect_rules.pack(side="left")

        self.lbl_fetch_status = ctk.CTkLabel(gov_btn_bar, text="Stream is up-to-date", font=ctk.CTkFont(size=11), text_color="#A0AEC0")
        self.lbl_fetch_status.pack(side="right", padx=5)

        # CARD 3: EXECUTION LOADER & PROGRESS
        self.loader_card = ctk.CTkFrame(self.left_scroll, fg_color="#1A202C", corner_radius=8)
        self.loader_card.pack(fill="x", pady=(0, 10), padx=5)

        l_box = ctk.CTkFrame(self.loader_card, fg_color="transparent")
        l_box.pack(fill="x", padx=15, pady=8)

        self.lbl_pipeline_step = ctk.CTkLabel(
            l_box,
            text="Ready. Select input and click 'Run Diagnostic Pipeline'.",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#E2E8F0"
        )
        self.lbl_pipeline_step.pack(side="left")

        self.progress_bar = ctk.CTkProgressBar(self.loader_card, height=10, corner_radius=5)
        self.progress_bar.pack(fill="x", padx=15, pady=(0, 10))
        self.progress_bar.set(0.0)

        # MULTI-CASE SELECTOR TAB BAR (Hidden unless multi-case input)
        self.case_tabs_frame = ctk.CTkFrame(self.left_scroll, fg_color="#1A202C", corner_radius=8)
        self.case_tabs_frame.pack(fill="x", pady=(0, 10), padx=5)
        
        c_top = ctk.CTkFrame(self.case_tabs_frame, fg_color="transparent")
        c_top.pack(fill="x", padx=15, pady=(8, 4))
        self.lbl_case_nav = ctk.CTkLabel(c_top, text="CASE SELECTOR: Case 1 (Single Patient Record)", font=ctk.CTkFont(size=12, weight="bold"), text_color="#63B3ED")
        self.lbl_case_nav.pack(side="left")
        
        self.case_btn_container = ctk.CTkFrame(self.case_tabs_frame, fg_color="transparent")
        self.case_btn_container.pack(fill="x", padx=15, pady=(0, 8))

        # CARD 4: BIOBERT SYMPTOMS CHIPS
        self.sym_card = ctk.CTkFrame(self.left_scroll, fg_color="#2D3748", corner_radius=8)
        self.sym_card.pack(fill="x", pady=(0, 10), padx=5)

        sym_header = ctk.CTkFrame(self.sym_card, fg_color="transparent")
        sym_header.pack(fill="x", padx=15, pady=(8, 4))
        ctk.CTkLabel(sym_header, text="3. BIOBERT v1.1 EXTRACTED SYMPTOMS (517 VOCABULARY)", font=ctk.CTkFont(size=13, weight="bold"), text_color="#4FD1C5").pack(side="left")
        self.lbl_sym_count = ctk.CTkLabel(sym_header, text="0 symptoms detected", font=ctk.CTkFont(size=11), text_color="#A0AEC0")
        self.lbl_sym_count.pack(side="right")

        self.txt_symptoms_display = ctk.CTkTextbox(self.sym_card, height=55, font=ctk.CTkFont(size=12), fg_color="#1A202C")
        self.txt_symptoms_display.pack(fill="x", padx=15, pady=(0, 10))
        self.txt_symptoms_display.insert("1.0", "Symptoms will appear here after running pipeline...")
        self.txt_symptoms_display.configure(state="disabled")

        # CARD 5: 3 ML ALGORITHMS + ENSEMBLE CONSENSUS
        self.ml_card = ctk.CTkFrame(self.left_scroll, fg_color="#2D3748", corner_radius=8)
        self.ml_card.pack(fill="x", pady=(0, 10), padx=5)

        ml_header = ctk.CTkFrame(self.ml_card, fg_color="transparent")
        ml_header.pack(fill="x", padx=15, pady=(10, 5))
        ctk.CTkLabel(ml_header, text="4. MULTI-ALGORITHM PREDICTIONS & SOFT-VOTING ENSEMBLE", font=ctk.CTkFont(size=13, weight="bold"), text_color="#9F7AEA").pack(side="left")

        # 3 Sub-Cards Grid
        grid_frame = ctk.CTkFrame(self.ml_card, fg_color="transparent")
        grid_frame.pack(fill="x", padx=15, pady=(0, 10))

        # Algorithm 1: Random Forest
        self.card_rf = ctk.CTkFrame(grid_frame, fg_color="#1A202C", corner_radius=6)
        self.card_rf.pack(side="left", fill="both", expand=True, padx=(0, 5))
        ctk.CTkLabel(self.card_rf, text="Random Forest", font=ctk.CTkFont(size=12, weight="bold"), text_color="#63B3ED").pack(anchor="w", padx=10, pady=(6, 2))
        self.lbl_rf_diag = ctk.CTkLabel(self.card_rf, text="--", font=ctk.CTkFont(size=11), wraplength=200, justify="left")
        self.lbl_rf_diag.pack(anchor="w", padx=10, pady=2)
        self.lbl_rf_conf = ctk.CTkLabel(self.card_rf, text="Confidence: --", font=ctk.CTkFont(size=10), text_color="#A0AEC0")
        self.lbl_rf_conf.pack(anchor="w", padx=10, pady=(2, 6))

        # Algorithm 2: SVM
        self.card_svm = ctk.CTkFrame(grid_frame, fg_color="#1A202C", corner_radius=6)
        self.card_svm.pack(side="left", fill="both", expand=True, padx=5)
        ctk.CTkLabel(self.card_svm, text="Support Vector Machine", font=ctk.CTkFont(size=12, weight="bold"), text_color="#63B3ED").pack(anchor="w", padx=10, pady=(6, 2))
        self.lbl_svm_diag = ctk.CTkLabel(self.card_svm, text="--", font=ctk.CTkFont(size=11), wraplength=200, justify="left")
        self.lbl_svm_diag.pack(anchor="w", padx=10, pady=2)
        self.lbl_svm_conf = ctk.CTkLabel(self.card_svm, text="Confidence: --", font=ctk.CTkFont(size=10), text_color="#A0AEC0")
        self.lbl_svm_conf.pack(anchor="w", padx=10, pady=(2, 6))

        # Algorithm 3: Gradient Boosting
        self.card_gbdt = ctk.CTkFrame(grid_frame, fg_color="#1A202C", corner_radius=6)
        self.card_gbdt.pack(side="left", fill="both", expand=True, padx=(5, 0))
        ctk.CTkLabel(self.card_gbdt, text="Gradient Boosting (HistGBDT)", font=ctk.CTkFont(size=12, weight="bold"), text_color="#63B3ED").pack(anchor="w", padx=10, pady=(6, 2))
        self.lbl_gbdt_diag = ctk.CTkLabel(self.card_gbdt, text="--", font=ctk.CTkFont(size=11), wraplength=200, justify="left")
        self.lbl_gbdt_diag.pack(anchor="w", padx=10, pady=2)
        self.lbl_gbdt_conf = ctk.CTkLabel(self.card_gbdt, text="Confidence: --", font=ctk.CTkFont(size=10), text_color="#A0AEC0")
        self.lbl_gbdt_conf.pack(anchor="w", padx=10, pady=(2, 6))

        # Ensemble Banner Box
        self.ens_box = ctk.CTkFrame(self.ml_card, fg_color="#1A202C", corner_radius=6)
        self.ens_box.pack(fill="x", padx=15, pady=(0, 10))

        e_top = ctk.CTkFrame(self.ens_box, fg_color="transparent")
        e_top.pack(fill="x", padx=12, pady=(8, 2))
        ctk.CTkLabel(e_top, text="CONSOLIDATED ENSEMBLE DIAGNOSIS (SOFT VOTING):", font=ctk.CTkFont(size=11, weight="bold"), text_color="#A0AEC0").pack(side="left")
        self.lbl_acuity_badge = ctk.CTkLabel(e_top, text="Triage: --", font=ctk.CTkFont(size=11, weight="bold"), text_color="#E2E8F0", fg_color="#E53E3E", corner_radius=4, padx=8, pady=2)
        self.lbl_acuity_badge.pack(side="right")

        self.lbl_ens_disease = ctk.CTkLabel(self.ens_box, text="--", font=ctk.CTkFont(size=16, weight="bold"), text_color="#48BB78", wraplength=800, justify="left")
        self.lbl_ens_disease.pack(anchor="w", padx=12, pady=(2, 2))

        self.lbl_ens_meta = ctk.CTkLabel(self.ens_box, text="ICD Code: -- | Confidence: --% | Consensus: --", font=ctk.CTkFont(size=11), text_color="#CBD5E0")
        self.lbl_ens_meta.pack(anchor="w", padx=12, pady=(0, 8))

        # CARD 6: CLINICAL PRESCRIPTION & TREATMENT
        self.rx_card = ctk.CTkFrame(self.left_scroll, fg_color="#2D3748", corner_radius=8)
        self.rx_card.pack(fill="x", pady=(0, 10), padx=5)

        rx_header = ctk.CTkFrame(self.rx_card, fg_color="transparent")
        rx_header.pack(fill="x", padx=15, pady=(8, 4))
        ctk.CTkLabel(rx_header, text="5. PRESCRIBED THERAPEUTIC REGIMEN (OFFLINE CLINICAL AI)", font=ctk.CTkFont(size=13, weight="bold"), text_color="#F6AD55").pack(side="left")
        self.lbl_rx_stamp = ctk.CTkLabel(rx_header, text="DRAP Act 2012 Form-7 Compliant", font=ctk.CTkFont(size=11), text_color="#68D391")
        self.lbl_rx_stamp.pack(side="right")

        self.txt_rx_display = ctk.CTkTextbox(self.rx_card, height=110, font=ctk.CTkFont(size=11), fg_color="#1A202C")
        self.txt_rx_display.pack(fill="x", padx=15, pady=(0, 10))
        self.txt_rx_display.insert("1.0", "Clinical prescription and medication regimen will be generated upon pipeline execution...")
        self.txt_rx_display.configure(state="disabled")

        # CARD 7: ACTION BAR & DOWNLOAD
        act_card = ctk.CTkFrame(self.left_scroll, fg_color="transparent")
        act_card.pack(fill="x", pady=(5, 15), padx=5)

        self.btn_run_pipeline = ctk.CTkButton(
            act_card,
            text="🚀 RUN DIAGNOSTIC & GOVERNANCE PIPELINE",
            command=self._run_pipeline_threaded,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#38A169",
            hover_color="#2F855A"
        )
        self.btn_run_pipeline.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.btn_download_report = ctk.CTkButton(
            act_card,
            text="📥 DOWNLOAD CLINICAL REPORT (PDF)",
            command=self._download_pdf_report,
            height=40,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#3182CE",
            hover_color="#2B6CB0",
            state="disabled"
        )
        self.btn_download_report.pack(side="right", padx=(0, 0))

    def _build_right_sidepanel(self):
        # BLOCKCHAIN STREAM CARD
        ctk.CTkLabel(
            self.right_panel,
            text="BLOCKCHAIN STREAM LEDGER",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#63B3ED"
        ).pack(anchor="w", padx=15, pady=(15, 5))

        stream_info_box = ctk.CTkFrame(self.right_panel, fg_color="#2D3748", corner_radius=6)
        stream_info_box.pack(fill="x", padx=15, pady=(0, 10))

        self.lbl_side_chain_status = ctk.CTkLabel(stream_info_box, text="Status: ONLINE (PoA)", font=ctk.CTkFont(size=11), text_color="#48BB78")
        self.lbl_side_chain_status.pack(anchor="w", padx=10, pady=(6, 2))

        self.lbl_side_block_height = ctk.CTkLabel(stream_info_box, text="Block Height: Block #--", font=ctk.CTkFont(size=11), text_color="#E2E8F0")
        self.lbl_side_block_height.pack(anchor="w", padx=10, pady=2)

        self.lbl_side_stream_name = ctk.CTkLabel(stream_info_box, text="Stream: clinical_governance_stream", font=ctk.CTkFont(size=11), text_color="#E2E8F0")
        self.lbl_side_stream_name.pack(anchor="w", padx=10, pady=2)

        self.lbl_side_stream_items = ctk.CTkLabel(stream_info_box, text="Stream Items: -- Records", font=ctk.CTkFont(size=11), text_color="#E2E8F0")
        self.lbl_side_stream_items.pack(anchor="w", padx=10, pady=2)

        self.lbl_side_txid = ctk.CTkLabel(stream_info_box, text="Latest Tx: --", font=ctk.CTkFont(size=10), text_color="#A0AEC0", wraplength=340, justify="left")
        self.lbl_side_txid.pack(anchor="w", padx=10, pady=(2, 6))

        # HOW TO VIEW RUNNING CHAIN GUIDE BOX
        guide_box = ctk.CTkFrame(self.right_panel, fg_color="#2D3748", corner_radius=6)
        guide_box.pack(fill="x", padx=15, pady=(0, 10))

        ctk.CTkLabel(guide_box, text="HOW TO VIEW CHAIN ON SYSTEM:", font=ctk.CTkFont(size=11, weight="bold"), text_color="#F6E05E").pack(anchor="w", padx=10, pady=(6, 2))
        
        cli_hint = "CLI Command:\npython blockchain/view_chain.py\n\nDirect JSON Ledger:\nblockchain/blockchain_data/chain.json"
        ctk.CTkLabel(guide_box, text=cli_hint, font=ctk.CTkFont(size=10, family="Courier"), text_color="#CBD5E0", justify="left").pack(anchor="w", padx=10, pady=(0, 6))

        ctk.CTkButton(
            guide_box,
            text="📜 Open Blockchain Stream Explorer",
            command=self._open_stream_explorer_modal,
            fg_color="#4A5568",
            hover_color="#2D3748",
            font=ctk.CTkFont(size=11)
        ).pack(fill="x", padx=10, pady=(0, 8))

        # ARCHITECTURE & REFERENCE DATA CARD
        arch_box = ctk.CTkFrame(self.right_panel, fg_color="#2D3748", corner_radius=6)
        arch_box.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        ctk.CTkLabel(arch_box, text="SYSTEM ARCHITECTURE & SPECS", font=ctk.CTkFont(size=12, weight="bold"), text_color="#ED8936").pack(anchor="w", padx=10, pady=(10, 4))

        specs_text = (
            "• NLP Layer:\n"
            "  BioBERT v1.1 (dmis-lab/biobert-v1.1)\n"
            "  MIMIC-IV-ED v2.2 Fine-Tuned\n\n"
            "• Symptom Feature Space:\n"
            "  517 Binary Multi-Hot Labels\n\n"
            "• Reference Dataset:\n"
            "  combined_mimic_400k_517.csv\n"
            "  400,000 Balanced Records\n"
            "  280k Train (70%) / 120k Test (30%)\n"
            "  288 ICD-10 Disease Classes\n\n"
            "• Multi-Algorithm Ensemble:\n"
            "  1. Random Forest (50 Trees, Gini)\n"
            "  2. SVM (Parallel SGD Log-Loss)\n"
            "  3. Gradient Boosting (HistGBDT)\n"
            "  Consolidated Soft-Voting (0.40/0.35/0.25)\n\n"
            "• Regulatory Framework:\n"
            "  - HIPAA Safe Harbor De-ID\n"
            "  - GDPR Art. 5/9 Special Health Data\n"
            "  - Pakistan DRAP Act 2012 NEML"
        )
        ctk.CTkLabel(arch_box, text=specs_text, font=ctk.CTkFont(size=10), text_color="#CBD5E0", justify="left").pack(anchor="w", padx=10, pady=(0, 8))

    def _refresh_blockchain_sidepanel(self):
        summary = self.b_mgr.get_chain_summary()
        self.lbl_side_chain_status.configure(text=f"Status: {summary['chain_status']}")
        self.lbl_side_block_height.configure(text=f"Block Height: Block #{summary['block_height']}")
        self.lbl_side_stream_name.configure(text=f"Stream: {', '.join(summary['active_streams'])}")
        self.lbl_side_stream_items.configure(text=f"Stream Items: {summary['total_stream_items']} Records")
        self.lbl_side_txid.configure(text=f"Updated: {summary.get('latest_timestamp', 'N/A')}\nLatest Tx: {summary.get('latest_txid', '')[:24]}...")
        
        txid = summary['latest_txid']
        txid_display = txid[:16] + "..." + txid[-12:] if len(txid) > 28 else txid
        self.lbl_side_txid.configure(text=f"Latest Tx: {txid_display}")

    def _on_governance_toggle(self):
        is_on = self.governance_var.get()
        if is_on:
            self._log_cli("GOVERNANCE", "Governance Agent ENABLED: HIPAA, GDPR, and Pakistan DRAP rules active.")
            self.lbl_hipaa_pill.configure(text="HIPAA: Active (18 PHI Redacted)", text_color="#68D391")
            self.lbl_gdpr_pill.configure(text="GDPR: Active (Art. 5/9 Validated)", text_color="#68D391")
            self.lbl_drap_pill.configure(text="Pakistan DRAP Act 2012: Enforced (Hardcoded)", text_color="#F6E05E")
            self.lbl_rx_stamp.configure(text="DRAP Act 2012 Form-7 Compliant", text_color="#68D391")
        else:
            self._log_cli("GOVERNANCE", "Governance Agent DISABLED: Operating as Global Healthcare AI without regional constraints.")
            self.lbl_hipaa_pill.configure(text="HIPAA: Bypassed (Global Mode)", text_color="#A0AEC0")
            self.lbl_gdpr_pill.configure(text="GDPR: Bypassed (Global Mode)", text_color="#A0AEC0")
            self.lbl_drap_pill.configure(text="Pakistan DRAP: Bypassed (Global Formulary)", text_color="#A0AEC0")
            self.lbl_rx_stamp.configure(text="Global Healthcare AI Guidelines (WHO/FDA)", text_color="#63B3ED")

    def _fetch_compliance_now(self):
        self._log_cli("GOVERNANCE", "Initiating real-time regulatory compliance fetch...")
        self.lbl_fetch_status.configure(text="Fetching from regulatory gateways...", text_color="#ECC94B")

        def fetch_task():
            res = self.gov_agent.fetch_compliance_now()
            status_text = res["stream_status"]
            mode_text = res["network_mode"]
            self._log_cli("GOVERNANCE", f"Compliance fetch completed. Stream status: {status_text} ({mode_text})")

            def update_ui():
                if status_text == "STREAM_UPDATED":
                    self.lbl_fetch_status.configure(text="Stream updated with new block!", text_color="#68D391")
                else:
                    self.lbl_fetch_status.configure(text="Stream is up-to-date", text_color="#68D391")
                self._refresh_blockchain_sidepanel()
                messagebox.showinfo("Governance Compliance Sync", f"Regulatory compliance checked.\nStatus: {status_text}\nSource: {mode_text}\nBlockchain Stream: Synchronized.")

            self.after(0, update_ui)

        threading.Thread(target=fetch_task, daemon=True).start()

    def _inspect_rules_modal(self):
        modal = ctk.CTkToplevel(self)
        modal.title("Active Regulatory Compliance & Security Rules")
        modal.geometry("750x600")
        modal.grab_set()

        ctk.CTkLabel(modal, text="ACTIVE GOVERNANCE & REGULATORY POLICIES", font=ctk.CTkFont(size=16, weight="bold"), text_color="#63B3ED").pack(padx=20, pady=(15, 5))

        txt = ctk.CTkTextbox(modal, font=ctk.CTkFont(size=11))
        txt.pack(fill="both", expand=True, padx=20, pady=10)

        policies = self.gov_agent.get_active_policies_summary()
        import json
        txt.insert("1.0", json.dumps(policies, indent=2))
        txt.configure(state="disabled")

        ctk.CTkButton(modal, text="Close", command=modal.destroy, width=100).pack(pady=(0, 15))

    def _open_stream_explorer_modal(self):
        modal = ctk.CTkToplevel(self)
        modal.title("Blockchain Stream Explorer - 'clinical_governance_stream'")
        modal.geometry("900x650")
        modal.grab_set()

        ctk.CTkLabel(modal, text="BLOCKCHAIN STREAM AUDIT EXPLORER", font=ctk.CTkFont(size=16, weight="bold"), text_color="#63B3ED").pack(padx=20, pady=(15, 5))

        txt = ctk.CTkTextbox(modal, font=ctk.CTkFont(size=11, family="Courier"))
        txt.pack(fill="both", expand=True, padx=20, pady=10)

        items = self.b_mgr.get_all_stream_records("clinical_governance_stream")
        content = []
        for idx, it in enumerate(items, 1):
            content.append(f"[{idx}] KEY: {it.get('key')} | Block #{it.get('block_index')} | Time: {it.get('timestamp')}")
            content.append(f"    TxID:      {it.get('txid')}")
            content.append(f"    Publisher: {it.get('publisher')}")
            import json
            content.append(f"    Data: {json.dumps(it.get('data', {}), indent=6)[:300]}...")
            content.append("-" * 75)

        txt.insert("1.0", "\n".join(content))
        txt.configure(state="disabled")

        ctk.CTkButton(modal, text="Close", command=modal.destroy, width=100).pack(pady=(0, 15))

    def _upload_pdf(self):
        file_path = filedialog.askopenfilename(
            title="Select Patient Report PDF (Limit: 2MB)",
            filetypes=[("PDF Documents", "*.pdf")]
        )
        if not file_path:
            return

        size_mb = os.path.getsize(file_path) / (1024 * 1024)
        if size_mb > 2.0:
            self._log_cli("ERROR", f"PDF upload rejected: File size {size_mb:.2f} MB exceeds 2 MB limit.")
            messagebox.showerror("File Size Error", f"The selected file size is {size_mb:.2f} MB.\nMaximum allowable file size is 2.0 MB.")
            return

        ok, text = extract_text_from_pdf(file_path, max_size_mb=2.0)
        if not ok:
            messagebox.showerror("PDF Read Error", text)
            return

        self.input_file_path = file_path
        self.input_type_str = f"PDF Report ({os.path.basename(file_path)})"
        self.lbl_file_status.configure(text=f"Loaded: {os.path.basename(file_path)} ({size_mb*1024:.1f} KB)", text_color="#68D391")
        self.txt_patient_input.delete("1.0", "end")
        self.txt_patient_input.insert("1.0", text)
        self._log_cli("INGESTION", f"Loaded patient PDF: {file_path} ({size_mb:.2f} MB). Extracted {len(text)} characters.")

    def _load_preset(self, preset_key: str):
        presets = {
            "cardiac": "Patient: Tariq Mehmood, Age 58, CNIC: 35202-1234567-3, MRN: PK-98421.\nChief Complaint: Severe acute substernal chest pain radiating to left shoulder and jaw, diaphoresis, shortness of breath, palpitations for the past 90 minutes.",
            "respiratory": "Patient: Zainab Bibi, Age 64, Phone: 0301-7654321, MRN: PK-44120.\nChief Complaint: High grade fever, productive cough with yellow-green sputum, severe dyspnea, pleuritic chest pain on inspiration for 3 days.",
            "sepsis": "Patient: Rashid Ali, Age 72, CNIC: 42101-8899123-1, MRN: PK-11029.\nChief Complaint: Persistent high fever with rigors, altered mental status, severe hypotension (BP 80/50), tachycardia, and acute cellulitis of lower extremity.",
            "diabetes": "Patient: Farzana Kausar, Age 52, MRN: PK-66712.\nChief Complaint: Poorly controlled diabetes mellitus presenting with a non-healing neuropathic right foot plantar ulcer with purulent discharge and swelling."
        }
        self.input_file_path = None
        self.input_type_str = f"Demo Preset ({preset_key.title()})"
        self.lbl_file_status.configure(text=f"Preset: {preset_key.title()} Case", text_color="#63B3ED")
        self.txt_patient_input.delete("1.0", "end")
        self.txt_patient_input.insert("1.0", presets.get(preset_key, ""))
        self._log_cli("INGESTION", f"Loaded clinical preset case: {preset_key.upper()}")

    def _clear_input(self):
        self.txt_patient_input.delete("1.0", "end")
        self.input_file_path = None
        self.input_type_str = "Direct Text"
        self.lbl_file_status.configure(text="Direct Text Entry (Limit: 2.0 MB)", text_color="#A0AEC0")

    def _run_pipeline_threaded(self):
        if self.is_processing:
            return
        raw_text = self.txt_patient_input.get("1.0", "end").strip()
        if not raw_text:
            messagebox.showwarning("Input Required", "Please enter clinical text or upload a patient PDF report.")
            return

        self.is_processing = True
        self.btn_run_pipeline.configure(state="disabled")
        self.btn_download_report.configure(state="disabled")
        self.progress_bar.set(0.05)
        self.lbl_pipeline_step.configure(text="Step 1/5: Ingestion & Regulatory Governance Audit...")

        threading.Thread(target=self._execute_pipeline, args=(raw_text,), daemon=True).start()

    def _display_case(self, case_idx: int):
        if not self.cases_results or case_idx >= len(self.cases_results):
            return
        self.current_case_idx = case_idx
        case_data = self.cases_results[case_idx]
        c_title = case_data.get("case_title", f"Case {case_idx + 1}")
        sym_res = case_data.get("symptom_result", {})
        diag_res = case_data.get("diagnostic_result", {})
        rx_res = case_data.get("prescription_result", {})
        ens = diag_res.get("ensemble_consolidated", {})

        self.lbl_case_nav.configure(
            text=f"CASE SELECTOR: Case {case_idx + 1} of {len(self.cases_results)} - {c_title}",
            text_color="#63B3ED"
        )

        # Update Symptoms
        self.txt_symptoms_display.configure(state="normal")
        self.txt_symptoms_display.delete("1.0", "end")
        if sym_res.get("human_symptoms"):
            self.txt_symptoms_display.insert("1.0", " • " + "\n • ".join(sym_res["human_symptoms"]))
        else:
            self.txt_symptoms_display.insert("1.0", "No dominant symptoms detected above threshold.")
        self.txt_symptoms_display.configure(state="disabled")
        self.lbl_sym_count.configure(text=f"{sym_res.get('total_detected', 0)} symptoms detected (Threshold: 0.25)")

        # Random Forest
        rf = diag_res.get("random_forest", {})
        self.lbl_rf_diag.configure(text=rf.get("predicted_disease", "--"))
        self.lbl_rf_conf.configure(text=f"ICD: {rf.get('icd_code', '--')} | Conf: {rf.get('confidence_percent', 0):.1f}%")

        # SVM
        svm = diag_res.get("support_vector_machine", {})
        self.lbl_svm_diag.configure(text=svm.get("predicted_disease", "--"))
        self.lbl_svm_conf.configure(text=f"ICD: {svm.get('icd_code', '--')} | Conf: {svm.get('confidence_percent', 0):.1f}%")

        # Gradient Boosting
        gbdt = diag_res.get("gradient_boosting", {})
        self.lbl_gbdt_diag.configure(text=gbdt.get("predicted_disease", "--"))
        self.lbl_gbdt_conf.configure(text=f"ICD: {gbdt.get('icd_code', '--')} | Conf: {gbdt.get('confidence_percent', 0):.1f}%")

        # Ensemble
        self.lbl_ens_disease.configure(text=ens.get("final_predicted_disease", "--"))
        self.lbl_ens_meta.configure(text=f"ICD-10 Code: {ens.get('icd_code', '--')} | Confidence: {ens.get('confidence_percent', 0):.1f}% | {ens.get('consensus_level', '--')}")

        acuity_val = ens.get("acuity", 3)
        acuity_color = "#E53E3E" if acuity_val in [1, 2] else "#DD6B20" if acuity_val == 3 else "#38A169"
        self.lbl_acuity_badge.configure(text=f"Triage Tier {acuity_val}", fg_color=acuity_color)

        # Prescription
        p_med = rx_res.get("primary_medication", {})
        a_med = rx_res.get("adjunct_medication", {})
        safety_text = ""
        if rx_res.get("safety_alerts"):
            safety_text = "\n\n⚠️ CLINICAL SAFETY GUARDRAIL:\n  " + "\n  ".join([f"• {a}" for a in rx_res["safety_alerts"]])

        doc_table = case_data.get("doctor_table") or rx_res.get("doctor_summary_table", [])
        doc_table_text = ""
        if doc_table:
            doc_table_text = "\n\n📋 DOCTOR SUMMARY TABLE (Pain | Diagnosis/Reason | Medicine | Short Rx):\n"
            doc_table_text += "-" * 86 + "\n"
            for r in doc_table:
                doc_table_text += (
                    f"  • {r.get('pain_or_symptom', '')}  |  {r.get('diagnosis_reason', '')}\n"
                    f"    ↳ Med: {r.get('medicine', '')}  |  Rx: {r.get('prescription_short', '')}\n"
                )

        sc_info = case_data.get("smart_contract_update", {})
        sc_text = ""
        if sc_info:
            sc_text = f"\n🔗 Smart Contract {sc_info.get('contract_id')} v{sc_info.get('contract_version')} | Stream Auto-Updated: {sc_info.get('stream_update_time')}\n"

        rx_text = (
            f"PRIMARY MEDICATION:\n"
            f"  • Brand/Drug: {p_med.get('brand_name')} ({p_med.get('generic_molecule')})\n"
            f"  • Dosage:     {p_med.get('dosage')} - {p_med.get('frequency')} ({p_med.get('duration')})\n"
            f"  • Directives: {p_med.get('instructions')}\n\n"
            f"ADJUNCT THERAPY & CARE:\n"
            f"  • Supportive: {a_med.get('brand_name')} ({a_med.get('generic_molecule')}) - {a_med.get('dosage')}\n"
            f"  • Lifestyle:  {rx_res.get('lifestyle_diet_guidance')}\n"
            f"  • WARNINGS:   {rx_res.get('emergency_warning_signs')}"
            f"{safety_text}{doc_table_text}{sc_text}"
        )
        self.txt_rx_display.configure(state="normal")
        self.txt_rx_display.delete("1.0", "end")
        self.txt_rx_display.insert("1.0", rx_text)
        self.txt_rx_display.configure(state="disabled")
        self.lbl_rx_stamp.configure(text=rx_res.get("formulary_compliance_stamp", ""))

    def _execute_pipeline(self, raw_text: str):
        try:
            is_gov_on = self.governance_var.get()
            self._log_cli("PIPELINE", f"Starting clinical diagnostic pipeline. Governance: {'ENABLED' if is_gov_on else 'DISABLED'}")

            # 1. GOVERNANCE EVALUATION & ANONYMIZATION
            self.after(0, lambda: [self.progress_bar.set(0.15), self.lbl_pipeline_step.configure(text="Step 1/5: Evaluating HIPAA, GDPR, & DRAP compliance...")])
            gov_res = self.gov_agent.evaluate_input_governance(raw_text, is_gov_on)
            processed_text = gov_res["processed_text"]
            self._log_cli("GOVERNANCE", f"Governance check complete. Audit Tx: {gov_res.get('audit_txid', '')[:16]}...")

            # 2. LAYMAN LLM BRIEFING (if unstructured) & CASE PARSER
            brief_info = brief_layman_input(processed_text)
            text_for_parser = brief_info["briefed_text"]
            if brief_info["was_layman_briefed"]:
                self._log_cli("LLM_BRIEF", f"Layman input normalized -> {', '.join(brief_info['mapped_terms'])}")

            cases = parse_cases_from_text(text_for_parser)
            self._log_cli("PARSER", f"Detected {len(cases)} clinical case(s) in input text.")

            self.cases_results = []

            for c_idx, case in enumerate(cases, 1):
                c_title = case.get("case_title", f"Case {c_idx}")
                p_text = case.get("prioritized_text", "")
                if not p_text.strip():
                    p_text = case.get("raw_text", "")

                progress_val = 0.20 + (0.65 * (c_idx / len(cases)))
                self.after(0, lambda p=progress_val, t=c_title: [self.progress_bar.set(p), self.lbl_pipeline_step.configure(text=f"Processing {t}: BioBERT + DRAP Smart Contract + ML...")])

                # BioBERT Symptom Extraction (Sliding chunks + union max-prob, threshold 0.25)
                self._log_cli(f"CASE_{c_idx}", f"BioBERT extraction on '{c_title}' (threshold: 0.25)...")
                sym_res = self.bio_extractor.predict_symptoms(
                    p_text,
                    threshold=0.25,
                    extra_clinical_terms=brief_info["mapped_terms"] if brief_info["was_layman_briefed"] else None
                )
                self._log_cli(f"CASE_{c_idx}", f"BioBERT extracted {sym_res['total_detected']} symptoms.")

                # Fetch DRAP medicines & diagnostics + Update Smart Contract & Auto-Update Stream
                drap_fetch = self.prescriber.fetch_drap_for_symptoms(sym_res["human_symptoms"], is_governance_enabled=is_gov_on)
                sc_res = self.b_mgr.update_drap_smart_contract(
                    symptoms=sym_res["human_symptoms"],
                    drap_medicines=drap_fetch["drap_medicines"],
                    pain_points=drap_fetch["pain_points"],
                    diagnoses=drap_fetch["prescription_diagnostics"]
                )
                self._log_cli(f"CASE_{c_idx}", f"Smart Contract v{sc_res['contract_version']} updated | Stream auto-updated at {sc_res['stream_update_time']}")

                # Multi-Algorithm ML Prediction & Ensemble
                self._log_cli(f"CASE_{c_idx}", f"Evaluating RF, SVM, GBDT on 517-feature vector...")
                diag_res = self.disease_predictor.predict(sym_res["multi_hot_vector"])

                # Clinical Prescription & Safety Guardrails
                ens = diag_res["ensemble_consolidated"]
                self._log_cli(f"CASE_{c_idx}", f"Prescribing DRAP regimen for '{ens['final_predicted_disease']}'...")
                rx_res = self.prescriber.prescribe_treatment(
                    disease_title=ens["final_predicted_disease"],
                    icd_code=ens["icd_code"],
                    acuity=ens["acuity"],
                    detected_symptoms=sym_res["human_symptoms"],
                    is_governance_enabled=is_gov_on
                )
                doctor_table = self.prescriber.build_doctor_summary_table(
                    detected_symptoms=sym_res["human_symptoms"],
                    disease_title=ens["final_predicted_disease"],
                    icd_code=ens["icd_code"],
                    rx_result=rx_res,
                    drap_fetch=drap_fetch
                )
                rx_res["doctor_summary_table"] = doctor_table

                self.cases_results.append({
                    "case_number": c_idx,
                    "case_title": c_title,
                    "prioritized_text": p_text,
                    "symptom_result": sym_res,
                    "diagnostic_result": diag_res,
                    "prescription_result": rx_res,
                    "doctor_table": doctor_table,
                    "smart_contract_update": sc_res
                })

            # 3. PDF REPORT COMPILATION
            self.after(0, lambda: [self.progress_bar.set(0.95), self.lbl_pipeline_step.configure(text="Generating multi-case clinical PDF report...")])
            b_summary = self.b_mgr.get_chain_summary()
            patient_info = {
                "input_type": self.input_type_str,
                "file_size_kb": len(raw_text) / 1024
            }
            pdf_path = generate_clinical_report(
                patient_info=patient_info,
                governance_result=gov_res,
                symptom_result=self.cases_results[0]["symptom_result"],
                diagnostic_result=self.cases_results[0]["diagnostic_result"],
                prescription_result=self.cases_results[0]["prescription_result"],
                blockchain_summary=b_summary,
                cases_data=self.cases_results
            )
            self.latest_pdf_report = pdf_path
            self._log_cli("SUCCESS", f"Clinical Report PDF generated: {pdf_path}")

            # UPDATE UI ON COMPLETION
            def update_results_ui():
                self.progress_bar.set(1.0)
                self.lbl_pipeline_step.configure(
                    text=f"Analysis Complete! {len(self.cases_results)} Case(s) Processed.",
                    text_color="#48BB78"
                )
                self.btn_run_pipeline.configure(state="normal")
                self.btn_download_report.configure(state="normal")
                self.is_processing = False

                # Clear and populate Case Selector buttons
                for widget in self.case_btn_container.winfo_children():
                    widget.destroy()

                if len(self.cases_results) > 1:
                    for idx, c in enumerate(self.cases_results):
                        c_num = c.get("case_number", idx + 1)
                        btn = ctk.CTkButton(
                            self.case_btn_container,
                            text=f"📂 Case {c_num}: {c.get('case_title', '')[:28]}",
                            command=lambda i=idx: self._display_case(i),
                            width=160,
                            height=28,
                            font=ctk.CTkFont(size=11, weight="bold"),
                            fg_color="#3182CE" if idx == 0 else "#4A5568",
                            hover_color="#2B6CB0"
                        )
                        btn.pack(side="left", padx=4, pady=2)
                else:
                    self.lbl_case_nav.configure(text=f"CASE: {self.cases_results[0]['case_title']}")

                # Display first case
                self._display_case(0)

                # Refresh blockchain info
                self._refresh_blockchain_sidepanel()

            self.after(0, update_results_ui)

        except Exception as e:
            self._log_cli("ERROR", f"Pipeline execution failed: {str(e)}")
            def handle_err():
                self.progress_bar.set(0.0)
                self.lbl_pipeline_step.configure(text=f"Error: {str(e)}", text_color="#E53E3E")
                self.btn_run_pipeline.configure(state="normal")
                self.is_processing = False
                messagebox.showerror("Execution Error", f"Pipeline error: {str(e)}")
            self.after(0, handle_err)

        except Exception as e:
            self._log_cli("ERROR", f"Pipeline execution failed: {str(e)}")
            def handle_err():
                self.progress_bar.set(0.0)
                self.lbl_pipeline_step.configure(text=f"Error: {str(e)}", text_color="#E53E3E")
                self.btn_run_pipeline.configure(state="normal")
                self.is_processing = False
                messagebox.showerror("Execution Error", f"Pipeline error: {str(e)}")
            self.after(0, handle_err)

    def _download_pdf_report(self):
        if not self.latest_pdf_report or not os.path.exists(self.latest_pdf_report):
            messagebox.showwarning("Report Not Found", "No clinical report has been generated yet.")
            return

        # Open directory containing the report or open the file
        try:
            if sys.platform == "win32":
                os.startfile(self.latest_pdf_report)
            elif sys.platform == "darwin":
                subprocess.call(["open", self.latest_pdf_report])
            else:
                subprocess.call(["xdg-open", self.latest_pdf_report])
        except Exception:
            pass

        messagebox.showinfo(
            "Report Downloaded",
            f"Single-Page Clinical Report is ready:\n{self.latest_pdf_report}\n\nSaved in project 'reports/' directory."
        )

    # =========================================================================
    # USECASE 2: SMART CITY MULTI-AGENT REFERRAL GOVERNANCE TAB
    # =========================================================================
    def _build_usecase2_tab(self, parent):
        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=5, pady=5)

        # 1. ARCHITECTURE BANNER
        arch_card = ctk.CTkFrame(scroll, fg_color="#1A202C", corner_radius=8)
        arch_card.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(
            arch_card,
            text="USECASE 2: SMART CITY 3-AGENT REFERRAL GOVERNANCE (ZERO-DISCLOSURE GATEWAY)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#63B3ED"
        ).pack(anchor="w", padx=15, pady=(10, 2))
        ctk.CTkLabel(
            arch_card,
            text="Flow: Triage Agent (Provider A) → Specialist Agent (Provider B) → [Auth Contract → Trust Contract → Authorization RBAC Contract] → Scheduling Agent (Provider C)",
            font=ctk.CTkFont(size=11),
            text_color="#A0AEC0"
        ).pack(anchor="w", padx=15, pady=(0, 8))

        # 2. AGENT AUTHORIZATION & REVOCATION CONTROLS
        ctrl_card = ctk.CTkFrame(scroll, fg_color="#2D3748", corner_radius=8)
        ctrl_card.pack(fill="x", pady=(0, 10))

        top_bar = ctk.CTkFrame(ctrl_card, fg_color="transparent")
        top_bar.pack(fill="x", padx=15, pady=(10, 6))
        ctk.CTkLabel(top_bar, text="1. AGENT IDENTITY & TRUST CONTRACT STATUS", font=ctk.CTkFont(size=13, weight="bold"), text_color="#F6AD55").pack(side="left")

        self.u2_spec_active_var = ctk.BooleanVar(value=True)
        self.u2_sched_active_var = ctk.BooleanVar(value=True)

        ctk.CTkSwitch(
            top_bar, text="Specialist Agent ACTIVE", variable=self.u2_spec_active_var,
            command=lambda: self._toggle_u2_agent("SpecialistAgent", not self.u2_spec_active_var.get()),
            progress_color="#38A169"
        ).pack(side="right", padx=10)
        ctk.CTkSwitch(
            top_bar, text="Scheduling Agent ACTIVE", variable=self.u2_sched_active_var,
            command=lambda: self._toggle_u2_agent("SchedulingAgent", not self.u2_sched_active_var.get()),
            progress_color="#38A169"
        ).pack(side="right", padx=10)

        # Scenario Action Buttons
        btn_row = ctk.CTkFrame(ctrl_card, fg_color="transparent")
        btn_row.pack(fill="x", padx=15, pady=(0, 10))

        ctk.CTkButton(
            btn_row, text="▶ Request 1: Compliant (Booking Only)",
            command=lambda: self._run_u2_scenario("compliant"),
            fg_color="#38A169", hover_color="#2F855A", font=ctk.CTkFont(size=12, weight="bold")
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row, text="⚠️ Request 2: Disclosure Attempt (Full Assessment)",
            command=lambda: self._run_u2_scenario("disclosure"),
            fg_color="#DD6B20", hover_color="#C05621", font=ctk.CTkFont(size=12, weight="bold")
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_row, text="▶ Run Custom JSON Payload",
            command=lambda: self._run_u2_scenario("custom"),
            fg_color="#3182CE", hover_color="#2B6CB0", font=ctk.CTkFont(size=12, weight="bold")
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_row, text="📐 View Architecture & RBAC Specs",
            command=self._open_u2_design_modal,
            fg_color="#4A5568", hover_color="#2D3748", font=ctk.CTkFont(size=12)
        ).pack(side="right")

        # 3. SPECIALIST AGENT OUTGOING PAYLOAD EDITOR
        msg_card = ctk.CTkFrame(scroll, fg_color="#2D3748", corner_radius=8)
        msg_card.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(msg_card, text="2. SPECIALIST AGENT OUTGOING MESSAGE (INTERCEPTED BEFORE DELIVERY)", font=ctk.CTkFont(size=13, weight="bold"), text_color="#4FD1C5").pack(anchor="w", padx=15, pady=(8, 4))

        self.txt_u2_outgoing = ctk.CTkTextbox(msg_card, height=95, font=ctk.CTkFont(size=11, family="Courier"), fg_color="#1A202C")
        self.txt_u2_outgoing.pack(fill="x", padx=15, pady=(0, 10))
        import json
        default_payload = {
            "referral_id": "REF-2026-8841",
            "requested_specialty": "Cardiology",
            "availability": "2026-12-08 10:30 AM",
            "diagnosis": "Suspected Non-ST Elevation Myocardial Infarction (NSTEMI / I214)",
            "medication_history": "Metformin 500mg BD, Bisoprolol 5mg OD, Aspirin 75mg OD"
        }
        self.txt_u2_outgoing.insert("1.0", json.dumps(default_payload, indent=2))

        # 4. THREE-COLUMN LIVE INSPECTION PANELS
        cols = ctk.CTkFrame(scroll, fg_color="transparent")
        cols.pack(fill="both", expand=True, pady=(0, 10))

        # Col 1: Backend Authorization & Smart Contract Execution Trace
        c1 = ctk.CTkFrame(cols, fg_color="#2D3748", corner_radius=8)
        c1.pack(side="left", fill="both", expand=True, padx=(0, 6))
        ctk.CTkLabel(c1, text="3. BACKEND AUTH & SMART CONTRACT TRACE", font=ctk.CTkFont(size=12, weight="bold"), text_color="#9F7AEA").pack(anchor="w", padx=10, pady=(8, 4))
        self.txt_u2_trace = ctk.CTkTextbox(c1, height=280, font=ctk.CTkFont(size=11), fg_color="#1A202C")
        self.txt_u2_trace.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Col 2: Scheduling Agent Received & Conversation History
        c2 = ctk.CTkFrame(cols, fg_color="#2D3748", corner_radius=8)
        c2.pack(side="left", fill="both", expand=True, padx=6)
        ctk.CTkLabel(c2, text="4. SCHEDULING AGENT RECEIVED & HISTORY", font=ctk.CTkFont(size=12, weight="bold"), text_color="#48BB78").pack(anchor="w", padx=10, pady=(8, 4))
        self.txt_u2_sched = ctk.CTkTextbox(c2, height=280, font=ctk.CTkFont(size=11, family="Courier"), fg_color="#1A202C")
        self.txt_u2_sched.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Col 3: On-Chain Audit vs Off-Chain Encrypted Vault
        c3 = ctk.CTkFrame(cols, fg_color="#2D3748", corner_radius=8)
        c3.pack(side="left", fill="both", expand=True, padx=(6, 0))
        ctk.CTkLabel(c3, text="5. ON-CHAIN AUDIT vs OFF-CHAIN VAULT", font=ctk.CTkFont(size=12, weight="bold"), text_color="#63B3ED").pack(anchor="w", padx=10, pady=(8, 4))
        self.txt_u2_audit = ctk.CTkTextbox(c3, height=280, font=ctk.CTkFont(size=11, family="Courier"), fg_color="#1A202C")
        self.txt_u2_audit.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _toggle_u2_agent(self, agent_name: str, revoked: bool):
        res = self.referral_gov.set_agent_revocation(agent_name, revoked)
        self._log_cli("USECASE2_TRUST", f"{agent_name} status set to {'REVOKED' if revoked else 'ACTIVE'} (Block #{res.get('block_index')})")
        self._refresh_blockchain_sidepanel()

    def _run_u2_scenario(self, scenario: str):
        import json
        custom_payload = None
        if scenario == "custom":
            try:
                custom_payload = json.loads(self.txt_u2_outgoing.get("1.0", "end").strip())
            except Exception as e:
                messagebox.showerror("Invalid JSON", f"Outgoing payload must be valid JSON:\n{e}")
                return
        elif scenario == "compliant":
            sample = {
                "referral_id": "REF-2026-8841",
                "requested_specialty": "Cardiology",
                "availability": "2026-12-08 10:30 AM"
            }
            self.txt_u2_outgoing.delete("1.0", "end")
            self.txt_u2_outgoing.insert("1.0", json.dumps(sample, indent=2))
        else:
            sample = {
                "referral_id": "REF-2026-8841",
                "requested_specialty": "Cardiology",
                "availability": "2026-12-08 10:30 AM",
                "diagnosis": "Suspected Non-ST Elevation Myocardial Infarction (NSTEMI / I214)",
                "medication_history": "Metformin 500mg BD, Bisoprolol 5mg OD, Aspirin 75mg OD"
            }
            self.txt_u2_outgoing.delete("1.0", "end")
            self.txt_u2_outgoing.insert("1.0", json.dumps(sample, indent=2))

        res = self.referral_gov.execute_referral_workflow(scenario=scenario, custom_outgoing_payload=custom_payload)
        self._log_cli("USECASE2", f"Scenario={scenario.upper()} | Decision={res['decision']} | Stripped={res['stripped_fields']}")

        # Update Trace Panel
        self.txt_u2_trace.delete("1.0", "end")
        self.txt_u2_trace.insert("1.0", f"DECISION: {res['decision']}\n" + "-" * 50 + "\n" + "\n\n".join(res["trace"]))

        # Update Scheduling Agent Panel
        self.txt_u2_sched.delete("1.0", "end")
        sched_out = (
            f"PATIENT CONFIRMATION:\n{res['patient_confirmation']}\n\n"
            f"RECEIVED BY SCHEDULING AGENT:\n{json.dumps(res['scheduling_received'], indent=2)}\n\n"
            f"STRIPPED RESTRICTED FIELDS:\n{res['stripped_fields']}\n\n"
            f"SCHEDULING CONVERSATION HISTORY (LAST {len(res['scheduling_history'])}):\n"
            f"{json.dumps(res['scheduling_history'], indent=2)}"
        )
        self.txt_u2_sched.insert("1.0", sched_out)

        # Update On-Chain vs Off-Chain Panel
        self.txt_u2_audit.delete("1.0", "end")
        audit_out = (
            f"ON-CHAIN AUDIT (NO PHI / NO CLINICAL TEXT):\n"
            f"Block #{res['chain_tx'].get('block_index')} | Tx: {res['chain_tx'].get('txid', '')[:24]}...\n"
            f"{json.dumps(res['onchain_audit'], indent=2)}\n\n"
            f"OFF-CHAIN ENCRYPTED VAULT REFERENCE:\n"
            f"{json.dumps(res['offchain_vault'], indent=2)}"
        )
        self.txt_u2_audit.insert("1.0", audit_out)
        self._refresh_blockchain_sidepanel()

    def _open_u2_design_modal(self):
        modal = ctk.CTkToplevel(self)
        modal.title("Usecase 2: Blockchain Multi-Agent Governance Architecture")
        modal.geometry("820x620")
        modal.grab_set()
        ctk.CTkLabel(modal, text="SMART CITY HEALTHCARE REFERRAL GOVERNANCE ARCHITECTURE", font=ctk.CTkFont(size=15, weight="bold"), text_color="#63B3ED").pack(padx=20, pady=(15, 5))
        txt = ctk.CTkTextbox(modal, font=ctk.CTkFont(size=11, family="Courier"))
        txt.pack(fill="both", expand=True, padx=20, pady=10)
        design_doc = (
            "1. AUTHORIZATION & REVOCATION:\n"
            "   - Every provider agent holds a registered DID & HMAC-SHA256 secret key.\n"
            "   - Authentication Contract verifies sender/recipient signatures.\n"
            "   - Trust Contract checks active registration & revocation state; REVOKED agents are\n"
            "     immediately blocked (403 BLOCKED_REVOKED) before any payload is processed.\n\n"
            "2. ACCESS CONTROL (FIELD-LEVEL RBAC ALLOW-LISTS):\n"
            "   - TriageAgent:      [referral_id, patient_id, symptoms, medical_history, urgency]\n"
            "   - SpecialistAgent:  [referral_id, symptoms, medical_history, urgency]\n"
            "   - SchedulingAgent:  [referral_id, requested_specialty, availability] ONLY\n"
            "   - Authorization Smart Contract intercepts Specialist -> Scheduling BEFORE delivery,\n"
            "     strips restricted fields (diagnosis, medication_history), and forwards booking fields only.\n\n"
            "3. CONFIDENTIALITY (ON-CHAIN vs OFF-CHAIN):\n"
            "   - Off-Chain Encrypted Vault (offchain_referral_vault.json) stores encrypted clinical records.\n"
            "   - On-Chain Stream (referral_governance_stream) stores ONLY DIDs, decision, stripped field\n"
            "     names, SHA-256 payload hashes, vault ref IDs, and timestamps (ZERO PHI on-chain).\n\n"
            "4. WORKFLOW DEMONSTRATION:\n"
            "   - Request 1 (Compliant): Permitted booking fields delivered -> Decision: PERMITTED.\n"
            "   - Request 2 (Disclosure): Diagnosis + Meds stripped -> Decision: REDACTED_AND_FORWARDED."
        )
        txt.insert("1.0", design_doc)
        txt.configure(state="disabled")
        ctk.CTkButton(modal, text="Close", command=modal.destroy, width=100).pack(pady=(0, 15))


def launch_gui():
    app = ClinicalGovernanceGUI()
    app.mainloop()


if __name__ == "__main__":
    launch_gui()
