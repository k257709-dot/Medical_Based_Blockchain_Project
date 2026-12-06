#!/usr/bin/env python3
"""
CLI Blockchain & Stream Explorer.
Allows viewing blocks, transactions, streams, and policy audit trails.
Run command: python blockchain/view_chain.py
"""

import os
import sys
import json
from datetime import datetime

# Add project root to sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from blockchain.chain_manager import BlockchainStreamManager


def print_banner():
    print("=" * 80)
    print("   HEALTHCARE BLOCKCHAIN & GOVERNANCE STREAM EXPLORER (PoA PRIVATE LEDGER)")
    print("   Standards: HIPAA Safe Harbor | GDPR Art. 5/9 | Pakistan DRAP Formulary")
    print("=" * 80)


def display_chain_summary(mgr: BlockchainStreamManager):
    summary = mgr.get_chain_summary()
    print(f"\n[CHAIN OVERVIEW] - Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  * Status:              {summary['chain_status']}")
    print(f"  * Current Block Height: Block #{summary['block_height']}")
    print(f"  * Total Blocks Sealed:  {summary['total_blocks']}")
    print(f"  * Active Streams:      {', '.join(summary['active_streams'])}")
    print(f"  * Total Stream Items:  {summary['total_stream_items']}")
    print(f"  * Latest Block Hash:   {summary['latest_block_hash']}")
    print(f"  * Latest TxID:         {summary['latest_txid']}")
    print(f"  * Ledger Storage File: {summary['data_path']}")
    print("-" * 80)


def display_stream_items(mgr: BlockchainStreamManager, stream_name: str = "clinical_governance_stream"):
    items = mgr.get_all_stream_records(stream_name)
    print(f"\n[STREAM ITEMS: '{stream_name}'] (Total: {len(items)})")
    print("-" * 80)
    for idx, item in enumerate(items, 1):
        print(f"[{idx}] KEY: {item.get('key')} | Block #{item.get('block_index')} | Time: {item.get('timestamp')}")
        print(f"    TxID:      {item.get('txid')}")
        print(f"    Publisher: {item.get('publisher')}")
        data = item.get("data", {})
        if isinstance(data, dict):
            preview = json.dumps(data, indent=6)[:300]
            if len(json.dumps(data)) > 300:
                preview += " ... [truncated]"
            print(f"    Payload Preview:\n{preview}")
        else:
            print(f"    Payload: {data}")
        print("-" * 80)


def main():
    print_banner()
    mgr = BlockchainStreamManager()
    display_chain_summary(mgr)
    display_stream_items(mgr)
    print("\n[INFO] How to inspect live ledger continuously:")
    print("  1. Run this tool anytime: python blockchain/view_chain.py")
    print("  2. In the Desktop GUI: Check the 'Blockchain Stream' right-hand side panel.")
    print("  3. Direct JSON ledger file: blockchain/blockchain_data/chain.json\n")


if __name__ == "__main__":
    main()
