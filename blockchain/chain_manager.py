"""
Cryptographic Permissioned Blockchain Engine with Native Stream Support.
Implements append-only cryptographic ledger, Merkle roots, stream pub/sub,
and regulatory policy immutability.
"""

import os
import json
import time
import hashlib
from datetime import datetime
from typing import List, Dict, Any, Optional

CHAIN_DATA_DIR = os.path.join(os.path.dirname(__file__), "blockchain_data")
CHAIN_FILE = os.path.join(CHAIN_DATA_DIR, "chain.json")
STREAM_INDEX_FILE = os.path.join(CHAIN_DATA_DIR, "stream_index.json")


def sha256_hash(data: str) -> str:
    """Computes SHA-256 hex digest for given string."""
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def compute_merkle_root(tx_hashes: List[str]) -> str:
    """Computes Merkle tree root hash for a list of transaction IDs."""
    if not tx_hashes:
        return sha256_hash("EMPTY_TX_LIST")
    current_level = tx_hashes[:]
    while len(current_level) > 1:
        if len(current_level) % 2 != 0:
            current_level.append(current_level[-1])
        next_level = []
        for i in range(0, len(current_level), 2):
            combined = current_level[i] + current_level[i + 1]
            next_level.append(sha256_hash(combined))
        current_level = next_level
    return current_level[0]


