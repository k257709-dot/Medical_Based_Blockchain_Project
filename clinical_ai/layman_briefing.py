"""
Offline Layman-to-Clinical Briefing Engine (Local LLM-Style Normalizer).
Converts informal patient/layman descriptions (including typos and duration phrases)
into structured MIMIC-IV-ED clinical narratives so BioBERT v1.1 can accurately extract
all 517 symptom features without disturbing already-structured medical reports.
"""

import re
from typing import Dict, Any, List


# Common layman typo corrections
TYPO_MAP = {
    "haev": "have",
    "hve": "have",
    "hedache": "headache",
    "headche": "headache",
    "headach": "headache",
    "fvr": "fever",
    "fevr": "fever",
    "vomitting": "vomiting",
    "vomting": "vomiting",
    "vomitng": "vomiting",
    "diarhea": "diarrhea",
    "diarrhoea": "diarrhea",
    "brething": "breathing",
    "breathng": "breathing",
    "stomachache": "stomach ache",
    "stomch": "stomach",
    "dizzines": "dizziness",
    "couhg": "cough",
    "cogh": "cough",
    "painn": "pain",
    "chestpain": "chest pain",
    "abdpain": "abdominal pain",
}

# Layman phrase -> normalized MIMIC-IV-ED clinical symptom terminology
LAYMAN_TO_CLINICAL = [
    (r"\b(headache|head\s*ache|head\s*pain|migraine)\b", "Headache"),
    (r"\b(fever|high\s*temp(?:erature)?|pyrexia|febrile|chills|rigors)\b", "Fever"),
    (r"\b(vomit(?:ing)?|throwing\s*up|threw\s*up|emesis)\b", "Vomiting, N/V"),
    (r"\b(nausea|nauseous|feel\s*sick)\b", "Nausea, N/V"),
    (r"\b(vomiting\s*blood|blood\s*in\s*vomit|hematemesis|coffee[\s-]*ground)\b", "Hematemesis, Gastrointestinal hemorrhage"),
    (r"\b(chest\s*pain|chest\s*tightness|chest\s*pressure|heart\s*pain)\b", "Chest pain"),
    (r"\b(shortness\s*of\s*breath|short\s*of\s*breath|trouble\s*breathing|difficulty\s*breathing|breathless|dyspnea|sob)\b", "Dyspnea"),
    (r"\b(stomach\s*pain|stomach\s*ache|belly\s*pain|tummy\s*ache|abdominal\s*pain|epigastric\s*pain)\b", "Abd pain"),
    (r"\b(cough(?:ing)?|productive\s*cough|dry\s*cough)\b", "Cough"),
    (r"\b(dizz(?:y|iness)|lightheaded|vertigo)\b", "Dizziness"),
    (r"\b(weak(?:ness)?|fatigue|tired(?:ness)?|lethargy)\b", "Weakness, Lethargy"),
    (r"\b(diarrhea|loose\s*motion|loose\s*stools|watery\s*stool)\b", "Diarrhea"),
    (r"\b(sweating|diaphoresis|cold\s*sweat)\b", "Diaphoresis"),
    (r"\b(palpitations|racing\s*heart|heart\s*pounding)\b", "Palpitations"),
    (r"\b(back\s*pain|lower\s*back\s*pain)\b", "Back pain"),
    (r"\b(sore\s*throat|throat\s*pain)\b", "Sore throat"),
    (r"\b(jaw\s*pain)\b", "Jaw pain"),
    (r"\b(arm\s*pain|left\s*arm\s*pain)\b", "L Arm pain"),
    (r"\b(confused|confusion|altered\s*mental)\b", "Altered mental status"),
    (r"\b(kidney|renal\s*pain|flank\s*pain)\b", "Flank pain, Acute kidney"),
]


def brief_layman_input(raw_text: str) -> Dict[str, Any]:
    """
    If input is already structured (contains 'Chief Complaint' / 'Clinical Text' / 'CASE 1'),
    returns it unchanged. Otherwise, normalizes layman text into a clinical brief
    optimized for BioBERT symptom extraction.
    """
    if not raw_text or not raw_text.strip():
        return {
            "was_layman_briefed": False,
            "briefed_text": raw_text,
            "mapped_terms": [],
            "duration_note": ""
        }

    # Preserve already-structured reports / multi-case PDFs untouched
    is_structured = bool(re.search(
        r'(Chief Complaint\s*&\s*Symptoms|Clinical Text(?:\s*Input)?\s*:|CASE\s+\d+)',
        raw_text,
        re.IGNORECASE
    ))
    if is_structured:
        return {
            "was_layman_briefed": False,
            "briefed_text": raw_text,
            "mapped_terms": [],
            "duration_note": ""
        }

    # Fix typos word-by-word
    words = raw_text.split()
    corrected_words = []
    for w in words:
        stripped = re.sub(r'^[^a-zA-Z0-9]+|[^a-zA-Z0-9]+$', '', w).lower()
        if stripped in TYPO_MAP:
            corrected_words.append(w.lower().replace(stripped, TYPO_MAP[stripped]))
        else:
            corrected_words.append(w)
    cleaned_text = " ".join(corrected_words)

    # Extract duration phrase (e.g., "from 3 days", "for 2 weeks", "since yesterday")
    dur_match = re.search(r'\b(?:from|for|since)\s+(\d+\s+(?:day|days|hour|hours|week|weeks|month|months)|yesterday|today)\b', cleaned_text, re.IGNORECASE)
    duration_note = dur_match.group(0).strip() if dur_match else ""

    # Map layman descriptions to clinical symptoms
    mapped_terms: List[str] = []
    for pattern, clinical_term in LAYMAN_TO_CLINICAL:
        if re.search(pattern, cleaned_text, re.IGNORECASE):
            if clinical_term not in mapped_terms:
                mapped_terms.append(clinical_term)

    if not mapped_terms:
        # Fallback: wrap cleaned text cleanly
        briefed = f"Chief Complaint & Symptoms: {cleaned_text}\nClinical Text: {cleaned_text}"
    else:
        sym_str = ", ".join(mapped_terms)
        dur_suffix = f" ({duration_note})" if duration_note else ""
        briefed = (
            f"Chief Complaint & Symptoms: {sym_str}{dur_suffix}\n"
            f"Clinical Text: {sym_str} | {sym_str}"
        )

    return {
        "was_layman_briefed": True,
        "briefed_text": briefed,
        "mapped_terms": mapped_terms,
        "duration_note": duration_note
    }
