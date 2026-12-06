# Clinical AI & Blockchain Governance System
### Multi-Modal Clinical Triage, Multi-Algorithm ML Consensus & Regulatory Stream Ledger

---

## 🌟 Executive Summary

This project implements an end-to-end clinical diagnostic intelligence and agentic governance system. It combines fine-tuned **BioBERT v1.1** for clinical symptom extraction, a **multi-algorithm machine learning ensemble** (Random Forest, SVM, Gradient Boosting) trained on **400,000 MIMIC-IV-ED records** across **517 symptoms**, a **Proof-of-Authority (PoA) Cryptographic Blockchain Stream** for immutable policy and audit trail enforcement, and an offline **DRAP (Pakistan) / Global clinical prescription engine**.

---

## 📁 Repository Structure

```
Final_Practicle_BioBERT_And_MIMIC/
├── .venv/                         # Isolated Python Virtual Environment (removable at once)
├── run.bat                        # One-click Windows Master Launcher
├── clean_environment.bat          # Deletes .venv and all dependencies at once
├── run_app.py                     # Master Application Launcher (GUI + CLI backend logging)
├── gui_app.py                     # Modern CustomTkinter Desktop GUI Interface
├── cli_app.py                     # Full-featured CLI Pipeline & Commands
├── combined_mimic_400k_517.csv    # 400,000 Balanced MIMIC-IV-ED Emergency Records
├── Trained_Model/                 # Pretrained BioBERT v1.1 Model & 517 Vocab
│   ├── config.json
│   ├── model.safetensors          # 434 MB PyTorch weights
│   ├── symptom_cols.json          # 517 Symptom Labels
│   ├── tokenizer.json
│   └── tokenizer_config.json
├── trained_ml_models/             # Persisted Machine Learning Models & Metadata
│   ├── random_forest.joblib       # Random Forest Classifier (78.5% Acc)
│   ├── svm_model.joblib           # Parallel Linear SVM (98.8% Acc)
│   ├── gradient_boosting.joblib   # Histogram Gradient Boosted Trees
│   ├── class_mappings.json        # 288 Disease Classes, ICD Codes & Acuity Tiers
│   └── model_metrics.json         # 70/30 Split Statistics (280k Train / 120k Test)
├── blockchain/                    # Blockchain Engine & Stream Viewer
│   ├── chain_manager.py           # PoA Blockchain Ledger & Stream Engine
│   ├── view_chain.py              # CLI Blockchain Stream Explorer
│   └── blockchain_data/           # Persistent Ledger (chain.json, stream_index.json)
├── governance/                    # Agentic Governance & Policy Vault
│   ├── governance_agent.py        # HIPAA, GDPR & Hardcoded Pakistan DRAP Engine
│   └── policies.json              # Local persistent regulatory database
├── ml_engine/                     # BioBERT & Machine Learning Inference
│   ├── symptom_extractor.py       # BioBERT v1.1 Symptom Extractor & PDF Ingestion
│   ├── disease_predictor.py       # 3 ML Models & Weighted Soft-Voting Consensus
│   └── train_or_load_models.py    # Stratified 70/30 Training Script
├── clinical_ai/                   # Treatment & Formulary Recommendation (Offline / No API)
│   └── prescriber.py              # Pakistan DRAP Act 2012 vs Global Formulary
├── report_gen/                    # Single-Page PDF Clinical Report Generator
│   └── pdf_generator.py           # ReportLab Single-Page Layout Compiler
├── sample_data/                   # Sample Patient Test Files
│   └── sample_cardiac_patient_report.pdf
└── reports/                       # Generated Downloadable Clinical PDF Reports
```

---

## 🚀 Quick Start Guide

### 1. Launch the Desktop Application (GUI + CLI Backend)
Double-click `run.bat` or run:
```powershell
.\.venv\Scripts\python.exe run_app.py
```
* **Desktop GUI**: Renders an interactive interface with real-time loaders, governance toggles, model chips, and audit sidepanel.
* **CLI Backend**: Automatically prints timestamped operational milestones (`[YYYY-MM-DD HH:MM:SS] [STEP]`) without overwhelming log noise.

### 2. Run CLI Pipeline Directly
```powershell
# Analyze clinical text with Governance ENABLED (Pakistan DRAP Mode)
.\.venv\Scripts\python.exe cli_app.py --text "Patient has severe acute substernal chest pain radiating to left jaw, diaphoresis, and shortness of breath."

# Analyze patient PDF report (≤ 2MB)
.\.venv\Scripts\python.exe cli_app.py --pdf sample_data/sample_cardiac_patient_report.pdf

# Analyze with Governance DISABLED (Global Mode)
.\.venv\Scripts\python.exe cli_app.py --text "Patient has severe fever and cough" --governance off

# Fetch and update real-time compliance policies onto blockchain stream
.\.venv\Scripts\python.exe cli_app.py --fetch-policies

# View running blockchain stream summary
.\.venv\Scripts\python.exe cli_app.py --view-chain
```