class BlockchainStreamManager:
    """
    Manages cryptographic blockchain ledger and append-only data streams.
    Ensures HIPAA, GDPR, and Pakistan DRAP governance policies are cryptographically anchored.
    """

    def __init__(self, data_dir: str = CHAIN_DATA_DIR):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        self.chain_file = os.path.join(self.data_dir, "chain.json")
        self.stream_file = os.path.join(self.data_dir, "stream_index.json")
        self.contract_file = os.path.join(self.data_dir, "smart_contracts.json")
        self.chain: List[Dict[str, Any]] = []
        self.streams: Dict[str, List[Dict[str, Any]]] = {}
        self.load_or_initialize_chain()

    def load_or_initialize_chain(self):
        """Loads existing chain from disk or initializes Genesis Block and default stream."""
        if os.path.exists(self.chain_file) and os.path.exists(self.stream_file):
            try:
                with open(self.chain_file, "r", encoding="utf-8") as f:
                    self.chain = json.load(f)
                with open(self.stream_file, "r", encoding="utf-8") as f:
                    self.streams = json.load(f)
                valid, msg = self.verify_chain_integrity()
                if not valid:
                    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [WARN] Blockchain verification warning: {msg}")
                return
            except Exception as e:
                print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [ERROR] Failed to load chain: {e}. Reinitializing.")

        self._initialize_new_chain()

    def _initialize_new_chain(self):
        """Initializes a new blockchain with Genesis Block and 'clinical_governance_stream'."""
        self.chain = []
        self.streams = {"clinical_governance_stream": []}

        # Genesis Block (Block #0)
        genesis_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        genesis_tx = [{
            "txid": sha256_hash("GENESIS_TRANSACTION_" + genesis_timestamp),
            "stream": "clinical_governance_stream",
            "key": "GENESIS_ROOT",
            "data": {
                "message": "Clinical AI Governance Ledger Initialized",
                "network": "Healthcare-PoA-PrivateNet",
                "consensus": "Cryptographic Proof-of-Authority",
                "standard": "BioBERT + MIMIC-IV-ED + Regulatory Streams"
            },
            "publisher": "0x0000000000000000000000000000000000000000",
            "timestamp": genesis_timestamp,
            "block_index": 0
        }]
        merkle_root = compute_merkle_root([tx["txid"] for tx in genesis_tx])
        genesis_block = {
            "index": 0,
            "timestamp": genesis_timestamp,
            "previous_hash": "0" * 64,
            "merkle_root": merkle_root,
            "transactions": genesis_tx,
            "nonce": 100,
            "hash": sha256_hash(f"0_{'0'*64}_{merkle_root}_{genesis_timestamp}_100")
        }
        self.chain.append(genesis_block)
        self.streams["clinical_governance_stream"].append(genesis_tx[0])
        self._save_chain()
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [INFO] [BLOCKCHAIN] Genesis Block #0 created. Stream 'clinical_governance_stream' active.")

    def _save_chain(self):
        """Persists the blockchain and stream index to JSON files."""
        with open(self.chain_file, "w", encoding="utf-8") as f:
            json.dump(self.chain, f, indent=2)
        with open(self.stream_file, "w", encoding="utf-8") as f:
            json.dump(self.streams, f, indent=2)

    def verify_chain_integrity(self) -> (bool, str):
        """Validates all block hashes, previous hash pointers, and Merkle roots."""
        for i in range(len(self.chain)):
            block = self.chain[i]
            # Check previous hash pointer
            if i > 0:
                prev_block = self.chain[i - 1]
                if block["previous_hash"] != prev_block["hash"]:
                    return False, f"Broken chain pointer at Block #{i}"
            # Check merkle root
            tx_hashes = [tx["txid"] for tx in block["transactions"]]
            expected_merkle = compute_merkle_root(tx_hashes)
            if block["merkle_root"] != expected_merkle:
                return False, f"Merkle root mismatch at Block #{i}"
            # Check block hash
            expected_hash = sha256_hash(f"{block['index']}_{block['previous_hash']}_{block['merkle_root']}_{block['timestamp']}_{block['nonce']}")
            if block["hash"] != expected_hash:
                return False, f"Invalid block hash at Block #{i}"
        return True, "Chain intact and mathematically verified"

    def push_to_stream(self, stream_name: str, key: str, data: Dict[str, Any], publisher: str = "0xAgenticGovernanceNode") -> Dict[str, Any]:
        """
        Pushes a new key-value item into the specified blockchain stream.
        Mines a new cryptographically sealed block for the item.
        """
        if stream_name not in self.streams:
            self.streams[stream_name] = []

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        data_serialized = json.dumps(data, sort_keys=True)
        txid = sha256_hash(f"{stream_name}_{key}_{data_serialized}_{timestamp}_{publisher}")

        new_block_index = len(self.chain)
        tx = {
            "txid": txid,
            "stream": stream_name,
            "key": key,
            "data": data,
            "data_hash": sha256_hash(data_serialized),
            "publisher": publisher,
            "timestamp": timestamp,
            "block_index": new_block_index
        }

        prev_block = self.chain[-1]
        merkle_root = compute_merkle_root([txid])

        # Proof-of-Authority Block Sealing
        nonce = 1000 + new_block_index
        block_hash = sha256_hash(f"{new_block_index}_{prev_block['hash']}_{merkle_root}_{timestamp}_{nonce}")

        block = {
            "index": new_block_index,
            "timestamp": timestamp,
            "previous_hash": prev_block["hash"],
            "merkle_root": merkle_root,
            "transactions": [tx],
            "nonce": nonce,
            "hash": block_hash
        }

        self.chain.append(block)
        self.streams[stream_name].append(tx)
        self._save_chain()

        return {
            "status": "PUSHED",
            "block_index": new_block_index,
            "txid": txid,
            "block_hash": block_hash,
            "timestamp": timestamp,
            "stream": stream_name,
            "key": key
        }

    def get_latest_item_for_key(self, stream_name: str, key: str) -> Optional[Dict[str, Any]]:
        """Retrieves the latest version of a key in the given stream."""
        if stream_name not in self.streams:
            return None
        items = [item for item in self.streams[stream_name] if item["key"] == key]
        return items[-1] if items else None

    def is_stream_up_to_date(self, stream_name: str, key: str, new_data: Dict[str, Any]) -> (bool, Optional[str]):
        """
        Compares incoming data hash with the latest stream record.
        Returns (True, latest_txid) if identical, (False, None) if updated.
        """
        latest = self.get_latest_item_for_key(stream_name, key)
        if not latest:
            return False, None
        new_data_serialized = json.dumps(new_data, sort_keys=True)
        new_hash = sha256_hash(new_data_serialized)
        existing_hash = latest.get("data_hash") or sha256_hash(json.dumps(latest.get("data", {}), sort_keys=True))
        if new_hash == existing_hash:
            return True, latest["txid"]
        return False, None

    def get_chain_summary(self) -> Dict[str, Any]:
        """Provides a complete summary of the running blockchain and its streams."""
        valid, msg = self.verify_chain_integrity()
        latest_block = self.chain[-1] if self.chain else {}
        latest_tx = latest_block.get("transactions", [{}])[-1] if latest_block else {}
        total_items = sum(len(items) for items in self.streams.values())

        return {
            "chain_status": "ONLINE (PoA Consensus)" if valid else f"ALERT: {msg}",
            "is_valid": valid,
            "block_height": len(self.chain) - 1,
            "total_blocks": len(self.chain),
            "active_streams": list(self.streams.keys()),
            "total_stream_items": total_items,
            "latest_block_hash": latest_block.get("hash", "N/A"),
            "latest_txid": latest_tx.get("txid", "N/A"),
            "latest_timestamp": latest_block.get("timestamp", "N/A"),
            "data_path": os.path.abspath(self.chain_file)
        }

    def get_all_stream_records(self, stream_name: str = "clinical_governance_stream") -> List[Dict[str, Any]]:
        """Returns all transaction records from the specified stream."""
        return self.streams.get(stream_name, [])

    def update_drap_smart_contract(
        self,
        symptoms: List[str],
        drap_medicines: List[Dict[str, Any]],
        pain_points: List[str],
        diagnoses: List[str],
        publisher: str = "0xDRAPSmartContractNode"
    ) -> Dict[str, Any]:
        """
        Updates the DRAP Smart Contract state with fetched DRAP medicines, pain points,
        and diagnoses, then auto-pushes the updated state to 'clinical_governance_stream'
        with an explicit stream update timestamp.
        """
        update_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        prev_version = 0
        if os.path.exists(self.contract_file):
            try:
                with open(self.contract_file, "r", encoding="utf-8") as f:
                    prev_state = json.load(f)
                    prev_version = int(prev_state.get("contract_version", 0))
            except Exception:
                prev_version = 0

        contract_state = {
            "contract_id": "0xDRAP_CLINICAL_FORMULARY_SC_V1",
            "contract_version": prev_version + 1,
            "stream_updated_at": update_time,
            "extracted_symptoms": symptoms[:12],
            "pain_points": pain_points,
            "drap_medicines": drap_medicines,
            "diagnoses": diagnoses
        }

        with open(self.contract_file, "w", encoding="utf-8") as f:
            json.dump(contract_state, f, indent=2)

        stream_res = self.push_to_stream(
            stream_name="clinical_governance_stream",
            key="SMART_CONTRACT_DRAP_UPDATE",
            data=contract_state,
            publisher=publisher
        )

        return {
            "contract_id": contract_state["contract_id"],
            "contract_version": contract_state["contract_version"],
            "stream_update_time": stream_res.get("timestamp", update_time),
            "block_index": stream_res.get("block_index"),
            "txid": stream_res.get("txid"),
            "stream": stream_res.get("stream")
        }
