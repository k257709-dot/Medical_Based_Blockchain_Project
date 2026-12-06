"""
BioBERT Clinical Symptom Extraction Engine.
Model: BioBERT v1.1 (dmis-lab/biobert-v1.1) fine-tuned on MIMIC-IV-ED v2.2.
Vocabulary: 517 Multi-label Symptom Features.
Features:
- Multi-case parsing and splitting for clinical PDF reports
- Prioritized extraction of Chief Complaint & Symptoms and Clinical Text lines
- Sliding chunk tokenization (64 tokens, 16 token overlap) with max-probability union
- Configurable threshold (default: 0.25) for high-recall secondary symptom detection
"""

import os
import re
import json
import torch
import numpy as np
from datetime import datetime
from typing import List, Dict, Any, Tuple
from transformers import AutoTokenizer, AutoModelForSequenceClassification

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(PROJECT_ROOT, "Trained_Model")
SYMPTOM_COLS_FILE = os.path.join(MODEL_DIR, "symptom_cols.json")


def parse_cases_from_text(text: str) -> List[Dict[str, Any]]:
    """
    Parses clinical text and splits by case headers (e.g., CASE 1, CASE 2, CASE 3).
    If no multi-case headers exist, returns the entire text as a single case.
    Prioritizes 'Chief Complaint & Symptoms:' and 'Clinical Text:' lines.
    """
    if not text or not text.strip():
        return [{
            "case_number": 1,
            "case_title": "Case 1: Clinical Record",
            "raw_text": "",
            "prioritized_text": ""
        }]

    # Match case header markers like: CASE 1, CASE 2: CARDIOPULMONARY..., etc.
    case_matches = list(re.finditer(
        r'(?:^|\n)[ \t]*(?:[-=]{3,}[ \t]*)?CASE\s+(\d+)[:\s-]*([^\n]*)',
        text,
        re.IGNORECASE
    ))

    if not case_matches or len(case_matches) < 2:
        # Single case: check if there is an isolated CASE header
        title = "Case 1: Clinical Narrative"
        if case_matches:
            c_num = case_matches[0].group(1)
            c_desc = case_matches[0].group(2).strip()
            title = f"Case {c_num}: {c_desc}" if c_desc else f"Case {c_num}"
        prioritized = extract_prioritized_narrative(text)
        return [{
            "case_number": 1,
            "case_title": title,
            "raw_text": text.strip(),
            "prioritized_text": prioritized
        }]

    cases = []
    for i, match in enumerate(case_matches):
        c_num = int(match.group(1))
        c_desc = match.group(2).strip()
        start_idx = match.start()
        end_idx = case_matches[i + 1].start() if i + 1 < len(case_matches) else len(text)
        case_chunk = text[start_idx:end_idx].strip()
        title = f"Case {c_num}: {c_desc}" if c_desc else f"Case {c_num}"
        prioritized = extract_prioritized_narrative(case_chunk)
        cases.append({
            "case_number": c_num,
            "case_title": title,
            "raw_text": case_chunk,
            "prioritized_text": prioritized
        })
    return cases


def extract_prioritized_narrative(case_chunk: str) -> str:
    """
    Extracts Chief Complaint & Symptoms and Clinical Text lines, stripping report
    headers, test scope banners, and noise to optimize BioBERT receptive field.
    """
    extracted_parts = []

    # 1. Chief Complaint & Symptoms
    cc_match = re.search(
        r'(?:Chief Complaint\s*&\s*Symptoms|Chief Complaint|Symptoms)\s*:\s*([^\n]+(?:\n(?![A-Z][a-zA-Z\s/&-]+:|[=-]{3,})[^\n]+)*)',
        case_chunk,
        re.IGNORECASE
    )
    if cc_match:
        extracted_parts.append(cc_match.group(0).strip())

    # 2. Clinical Text Input / Clinical Text
    ct_match = re.search(
        r'(?:Clinical Text Input|Clinical Text)\s*:\s*([^\n]+(?:\n(?![A-Z][a-zA-Z\s/&-]+:|[=-]{3,})[^\n]+)*)',
        case_chunk,
        re.IGNORECASE
    )
    if ct_match:
        extracted_parts.append(ct_match.group(0).strip())

    if extracted_parts:
        prioritized = " ".join(extracted_parts)
    else:
        # Fallback: strip document header banners and dividers
        lines = []
        for line in case_chunk.split("\n"):
            clean = line.strip()
            if not clean:
                continue
            if re.match(r'^[=-]{3,}$|^Page \d+ of \d+|^TEST SCOPE|^CLINICAL SYMPTOMS|^SINGLE-CASE', clean, re.IGNORECASE):
                continue
            lines.append(clean)
        prioritized = " ".join(lines)

    # Normalize whitespace
    return re.sub(r'\s+', ' ', prioritized).strip()