### 3. Inspect Running Blockchain Ledger & Stream
To view every block, transaction, and compliance payload on your system:
```powershell
.\.venv\Scripts\python.exe blockchain/view_chain.py
```
*(Or click **"Open Blockchain Stream Explorer"** directly in the Desktop GUI right-hand panel).*

### 4. Delete Environment & Dependencies At Once
As requested, everything is completely contained in the `.venv` directory. To delete all dependencies in one click:
Double-click `clean_environment.bat` or run:
```powershell
Remove-Item -Recurse -Force .venv
```

---

## ⚙️ Detailed Methodology & Pipeline Steps

### Step 1: Patient Ingestion (Text or PDF ≤ 2MB)
* Supports clinical complaint text input or patient PDF report upload.
* Enforces a strict **2.0 MB maximum file size limit** to prevent memory overload.

### Steps 2 & 3: Agentic Governance & Blockchain Stream Ledger
* **Regulatory Compliance**:
  * **HIPAA Safe Harbor**: Redacts 18 Protected Health Information (PHI) identifiers (Legal names, CNIC/SSN, phone numbers, MRN, email) before sending to NLP.
  * **GDPR Articles 5 & 9**: Validates lawful basis for special category health data and generates an immutable audit record.
  * **Hardcoded Pakistan Policy**: Mandates that all treatment and medicine prescriptions strictly follow the **Drug Regulatory Authority of Pakistan (DRAP) Act 2012** and the National Essential Medicines List (NEML).
* **Enable / Disable Governance Switch**:
  * **Enabled**: De-identifies text, logs cryptographic audit to blockchain stream, and restricts prescriptions to DRAP Pakistan approved medicines.
  * **Disabled**: Treats system as a **Global Healthcare AI** without regional restrictions or PII sanitization.
* **Blockchain Stream (`clinical_governance_stream`)**:
  * Initialized with Genesis Block on first run and automatically loaded on subsequent launches.
  * Cryptographic PoA ledger storing block hashes, previous hash pointers, Merkle roots, and stream items.
  * Clicking **"Fetch Now"** queries authorized regulatory sources. If policies have changed, it mines a new block on the stream; otherwise it displays **"Stream is up to date"**.

### Step 4: BioBERT Symptom Extraction (517 Features)
* Loads pretrained **BioBERT v1.1** (`dmis-lab/biobert-v1.1`) from `./Trained_Model`.
* Maps clinical narrative into 517 multi-label binary features (`sym_...`) matching `symptom_cols.json`.

### Step 5: Multi-Algorithm Machine Learning & Soft-Voting Ensemble
* Trained on **400,000 balanced MIMIC-IV-ED records** across **288 disease classes**:
  * **70% Training Partition (280,000 records)**
  * **30% Testing Partition (120,000 records)**
* Evaluates 3 distinct algorithms individually:
  1. **Random Forest Classifier**: Multi-tree decision forest (78.5% Test Acc).
  2. **Support Vector Machine (SVM)**: Multi-class SGD-LogLoss with calibrated probability mapping (98.8% Test Acc).
  3. **Gradient Boosting**: Histogram Gradient Boosted Decision Trees (HistGBDT).
* **Consolidated Soft-Voting Ensemble**:
  $$\text{Score}(c) = 0.40 \cdot P_{\text{RF}}(c) + 0.35 \cdot P_{\text{SVM}}(c) + 0.25 \cdot P_{\text{GBDT}}(c)$$
  Consolidates top predicted disease title, ICD-10 code, and emergency triage acuity level (Tiers 1 to 5).

### Step 6: Treatment & Prescription Engine (Offline / No API)
* Completely deterministic, offline expert clinical engine operating without external API keys.
* If Governance is **Enabled**: Prescribes DRAP-approved Pakistani brand names (e.g. Concor, Panadol, Risek, Augmentin, Cefspan) with exact strengths, dosing, emergency triage directives, and warning signs.
* If Governance is **Disabled**: Recommends international reference guidelines (WHO/FDA).

### Step 7: Single-Page Downloadable Report (PDF)
* Compiles clinical findings, BioBERT symptoms, 3-algorithm comparisons, ensemble consensus, prescription regimen, and blockchain verification hash onto a **guaranteed single-page PDF document** located in `reports/`.
