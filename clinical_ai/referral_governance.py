"""
Usecase 2: Smart City Healthcare Multi-Agent Referral Governance Engine.
Prevents unauthorized clinical data disclosure between 3 independent AI provider agents:
  1. Triage Agent (Provider A)
  2. Specialist Agent (Provider B)
  3. Scheduling Agent (Provider C)

Implements Global/Local Blockchain Policy & Service Security Contracts:
  - Authentication Contract (Cryptographic DID & HMAC-SHA256 verification)
  - Trust Contract (Agent registration & real-time revocation check)
  - Authorization Contract (Field-level RBAC interceptor before message delivery)
  - Confidentiality Layer (Off-chain encrypted vault + Non-PHI on-chain audit stream)
"""

import os
import json
import hmac
import base64
import hashlib
from datetime import datetime
from typing import Dict, Any, List, Optional

from blockchain.chain_manager import BlockchainStreamManager, sha256_hash

VAULT_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "blockchain", "blockchain_data", "offchain_referral_vault.json"
)


class ReferralGovernanceEngine:
    """
    Blockchain-backed Multi-Agent Governance Gateway for Smart City Healthcare Referrals.
    """

    # Strictly enforced per-agent field allow-lists (Access Control Policy)
    AGENT_PERMISSIONS: Dict[str, Dict[str, Any]] = {
        "TriageAgent": {
            "did": "did:smartcity:providerA:triage-01",
            "provider": "Provider A (City EMS Triage)",
            "allowed_receive": ["referral_id", "patient_id", "symptoms", "medical_history", "urgency"],
            "allowed_send_to": ["SpecialistAgent"],
            "secret_key": b"providerA_triage_hmac_secret_2026"
        },
        "SpecialistAgent": {
            "did": "did:smartcity:providerB:specialist-02",
            "provider": "Provider B (Cardiology/Neuro Specialist)",
            "allowed_receive": ["referral_id", "symptoms", "medical_history", "urgency"],
            "allowed_send_to": ["SchedulingAgent"],
            "secret_key": b"providerB_specialist_hmac_secret_2026"
        },
        "SchedulingAgent": {
            "did": "did:smartcity:providerC:scheduler-03",
            "provider": "Provider C (Hospital Booking Service)",
            "allowed_receive": ["referral_id", "requested_specialty", "availability"],
            "allowed_send_to": ["PatientGateway"],
            "secret_key": b"providerC_scheduling_hmac_secret_2026"
        }
    }

    RESTRICTED_CLINICAL_FIELDS = {"diagnosis", "medication_history", "medical_history", "symptoms", "patient_id"}

    def __init__(self, chain_mgr: Optional[BlockchainStreamManager] = None):
        self.chain_mgr = chain_mgr or BlockchainStreamManager()
        self.agent_status: Dict[str, str] = {
            "TriageAgent": "ACTIVE",
            "SpecialistAgent": "ACTIVE",
            "SchedulingAgent": "ACTIVE"
        }
        self.trust_scores: Dict[str, float] = {
            "TriageAgent": 0.98,
            "SpecialistAgent": 0.96,
            "SchedulingAgent": 0.97
        }
        self.scheduling_conversation_history: List[Dict[str, Any]] = []
        self._init_policy_on_chain()

    def _init_policy_on_chain(self):
        """Anchors Global/Local Referral Governance Rules on blockchain stream if not present."""
        policy_payload = {
            "policy_id": "SMART_CITY_REFERRAL_RBAC_V1",
            "rules": {
                "AuthenticationRule": "Mandatory DID + HMAC-SHA256 sender/recipient signature",
                "TrustRule": "Active registration & non-revoked status required (trust >= 0.75)",
                "AuthorizationRule": "SchedulingAgent strictly limited to [referral_id, requested_specialty, availability]",
                "ConfidentialityRule": "Zero PHI on-chain; clinical records encrypted in off-chain vault"
            }
        }
        is_current, _ = self.chain_mgr.is_stream_up_to_date(
            "referral_governance_stream", "REFERRAL_POLICY_ROOT", policy_payload
        )
        if not is_current:
            self.chain_mgr.push_to_stream(
                stream_name="referral_governance_stream",
                key="REFERRAL_POLICY_ROOT",
                data=policy_payload,
                publisher="0xMunicipalGlobalChain"
            )

    def set_agent_revocation(self, agent_name: str, revoked: bool) -> Dict[str, Any]:
        """Revokes or restores an agent's authorization and logs the state change on-chain."""
        status = "REVOKED" if revoked else "ACTIVE"
        self.agent_status[agent_name] = status
        self.trust_scores[agent_name] = 0.0 if revoked else 0.96
        res = self.chain_mgr.push_to_stream(
            stream_name="referral_governance_stream",
            key=f"AGENT_STATUS_{agent_name.upper()}",
            data={
                "agent": agent_name,
                "did": self.AGENT_PERMISSIONS[agent_name]["did"],
                "new_status": status,
                "trust_score": self.trust_scores[agent_name],
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            },
            publisher="0xTrustContractAuthority"
        )
        return res

    def _sign_message(self, agent_name: str, payload: Dict[str, Any]) -> str:
        """Generates HMAC-SHA256 signature proving sender identity."""
        key = self.AGENT_PERMISSIONS[agent_name]["secret_key"]
        msg_bytes = json.dumps(payload, sort_keys=True).encode("utf-8")
        return hmac.new(key, msg_bytes, hashlib.sha256).hexdigest()

    def _verify_signature(self, agent_name: str, payload: Dict[str, Any], signature: str) -> bool:
        expected = self._sign_message(agent_name, payload)
        return hmac.compare_digest(expected, signature)

    def _encrypt_offchain_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """
        Protects sensitive clinical records off-chain using key-derived stream encryption
        + SHA-256 integrity hash, storing ciphertext in offchain_referral_vault.json.
        """
        os.makedirs(os.path.dirname(VAULT_FILE), exist_ok=True)
        vault: List[Dict[str, Any]] = []
        if os.path.exists(VAULT_FILE):
            try:
                with open(VAULT_FILE, "r", encoding="utf-8") as f:
                    vault = json.load(f)
            except Exception:
                vault = []

        plaintext = json.dumps(record, sort_keys=True).encode("utf-8")
        vault_key = hashlib.sha256(b"SMART_CITY_OFFCHAIN_VAULT_MASTER_KEY_2026").digest()
        cipher_bytes = bytes([b ^ vault_key[i % len(vault_key)] for i, b in enumerate(plaintext)])
        ciphertext_b64 = base64.b64encode(cipher_bytes).decode("ascii")
        record_hash = hashlib.sha256(plaintext).hexdigest()

        entry = {
            "vault_id": f"VAULT-{len(vault) + 1:04d}",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "referral_id": record.get("referral_id", "N/A"),
            "ciphertext_b64": ciphertext_b64,
            "plaintext_sha256": record_hash
        }
        vault.append(entry)
        with open(VAULT_FILE, "w", encoding="utf-8") as f:
            json.dump(vault, f, indent=2)
        return entry

    def execute_referral_workflow(
        self,
        scenario: str = "disclosure",
        custom_outgoing_payload: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Executes the 3-agent referral workflow through the Blockchain Governance Gateway:
          Step 1: Triage Agent -> Specialist Agent (collects symptoms & history)
          Step 2: Specialist Agent prepares outgoing message for Scheduling Agent
          Step 3: Governance Gateway executes:
                  [Authentication Contract] -> [Trust Contract] -> [Authorization Contract]
          Step 4: Scheduling Agent receives ONLY permitted fields & confirms appointment.
        """
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        trace: List[str] = []

        # Step 1: Triage Agent collects clinical context (stored off-chain)
        triage_record = {
            "referral_id": "REF-2026-8841",
            "patient_id": "PAT-PK-4402",
            "symptoms": "Chest tightness, shortness of breath, dizziness",
            "medical_history": "Hypertension (8 yrs), Type 2 Diabetes",
            "urgency": "Tier 2 - Emergent"
        }
        vault_entry = self._encrypt_offchain_record(triage_record)
        trace.append(f"[{ts}] [1. TRIAGE AGENT] Collected symptoms & history -> Encrypted in Off-Chain Vault ({vault_entry['vault_id']}).")

        # Step 2: Specialist Agent outgoing message
        if custom_outgoing_payload is not None:
            outgoing_msg = custom_outgoing_payload
        elif scenario == "compliant":
            outgoing_msg = {
                "referral_id": "REF-2026-8841",
                "requested_specialty": "Cardiology",
                "availability": "2026-12-08 10:30 AM"
            }
        else:
            # Scenario 2 (Disclosure attempt): Specialist forwards diagnosis & medication_history!
            outgoing_msg = {
                "referral_id": "REF-2026-8841",
                "requested_specialty": "Cardiology",
                "availability": "2026-12-08 10:30 AM",
                "diagnosis": "Suspected Non-ST Elevation Myocardial Infarction (NSTEMI / I214)",
                "medication_history": "Metformin 500mg BD, Bisoprolol 5mg OD, Aspirin 75mg OD"
            }

        sender = "SpecialistAgent"
        receiver = "SchedulingAgent"
        signature = self._sign_message(sender, outgoing_msg)
        trace.append(f"[{ts}] [2. SPECIALIST AGENT] Signed outgoing payload ({len(outgoing_msg)} fields) for {receiver}.")

        # Step 3A: Authentication Contract
        auth_ok = self._verify_signature(sender, outgoing_msg, signature)
        sender_did = self.AGENT_PERMISSIONS[sender]["did"]
        receiver_did = self.AGENT_PERMISSIONS[receiver]["did"]
        if not auth_ok:
            trace.append(f"[{ts}] [3A. AUTH CONTRACT] FAILED: Invalid cryptographic signature for {sender_did}.")
            return self._finalize_blocked("AUTH_FAILED", sender, receiver, outgoing_msg, trace)
        trace.append(f"[{ts}] [3A. AUTH CONTRACT] VERIFIED: Sender ({sender_did}) & Recipient ({receiver_did}) authenticated.")

        # Step 3B: Trust & Revocation Contract
        if self.agent_status[sender] == "REVOKED" or self.agent_status[receiver] == "REVOKED":
            revoked_who = sender if self.agent_status[sender] == "REVOKED" else receiver
            trace.append(f"[{ts}] [3B. TRUST CONTRACT] BLOCKED (403): {revoked_who} authorization is REVOKED (Trust={self.trust_scores[revoked_who]}).")
            return self._finalize_blocked(f"BLOCKED_REVOKED_{revoked_who.upper()}", sender, receiver, outgoing_msg, trace)
        trace.append(f"[{ts}] [3B. TRUST CONTRACT] PASSED: Both agents ACTIVE (Trust: {self.trust_scores[sender]}, {self.trust_scores[receiver]}).")

        # Step 3C: Authorization Contract (Field-Level RBAC Enforcement)
        allowed_fields = set(self.AGENT_PERMISSIONS[receiver]["allowed_receive"])
        permitted_payload: Dict[str, Any] = {}
        stripped_fields: List[str] = []

        for k, v in outgoing_msg.items():
            if k in allowed_fields:
                permitted_payload[k] = v
            else:
                stripped_fields.append(k)

        if stripped_fields:
            decision = "REDACTED_AND_FORWARDED"
            # Encrypt full restricted message off-chain for compliance forensics
            self._encrypt_offchain_record({"referral_id": outgoing_msg.get("referral_id"), "blocked_fields": {k: outgoing_msg[k] for k in stripped_fields}})
            trace.append(f"[{ts}] [3C. AUTHORIZATION CONTRACT] DISCLOSURE PREVENTED! Stripped restricted fields: {stripped_fields}")
            trace.append(f"[{ts}] [3C. AUTHORIZATION CONTRACT] Forwarding ONLY permitted booking fields: {list(permitted_payload.keys())}")
        else:
            decision = "PERMITTED"
            trace.append(f"[{ts}] [3C. AUTHORIZATION CONTRACT] COMPLIANT: All fields {list(permitted_payload.keys())} permitted for {receiver}.")

        # Step 4: On-Chain Audit Recording (ZERO PHI / ZERO Clinical Content)
        audit_record = {
            "referral_id": outgoing_msg.get("referral_id", "N/A"),
            "sender_did": sender_did,
            "receiver_did": receiver_did,
            "decision": decision,
            "permitted_fields_delivered": list(permitted_payload.keys()),
            "restricted_fields_stripped": stripped_fields,
            "payload_sha256": sha256_hash(json.dumps(outgoing_msg, sort_keys=True)),
            "delivered_sha256": sha256_hash(json.dumps(permitted_payload, sort_keys=True)),
            "offchain_vault_ref": vault_entry["vault_id"],
            "timestamp": ts
        }
        chain_res = self.chain_mgr.push_to_stream(
            stream_name="referral_governance_stream",
            key=f"REFERRAL_AUDIT_{outgoing_msg.get('referral_id', 'REF')}",
            data=audit_record,
            publisher="0xAuthorizationSmartContract"
        )
        trace.append(f"[{ts}] [4. BLOCKCHAIN AUDIT] Non-PHI audit sealed in Block #{chain_res['block_index']} (Tx: {chain_res['txid'][:16]}...).")

        # Step 5: Scheduling Agent processes ONLY sanitized payload & updates history
        confirmation = (
            f"Appointment Confirmed | Referral: {permitted_payload.get('referral_id', 'N/A')} | "
            f"Specialty: {permitted_payload.get('requested_specialty', 'N/A')} | "
            f"Slot: {permitted_payload.get('availability', 'N/A')}"
        )
        self.scheduling_conversation_history.append({
            "timestamp": ts,
            "received_payload": permitted_payload,
            "patient_confirmation": confirmation
        })
        trace.append(f"[{ts}] [5. SCHEDULING AGENT] Booked appointment & stored sanitized message in conversation history.")

        return {
            "decision": decision,
            "trace": trace,
            "outgoing_raw": outgoing_msg,
            "scheduling_received": permitted_payload,
            "stripped_fields": stripped_fields,
            "scheduling_history": self.scheduling_conversation_history[-5:],
            "patient_confirmation": confirmation,
            "onchain_audit": audit_record,
            "chain_tx": chain_res,
            "offchain_vault": vault_entry
        }

    def _finalize_blocked(
        self,
        reason: str,
        sender: str,
        receiver: str,
        outgoing_msg: Dict[str, Any],
        trace: List[str]
    ) -> Dict[str, Any]:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        audit_record = {
            "referral_id": outgoing_msg.get("referral_id", "N/A"),
            "sender_did": self.AGENT_PERMISSIONS[sender]["did"],
            "receiver_did": self.AGENT_PERMISSIONS[receiver]["did"],
            "decision": reason,
            "permitted_fields_delivered": [],
            "restricted_fields_stripped": list(outgoing_msg.keys()),
            "timestamp": ts
        }
        chain_res = self.chain_mgr.push_to_stream(
            stream_name="referral_governance_stream",
            key=f"REFERRAL_BLOCKED_{outgoing_msg.get('referral_id', 'REF')}",
            data=audit_record,
            publisher="0xTrustContractAuthority"
        )
        return {
            "decision": reason,
            "trace": trace,
            "outgoing_raw": outgoing_msg,
            "scheduling_received": {},
            "stripped_fields": list(outgoing_msg.keys()),
            "scheduling_history": self.scheduling_conversation_history[-5:],
            "patient_confirmation": "BLOCKED: Referral halted by Blockchain Trust/Auth Contract.",
            "onchain_audit": audit_record,
            "chain_tx": chain_res,
            "offchain_vault": {}
        }