class BioBERTSymptomExtractor:
    """
    BioBERT v1.1 Sequence Classifier for clinical symptom extraction.
    Generates 517-length binary multi-hot feature vectors for downstream ML classifiers.
    Uses sliding-window chunks with union max-pooling to eliminate 64-token truncation.
    """

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(BioBERTSymptomExtractor, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, model_dir: str = MODEL_DIR):
        if self._initialized:
            return
        self.model_dir = model_dir
        self.symptom_cols: List[str] = []
        self.tokenizer = None
        self.model = None
        self._load_model_and_vocab()
        self._initialized = True

    def _load_model_and_vocab(self):
        """Loads BioBERT tokenizer, PyTorch weights, and symptom vocabulary."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [INFO] [BIOBERT] Loading BioBERT v1.1 model from {self.model_dir}...")

        if not os.path.exists(SYMPTOM_COLS_FILE):
            raise FileNotFoundError(f"Symptom vocabulary not found at {SYMPTOM_COLS_FILE}")

        with open(SYMPTOM_COLS_FILE, "r", encoding="utf-8") as f:
            self.symptom_cols = json.load(f)

        self.tokenizer = AutoTokenizer.from_pretrained(self.model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(self.model_dir)
        self.model.eval()

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [INFO] [BIOBERT] Loaded successfully with {len(self.symptom_cols)} symptom categories.")

    def humanize_symptom(self, sym_col: str) -> str:
        """Converts internal feature column (e.g. 'sym_chest pain') to clinical title."""
        raw = sym_col.replace("sym_", "").strip()
        replacements = {
            "abd": "abdominal",
            "abn": "abnormal",
            "abnl": "abnormal",
            "sob": "shortness of breath",
            "dyspnea": "shortness of breath",
            "fx": "fracture",
            "sdh": "subdural hematoma",
            "sah": "subarachnoid hemorrhage",
            "etoh": "alcohol-related",
            "po": "oral intake",
            "nstemi": "non-ST elevation myocardial infarction",
            "iddm": "insulin-dependent diabetes",
            "nos": "(unspecified)",
            "si": "suicidal ideation",
            "mvc": "motor vehicle collision"
        }
        words = raw.split()
        human_words = [replacements.get(w.lower(), w) for w in words]
        return " ".join(human_words).title()

    def predict_symptoms(
        self,
        clinical_text: str,
        threshold: float = 0.25,
        chunk_size: int = 64,
        overlap: int = 16,
        extra_clinical_terms: List[str] = None
    ) -> Dict[str, Any]:
        """
        Runs BioBERT inference on clinical narrative using a sliding window.
        - Splits into 64-token chunks with 16-token overlap (stride 48).
        - Computes union (element-wise max probability) across all chunks.
        - Catches primary and secondary symptoms at threshold (default: 0.25).
        - Returns aligned 517-length binary multi-hot feature vector.
        """
        if not clinical_text or not clinical_text.strip():
            return {
                "detected_symptoms": [],
                "human_symptoms": [],
                "symptom_probs": {},
                "multi_hot_vector": np.zeros(len(self.symptom_cols), dtype=np.float32),
                "threshold_used": threshold,
                "total_detected": 0,
                "num_chunks_evaluated": 0
            }

        # Tokenize without truncation to capture the entire narrative
        encoded = self.tokenizer(
            clinical_text,
            return_tensors="pt",
            truncation=False,
            padding=False
        )
        input_ids_all = encoded["input_ids"][0]
        total_tokens = len(input_ids_all)

        stride = max(1, chunk_size - overlap)
        max_probs = np.zeros(len(self.symptom_cols), dtype=np.float32)
        chunk_count = 0

        # Slide over text in chunks
        for start in range(0, max(1, total_tokens), stride):
            end = min(total_tokens, start + chunk_size)
            chunk_ids = input_ids_all[start:end]

            # Pad chunk to chunk_size if needed
            if len(chunk_ids) < chunk_size:
                pad_len = chunk_size - len(chunk_ids)
                pad_token = self.tokenizer.pad_token_id if self.tokenizer.pad_token_id is not None else 0
                chunk_ids = torch.cat([chunk_ids, torch.tensor([pad_token] * pad_len, dtype=torch.long)])

            chunk_ids = chunk_ids.unsqueeze(0)
            chunk_mask = (chunk_ids != (self.tokenizer.pad_token_id or 0)).long()

            with torch.no_grad():
                logits = self.model(input_ids=chunk_ids, attention_mask=chunk_mask).logits
                probs = torch.sigmoid(logits).squeeze(0).cpu().numpy()
                max_probs = np.maximum(max_probs, probs)

            chunk_count += 1
            if end >= total_tokens:
                break

        # Construct multi-hot vector matching the exact 517 symptom columns
        multi_hot = np.zeros(len(self.symptom_cols), dtype=np.float32)
        detected_syms = []
        human_syms = []
        sym_probs = {}

        # Sort detected symptoms by probability descending
        indexed_probs = [(i, col, float(max_probs[i])) for i, col in enumerate(self.symptom_cols)]
        indexed_probs.sort(key=lambda x: x[2], reverse=True)

        for idx, col, prob in indexed_probs:
            if prob >= threshold:
                multi_hot[idx] = 1.0
                detected_syms.append(col)
                human_syms.append(self.humanize_symptom(col))
                sym_probs[col] = round(prob, 4)

        # Align any LLM-briefed clinical terms directly to matching 517 symptom columns
        if extra_clinical_terms:
            terms_lower = " ".join(extra_clinical_terms).lower()
            for idx, col in enumerate(self.symptom_cols):
                raw_tok = col.replace("sym_", "").strip().lower()
                if raw_tok and len(raw_tok) >= 3 and re.search(rf'\b{re.escape(raw_tok)}\b', terms_lower):
                    if multi_hot[idx] == 0.0:
                        multi_hot[idx] = 1.0
                        detected_syms.append(col)
                        human_syms.append(self.humanize_symptom(col))
                        sym_probs[col] = max(round(float(max_probs[idx]), 4), 0.75)

        # Fallback heuristic: If no symptom met threshold, take top-3 highest confidence symptoms
        if len(detected_syms) == 0:
            for idx, col, prob in indexed_probs[:3]:
                multi_hot[idx] = 1.0
                detected_syms.append(col)
                human_syms.append(self.humanize_symptom(col))
                sym_probs[col] = round(prob, 4)

        return {
            "detected_symptoms": detected_syms,
            "human_symptoms": human_syms,
            "symptom_probs": sym_probs,
            "multi_hot_vector": multi_hot,
            "threshold_used": threshold,
            "total_detected": len(detected_syms),
            "num_chunks_evaluated": chunk_count,
            "total_tokens": total_tokens
        }


def extract_text_from_pdf(pdf_path: str, max_size_mb: float = 2.0) -> Tuple[bool, str]:
    """
    Extracts text from patient PDF report.
    Validates file size (limit: 2 MB) and formatting.
    """
    if not os.path.exists(pdf_path):
        return False, f"File not found: {pdf_path}"

    file_size_mb = os.path.getsize(pdf_path) / (1024 * 1024)
    if file_size_mb > max_size_mb:
        return False, f"File size ({file_size_mb:.2f} MB) exceeds maximum allowed limit of {max_size_mb} MB."

    try:
        from pypdf import PdfReader
        reader = PdfReader(pdf_path)
        extracted_text = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                extracted_text.append(text)
        full_text = "\n".join(extracted_text).strip()
        if not full_text:
            return False, "PDF document contains no readable text (possible scanned image or empty file)."
        return True, full_text
    except Exception as e:
        return False, f"Error extracting text from PDF: {str(e)}"
