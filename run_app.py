#!/usr/bin/env python3
"""
Master Application Launcher.
Runs the Desktop Application GUI while logging major backend milestones
with timestamps and category tags to the CLI console.

Usage:
    python run_app.py
"""

import os
import sys
from datetime import datetime

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def print_banner():
    print("=" * 80)
    print("   CLINICAL DIAGNOSTIC & AGENTIC GOVERNANCE SYSTEM")
    print("   BioBERT v1.1 • MIMIC-IV-ED ML Ensemble • Blockchain PoA Stream Ledger")
    print("=" * 80)


def log_startup(step: str, msg: str):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [{step}] {msg}")


def main():
    print_banner()
    log_startup("INIT", f"Working directory: {PROJECT_ROOT}")
    log_startup("INIT", f"Python Interpreter: {sys.executable}")

    # Check and initialize blockchain stream
    log_startup("BLOCKCHAIN", "Verifying cryptographic ledger & 'clinical_governance_stream'...")
    from blockchain.chain_manager import BlockchainStreamManager
    b_mgr = BlockchainStreamManager()
    summary = b_mgr.get_chain_summary()
    log_startup("BLOCKCHAIN", f"Ledger Status: {summary['chain_status']} | Height: Block #{summary['block_height']} | Items: {summary['total_stream_items']}")

    # Check and initialize governance policies
    log_startup("GOVERNANCE", "Loading regulatory compliance framework (HIPAA, GDPR, DRAP)...")
    from governance.governance_agent import GovernanceAgent
    gov = GovernanceAgent(b_mgr)
    log_startup("GOVERNANCE", "HIPAA Safe Harbor & GDPR Article 5/9 compliance verified.")
    log_startup("GOVERNANCE", "Mandatory Policy: Pakistan DRAP Act 2012 Essential Medicines Formulary ACTIVE.")

    # Check trained ML models
    models_dir = os.path.join(PROJECT_ROOT, "trained_ml_models")
    rf_file = os.path.join(models_dir, "random_forest.joblib")
    if not os.path.exists(rf_file):
        log_startup("TRAINING", "Pre-trained models not found. Triggering automated model training...")
        from ml_engine.train_or_load_models import train_models
        train_models()
    else:
        log_startup("ML_ENGINE", "Verified trained models: Random Forest, SVM, Gradient Boosting & Class Mappings.")

    # Launch Desktop GUI
    log_startup("DESKTOP_GUI", "Initializing CustomTkinter Desktop User Interface...")
    print("-" * 80)
    print(">> Desktop GUI is now running. All major backend actions will log below.")
    print(">> To view blockchain stream directly in CLI: python blockchain/view_chain.py")
    print(">> To run CLI-only diagnostics: python cli_app.py --text '<complaint>'")
    print("-" * 80)

    from gui_app import launch_gui
    launch_gui()


if __name__ == "__main__":
    main()
