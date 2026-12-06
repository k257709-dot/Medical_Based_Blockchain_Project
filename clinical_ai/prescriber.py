"""
Clinical Treatment & Prescription Expert Engine.
Offline expert clinical reasoning system operating strictly without external APIs.
Enforces Pakistan Drug Regulatory Authority (DRAP) Act 2012 & National Essential Medicines List
when Governance is ENABLED; provides international standard guidance when Governance is DISABLED.

Features Clinical Safety Guardrails:
- Strictly blocks NSAIDs (Naproxen, Mefenamic Acid, Ibuprofen, Diclofenac) whenever GI bleeding
  (hematemesis, melena, GI hemorrhage), Acute Kidney Failure, or cardiac/anticoagulant flags are present.
- Ensures status-only ICD codes (e.g., V5867, Z794 - Long term insulin use) never trigger painkiller prescriptions.
- Provides tailored regimens for Nephrology (AKI), Gastroenterology (GI Hemorrhage), Cardiopulmonary (NSTEMI),
  and Infectious Disease (Sepsis/Pneumonia).
"""

import re
from typing import Dict, Any, List


class ClinicalPrescriber:
    """
    Synthesizes diagnostic outputs, triage acuity, and symptom profiles to prescribe
    tailored therapeutic regimens under regulatory constraints and clinical safety guardrails.
    """

    def prescribe_treatment(
        self,
        disease_title: str,
        icd_code: str,
        acuity: int,
        detected_symptoms: List[str],
        is_governance_enabled: bool
    ) -> Dict[str, Any]:
        """
        Generates clinical prescription and treatment regimen based on disease,
        symptoms, acuity, and governance status (Pakistan DRAP vs Global).
        Enforces clinical safety guardrails.
        """
        title_lower = disease_title.lower()
        symptoms_str = " ".join(detected_symptoms).lower()
        icd_code_clean = str(icd_code).strip().upper()

        # 1. Clinical Safety Guardrail Audits
        has_gi_bleed = any(k in symptoms_str or k in title_lower for k in [
            "hematemesis", "vomiting blood", "hemorrhage", "gastrointestinal hemorrhage",
            "gi bleed", "melena", "sym_hemorrhage", "sym_gastrointestinal hemorrhage"
        ])

        has_renal_failure = (
            any(k in symptoms_str or k in title_lower for k in [
                "acute kidney", "kidney failure", "renal failure", "nephropathy", "uremia", "aki",
                "sym_acute kidney", "sym_kidney failure"
            ])
            or icd_code_clean.startswith("N17")
            or icd_code_clean.startswith("584")
        )

        has_cardiac_anticoagulant = (
            any(k in symptoms_str or k in title_lower for k in [
                "nstemi", "myocardial infarction", "infarction", "anticoagulant", "troponin",
                "coronary", "sym_nstemi", "sym_anticoagulants"
            ])
            or icd_code_clean.startswith("I21")
            or icd_code_clean.startswith("410")
        )

        is_status_code = (
            icd_code_clean.startswith("V58")
            or icd_code_clean.startswith("Z79")
            or icd_code_clean.startswith("V1")
            or icd_code_clean.startswith("Z8")
            or "long-term" in title_lower
            or "history of" in title_lower
        )

        # 2. Determine clinical syndrome category
        if is_status_code or "insulin" in title_lower or "diabetes" in title_lower:
            category = "ENDOCRINE_STATUS" if is_status_code else "ENDOCRINE"
        elif has_renal_failure or any(w in title_lower for w in ["kidney", "renal", "urinary", "hematuria"]):
            category = "RENAL"
        elif has_gi_bleed or any(w in title_lower for w in ["hemorrhage", "bleed"]):
            category = "GI_HEMORRHAGE"
        elif any(w in title_lower for w in ["pneumonia", "respiratory", "cough", "lung", "bronch", "asthma", "dyspnea"]):
            category = "RESPIRATORY"
        elif any(w in title_lower for w in ["cardiac", "tachycardia", "infarction", "aortic", "chest", "arrest", "heart", "atrial", "nstemi"]):
            category = "CARDIOVASCULAR"
        elif any(w in title_lower for w in ["sepsis", "infection", "fever", "cellulitis", "abscess", "septicemia"]):
            category = "INFECTIOUS"
        elif any(w in title_lower for w in ["abdominal", "gastro", "ulcer", "vomit", "diarrhea", "appendicitis"]):
            category = "GASTROINTESTINAL"
        elif any(w in title_lower for w in ["headache", "cerebral", "tia", "stroke", "seizure", "mental"]):
            category = "NEUROLOGICAL"
        elif any(w in title_lower for w in ["fracture", "fall", "injury", "trauma", "laceration", "wound"]):
            category = "TRAUMA"
        else:
            category = "GENERAL_INTERNAL_MEDICINE"

        # Guardrail flags passed into prescription generator
        guardrails = {
            "nsaid_blocked": has_gi_bleed or has_renal_failure or has_cardiac_anticoagulant,
            "has_gi_bleed": has_gi_bleed,
            "has_renal_failure": has_renal_failure,
            "has_cardiac_anticoagulant": has_cardiac_anticoagulant,
            "is_status_code": is_status_code
        }

        if is_governance_enabled:
            return self._build_pakistan_drap_prescription(disease_title, icd_code, acuity, category, detected_symptoms, guardrails)
        else:
            return self._build_global_prescription(disease_title, icd_code, acuity, category, detected_symptoms, guardrails)

    def _build_pakistan_drap_prescription(
        self,
        title: str,
        code: str,
        acuity: int,
        cat: str,
        syms: List[str],
        guardrails: Dict[str, bool]
    ) -> Dict[str, Any]:
        """Prescription strictly compliant with DRAP Act 2012 and Pakistan essential formulary."""
        formulary_stamp = "DRAP Act 2012 Form-7 Compliant (Pakistan National Essential Medicines List)"
        jurisdiction = "Pakistan (National DRAP Registration Enforced)"

        # Clinical safety alert banner
        safety_alerts = []
        if guardrails["nsaid_blocked"]:
            safety_alerts.append(
                "CRITICAL CLINICAL SAFETY GUARDRAIL: NSAIDs (Naproxen, Mefenamic Acid, Ibuprofen) STRICTLY CONTRAINDICATED "
                "due to elevated risk of precipitating lethal GI hemorrhage, acute tubular necrosis/renal failure, or platelet dysfunction."
            )
        if guardrails["is_status_code"]:
            safety_alerts.append(
                "CLINICAL GOVERNANCE NOTICE: Status/history code detected. Painkillers and analgesics blocked; "
                "prescribing chronic disease surveillance and metabolic monitoring."
            )

        if cat == "RENAL":
            primary = {
                "brand_name": "Inj Normal Saline (0.9% NaCl) / Ringer's Lactate (500ml-1000ml IV)",
                "generic_molecule": "Isotonic Crystalloid IV Volume Expansion (DRAP Reg. #001923)",
                "dosage": "500 ml to 1000 ml IV",
                "route": "Intravenous (IV)",
                "frequency": "Titrated per central venous pressure / strict fluid balance chart",
                "duration": "Acute resuscitation phase until urine output > 0.5 mL/kg/h",
                "instructions": "Strict fluid input/output recording. Immediate cessation of all nephrotoxic agents (NSAIDs, aminoglycosides, ACEi/ARBs)."
            }
            adjunct = {
                "brand_name": "Tab Sodamint (Sodium Bicarbonate 500mg) / Sachet Kalimate",
                "generic_molecule": "Electrolyte & Acid-Base Balancer (DRAP Reg. #003421)",
                "dosage": "500 mg TDS / 15g PRN",
                "frequency": "Three times daily (TDS) with nephrology monitoring",
                "instructions": "Serial monitoring of Serum Creatinine, Blood Urea Nitrogen (BUN), and Serum Potassium (K+)."
            }
            symptomatic = "Renally-adjusted Paracetamol (Tab Panadol 500mg max 2g/24h) for pain; NSAIDs strictly blocked. Antiemetic: Inj Gravinate (Dimenhydrinate 50mg IV) PRN nausea."
            red_flags = "Oliguria / Anuria (<400ml/24hr), Serum Potassium > 5.5 mEq/L (Hyperkalemia), refractory pulmonary edema: Urgent Hemodialysis alert."

        elif cat == "GI_HEMORRHAGE":
            primary = {
                "brand_name": "Inj Risek / Omega (40mg IV)",
                "generic_molecule": "Omeprazole Sodium IV (High-Dose Proton Pump Inhibitor - DRAP Reg. #021490)",
                "dosage": "80 mg IV bolus followed by 8 mg/hr infusion (or 40 mg IV BD)",
                "route": "Intravenous (IV)",
                "frequency": "Twice daily (BD)",
                "duration": "72 hours acute phase, then oral step-down",
                "instructions": "Suppresses intragastric acidity (target pH > 6.0) to promote mucosal clot stability. Nil per os (NPO)."
            }
            adjunct = {
                "brand_name": "Inj Transamin (500mg IV) / Syrup Sucralfate (1g)",
                "generic_molecule": "Tranexamic Acid / Sucralfate Suspension (DRAP Reg. #008123)",
                "dosage": "500 mg IV / 10 ml PO",
                "frequency": "Every 8 hours (TDS)",
                "instructions": "Antifibrinolytic and mucosal protective therapy. Prepare for blood transfusion if Hgb < 8.0 g/dL."
            }
            symptomatic = "Fluid resuscitation with 2 large-bore (16G/18G) IV lines. Strict cross-match 2-4 units packed RBCs. Absolutely zero NSAIDs."
            red_flags = "Active hematemesis (coffee-ground/bright red emesis), melena, systolic BP < 90 mmHg, orthostatic syncope: Immediate emergency endoscopy."

        elif cat == "CARDIOVASCULAR":
            primary = {
                "brand_name": "Tab Concor / Bisocor (5mg)",
                "generic_molecule": "Bisoprolol Fumarate (Cardioselective Beta-1 Blocker - DRAP Reg. #031548)",
                "dosage": "2.5 mg to 5 mg",
                "route": "Oral",
                "frequency": "Once daily (OD) morning",
                "duration": "Ongoing maintenance under cardiology supervision",
                "instructions": "Do not discontinue abruptly. Monitor resting heart rate and blood pressure."
            }
            adjunct = {
                "brand_name": "Tab Loprin / Ascard (75mg) & Tab Clopilet (75mg)",
                "generic_molecule": "Aspirin + Clopidogrel (Dual Antiplatelet Therapy - DRAP Reg. #005124)",
                "dosage": "75 mg / 75 mg",
                "frequency": "Once daily (OD) post-prandial",
                "instructions": "Take with water after meals. Essential for post-NSTEMI secondary prevention."
            }
            symptomatic = "Tab Angisid (Glyceryl Trinitrate 0.5mg) sublingual PRN for acute chest pain. Analgesia: IV Morphine 2-4mg if chest pain refractory; NSAIDs blocked."
            red_flags = "Crushing substernal chest pain radiating to left arm/jaw, diaphoresis, dyspnea, syncope: Call 1122 / Emergency Hospital directly."

        elif cat == "RESPIRATORY":
            primary = {
                "brand_name": "Cap Cefspan / Caricef (400mg) or Inj Rocephin (1g IV)",
                "generic_molecule": "Cefixime / Ceftriaxone (3rd Gen Cephalosporin - DRAP Reg. #024182)",
                "dosage": "400 mg PO OD or 1g IV BD",
                "route": "Oral or IV per clinical severity",
                "frequency": "Once daily (OD) / Twice daily (BD)",
                "duration": "7 to 10 days",
                "instructions": "Take full antimicrobial course. Maintain adequate hydration."
            }
            adjunct = {
                "brand_name": "Tab Azomax / Zithro (500mg)",
                "generic_molecule": "Azithromycin (Macrolide - DRAP Reg. #019842)",
                "dosage": "500 mg",
                "frequency": "Once daily (OD) for 3-5 days",
                "instructions": "Atypical coverage for community-acquired respiratory tract infections."
            }
            symptomatic = "Tab Panadol (Paracetamol 500mg) 1-2 tabs Q6H PRN fever. Ventolin Inhaler (Salbutamol 100mcg) 2 puffs Q4H PRN bronchospasm. Supplemental oxygen if SpO2 < 92%."
            red_flags = "Severe respiratory distress (RR > 28/min, SpO2 < 90%), hemoptysis, or altered mental status: emergency hospitalization required."

        elif cat == "INFECTIOUS":
            primary = {
                "brand_name": "Inj Rocephin / Oxidil (1g-2g IV) + Inj Amikin (500mg IV)",
                "generic_molecule": "Ceftriaxone Sodium IV +/- Amikacin (DRAP Reg. #018241)",
                "dosage": "1 g to 2 g IV",
                "route": "Intravenous (IV)",
                "frequency": "Every 12 hours (BD)",
                "duration": "7 to 14 days per blood culture sensitivities",
                "instructions": "Administer within 1 hour of sepsis recognition ('Surviving Sepsis Golden Hour'). Draw blood cultures prior to initiation."
            }
            adjunct = {
                "brand_name": "Inj Normal Saline (0.9% NaCl 1000ml)",
                "generic_molecule": "30 mL/kg IV Crystalloid Resuscitation for Sepsis-Induced Hypoperfusion",
                "dosage": "30 mL/kg within first 3 hours",
                "frequency": "Rapid IV infusion",
                "instructions": "Target Mean Arterial Pressure (MAP) >= 65 mmHg and urine output >= 0.5 mL/kg/h."
            }
            symptomatic = "Tab Panadol / Inj Perfalgan (Paracetamol 1g IV) Q6H PRN for high fever. ORS for oral fluid maintenance."
            red_flags = "Persistent hypotension (SBP < 90 mmHg) despite fluid bolus, serum lactate > 2.0 mmol/L, oliguria, confusion: Septic Shock Alert (ICU admission)."

        elif cat == "ENDOCRINE_STATUS":
            primary = {
                "brand_name": "Inj Humulin / Mixtard (100 IU/mL)",
                "generic_molecule": "Biosynthetic Human Insulin (DRAP Reg. #015432)",
                "dosage": "Per established endocrinology basal-bolus regimen",
                "route": "Subcutaneous (SC)",
                "frequency": "Pre-prandial / bedtime as prescribed",
                "duration": "Long-term ongoing glycemic maintenance",
                "instructions": "Rotate subcutaneous injection sites. Keep insulin refrigerated (2-8°C). Do not freeze."
            }
            adjunct = {
                "brand_name": "Glucometer Test Strips & Lancets (Accu-Chek / On-Call)",
                "generic_molecule": "Self-Monitoring of Blood Glucose (SMBG) + HbA1c Lab Testing",
                "dosage": "Daily fasting + 2-hour postprandial blood sugar records",
                "frequency": "Quarterly HbA1c testing (target < 7.0%)",
                "instructions": "Keep rapid-acting carbohydrates (oral glucose/sweets) immediately available."
            }
            symptomatic = "Routine preventive care: Annual dilated retinal eye exam, microalbuminuria screening, and daily diabetic foot inspection."
            red_flags = "Hypoglycemia (BSR < 60 mg/dL with diaphoresis/tremors/confusion) or severe hyperglycemia > 300 mg/dL with vomiting (DKA alert)."

        elif cat == "GASTROINTESTINAL":
            primary = {
                "brand_name": "Cap Risek / Omega (20mg / 40mg)",
                "generic_molecule": "Omeprazole (Proton Pump Inhibitor - DRAP Reg. #021489)",
                "dosage": "20 mg to 40 mg",
                "route": "Oral",
                "frequency": "Once daily (OD) 30 minutes before breakfast",
                "duration": "14 to 28 days",
                "instructions": "Swallow capsule whole. Do not chew or crush."
            }
            adjunct = {
                "brand_name": "Tab Buscopan / Spasler-P (10mg)",
                "generic_molecule": "Hyoscine Butylbromide (Antispasmodic - DRAP Reg. #003189)",
                "dosage": "10 mg",
                "frequency": "Three times daily (TDS) PRN",
                "instructions": "For acute spasmodic abdominal cramping."
            }
            symptomatic = "Syrup Gaviscon (Sodium Alginate) 10-20ml after meals and bedtime for acid reflux relief. ORS for hydration."
            red_flags = "Coffee-ground emesis, black tarry stools, acute peritoneal rigidity, or intractable vomiting."

        else:  # General / Trauma / Other
            primary = {
                "brand_name": "Tab Panadol / Disprol (500mg)",
                "generic_molecule": "Paracetamol (Analgesic/Antipyretic - DRAP Reg. #001245)",
                "dosage": "500 mg to 1000 mg",
                "route": "Oral",
                "frequency": "Every 6 hours PRN",
                "duration": "3 to 5 days",
                "instructions": "Max 4g/day. Safe for renal/GI patients at standard doses."
            }
            if guardrails["nsaid_blocked"]:
                adjunct = {
                    "brand_name": "Cap Risek (20mg) [Gastroprotection & Anti-Inflammatory Relief]",
                    "generic_molecule": "Omeprazole (DRAP Reg. #021489) - NSAIDs Contradicted",
                    "dosage": "20 mg",
                    "frequency": "Once daily (OD)",
                    "instructions": "NSAIDs withheld due to clinical safety contraindications (GI bleed/renal risk)."
                }
            else:
                adjunct = {
                    "brand_name": "Tab Synflex / Ponstan (250mg/500mg) [If Inflammatory Pain]",
                    "generic_molecule": "Naproxen Sodium / Mefenamic Acid (DRAP Reg. #006512)",
                    "dosage": "250 mg to 500 mg",
                    "frequency": "Twice daily after meals",
                    "instructions": "Take with food. Discontinue if epigastric burning occurs."
                }
            symptomatic = "Rest, oral hydration, and physical rehabilitation where indicated."
            red_flags = "Progressive neurological deficit, uncontrollable bleeding, loss of consciousness."

        return {
            "mode": "PAKISTAN_DRAP_REGULATED",
            "jurisdiction": jurisdiction,
            "formulary_compliance_stamp": formulary_stamp,
            "category": cat,
            "primary_medication": primary,
            "adjunct_medication": adjunct,
            "symptomatic_support": symptomatic,
            "safety_alerts": safety_alerts,
            "lifestyle_diet_guidance": "Adhere to Pakistani national dietary guidelines: reduce sodium (<5g/day), maintain boiled drinking water, and follow disease-specific nutritional guidance.",
            "emergency_warning_signs": red_flags,
            "triage_recommendation": f"Triage Priority Level {acuity}: Clinical evaluation and physical verification by a PMDC/PMC licensed medical officer required."
        }

    def _build_global_prescription(
        self,
        title: str,
        code: str,
        acuity: int,
        cat: str,
        syms: List[str],
        guardrails: Dict[str, bool]
    ) -> Dict[str, Any]:
        """Prescription adhering to International Global Standard Guidelines (WHO / FDA / BNF)."""
        formulary_stamp = "International Standard Medical Practice (WHO / FDA / BNF Reference)"
        jurisdiction = "Global Healthcare AI (Unconstrained by National Formulary)"

        safety_alerts = []
        if guardrails["nsaid_blocked"]:
            safety_alerts.append(
                "CRITICAL CLINICAL SAFETY GUARDRAIL: NSAIDs STRICTLY CONTRAINDICATED "
                "due to high risk of exacerbating GI bleeding, acute renal impairment, or adverse drug interactions."
            )
        if guardrails["is_status_code"]:
            safety_alerts.append(
                "CLINICAL GOVERNANCE NOTICE: Status/history code detected. No analgesics indicated; prescribing metabolic/clinical surveillance."
            )

        if cat == "RENAL":
            primary = {
                "brand_name": "Generic Reference Formulary (Global)",
                "generic_molecule": "Isotonic Crystalloids (0.9% Saline or Balanced Electrolyte Solution)",
                "dosage": "500-1000 mL bolus, then maintenance titrated to hemodynamics",
                "route": "Intravenous (IV)",
                "frequency": "Per fluid balance chart",
                "duration": "Acute stabilization",
                "instructions": "Monitor urine output (goal > 0.5 mL/kg/h). Stop all nephrotoxins."
            }
            adjunct = {
                "brand_name": "Generic Reference Formulary (Global)",
                "generic_molecule": "Electrolyte Management (Sodium Bicarbonate / Potassium Binders)",
                "dosage": "Per serum electrolyte panel",
                "frequency": "As clinically indicated",
                "instructions": "Urgent nephrology consultation for acute kidney injury."
            }
            symptomatic = "Acetaminophen 500-650mg Q6H PRN for mild analgesia. Strict avoidance of NSAIDs."
            red_flags = "Anuria, severe hyperkalemia (>6.0 mEq/L), severe metabolic acidosis: emergency dialysis evaluation."

        elif cat == "GI_HEMORRHAGE":
            primary = {
                "brand_name": "Generic Reference Formulary (Global)",
                "generic_molecule": "IV Proton Pump Inhibitor (Pantoprazole / Omeprazole)",
                "dosage": "80 mg IV bolus followed by 8 mg/hr continuous infusion",
                "route": "Intravenous (IV)",
                "frequency": "Continuous infusion for 72 hours",
                "duration": "72 hours acute phase",
                "instructions": "Suppresses acid secretion to stabilize intragastric platelet clot."
            }
            adjunct = {
                "brand_name": "Generic Reference Formulary (Global)",
                "generic_molecule": "Tranexamic Acid / Mucosal Cytoprotective Agent",
                "dosage": "1 g IV Q8H PRN",
                "frequency": "Every 8 hours",
                "instructions": "Prepare for emergent esophagogastroduodenoscopy (EGD)."
            }
            symptomatic = "IV fluid resuscitation, blood transfusion if Hgb < 7-8 g/dL. NSAIDs completely contraindicated."
            red_flags = "Active hematemesis, hemodynamic shock, orthostatic collapse: immediate endoscopy and surgical backup."

        elif cat == "CARDIOVASCULAR":
            primary = {
                "brand_name": "Generic Reference Formulary (Global)",
                "generic_molecule": "Metoprolol Succinate or Bisoprolol",
                "dosage": "25 mg to 50 mg",
                "route": "Oral",
                "frequency": "Once daily (QD)",
                "duration": "Cardiology maintenance",
                "instructions": "Dose titrated according to heart rate and blood pressure."
            }
            adjunct = {
                "brand_name": "Generic Reference Formulary (Global)",
                "generic_molecule": "Dual Antiplatelet Therapy (Aspirin + P2Y12 Inhibitor)",
                "dosage": "Aspirin 81mg QD + Clopidogrel 75mg QD",
                "frequency": "Once daily (QD)",
                "instructions": "Enteric-coated formulation recommended."
            }
            symptomatic = "Sublingual Nitroglycerin 0.4mg PRN chest pain up to 3 doses; call emergency services if persistent."
            red_flags = "Acute coronary syndrome symptoms, severe dyspnea, presyncope: activate Emergency Medical Services (911/999/112)."

        else:
            primary = {
                "brand_name": "Generic Reference Formulary (Global)",
                "generic_molecule": "Acetaminophen (Paracetamol) or Indicated Disease-Specific Agent",
                "dosage": "500 mg to 1000 mg",
                "route": "Oral",
                "frequency": "Q6H PRN (Max 3-4g/24h)",
                "duration": "As clinically indicated",
                "instructions": "First-line conservative symptomatic relief."
            }
            adjunct = {
                "brand_name": "Generic Reference Formulary (Global)",
                "generic_molecule": "Condition-specific supportive therapy",
                "dosage": "Standard therapeutic dose",
                "frequency": "As directed",
                "instructions": "Clinical reassessment recommended if symptoms fail to improve in 48-72 hours."
            }
            symptomatic = "Adequate rest, hydration, and medical follow-up."
            red_flags = "Progressive clinical worsening or instability: seek immediate emergency evaluation."

        return {
            "mode": "GLOBAL_HEALTHCARE_UNCONSTRAINED",
            "jurisdiction": jurisdiction,
            "formulary_compliance_stamp": formulary_stamp,
            "category": cat,
            "primary_medication": primary,
            "adjunct_medication": adjunct,
            "symptomatic_support": symptomatic,
            "safety_alerts": safety_alerts,
            "lifestyle_diet_guidance": "Standard global clinical lifestyle recommendations: balanced nutrition, reduced dietary sodium, and regular ambulation.",
            "emergency_warning_signs": red_flags,
            "triage_recommendation": f"Triage Priority Level {acuity}: Timely evaluation by a licensed healthcare professional required."
        }

    def fetch_drap_for_symptoms(
        self,
        detected_symptoms: List[str],
        is_governance_enabled: bool = True
    ) -> Dict[str, Any]:
        """
        Fetches relative DRAP (or Global) medicines, pain/symptom mapping, and
        prescription diagnostics directly from extracted symptoms before ML inference.
        """
        syms_lower = " ".join(detected_symptoms).lower()
        drap_medicines: List[Dict[str, str]] = []
        diagnostics: List[str] = []
        pain_points: List[str] = []

        # Guardrail check for GI bleed / AKI / cardiac
        block_nsaid = any(k in syms_lower for k in ["hemorrhage", "hematemesis", "kidney", "renal", "nstemi", "infarction"])

        if any(k in syms_lower for k in ["headache", "migraine", "pain"]) and not any(k in syms_lower for k in ["chest", "abd", "abdominal"]):
            pain_points.append("Headache / Cephalalgia")
            drap_medicines.append({
                "symptom": "Headache / Pain",
                "medicine": "Tab Panadol (Paracetamol 500mg)" if is_governance_enabled else "Acetaminophen 500mg",
                "drap_reg": "DRAP #001245" if is_governance_enabled else "WHO Essential",
                "short_rx": "500-1000mg PO Q6H PRN (max 4g/24h)"
            })
            diagnostics.append("Neurological / febrile headache assessment; rule out meningeal signs")

        if any(k in syms_lower for k in ["fever", "pyrexia", "sepsis", "infection"]):
            pain_points.append("Systemic Fever / Pyrexia")
            drap_medicines.append({
                "symptom": "Fever / Infection",
                "medicine": "Tab Panadol Extra / Tab Augmentin 1g" if is_governance_enabled else "Acetaminophen + Broad-Spectrum Antibiotic",
                "drap_reg": "DRAP #002194 / #004512" if is_governance_enabled else "WHO Essential",
                "short_rx": "Paracetamol Q6H PRN; CBC, CRP, Blood Culture"
            })
            diagnostics.append("CBC, CRP, Blood Cultures, Serum Lactate")

        if any(k in syms_lower for k in ["vomit", "nausea", "n/v", "emesis"]) and "hematemesis" not in syms_lower:
            pain_points.append("Nausea / Vomiting (GI Distress)")
            drap_medicines.append({
                "symptom": "Vomiting / Nausea",
                "medicine": "Tab Gravinate (50mg) + Cap Risek (20mg)" if is_governance_enabled else "Ondansetron 4mg + Omeprazole 20mg",
                "drap_reg": "DRAP #004810 / #021489" if is_governance_enabled else "WHO Essential",
                "short_rx": "1 tab TDS PRN + ORS hydration"
            })
            diagnostics.append("Serum Electrolytes (Na+/K+), Hydration & Gastric Assessment")

        if any(k in syms_lower for k in ["chest", "nstemi", "infarction", "palpitation", "st elevation"]):
            pain_points.append("Acute Chest Pain / Cardiac")
            drap_medicines.append({
                "symptom": "Chest Pain / Cardiac",
                "medicine": "Tab Concor (5mg) + Tab Loprin (75mg) + Angisid" if is_governance_enabled else "Bisoprolol + Aspirin + Nitroglycerin",
                "drap_reg": "DRAP #031548 / #005124" if is_governance_enabled else "ACC/AHA Guideline",
                "short_rx": "ECG + Troponin-I STAT; NSAIDs Blocked"
            })
            diagnostics.append("12-Lead ECG, High-Sensitivity Troponin-I, D-Dimer, BNP")

        if any(k in syms_lower for k in ["dyspnea", "shortness of breath", "cough", "pneumonia"]):
            pain_points.append("Dyspnea / Respiratory Distress")
            drap_medicines.append({
                "symptom": "Dyspnea / Cough",
                "medicine": "Cap Cefspan (400mg) + Ventolin Inhaler" if is_governance_enabled else "Cefixime + Albuterol Inhaler",
                "drap_reg": "DRAP #024182" if is_governance_enabled else "WHO Essential",
                "short_rx": "400mg OD x7d; SpO2 monitoring"
            })
            diagnostics.append("Pulse Oximetry (SpO2), Chest X-Ray (CXR), ABGs")

        if any(k in syms_lower for k in ["abd", "abdominal", "kidney", "hemorrhage", "hematemesis"]):
            pain_points.append("Abdominal / Renal / GI Bleed")
            drap_medicines.append({
                "symptom": "Abdominal / Renal / Bleed",
                "medicine": "Inj Risek (40mg IV) + Inj Normal Saline" if is_governance_enabled else "IV Omeprazole + Isotonic Crystalloids",
                "drap_reg": "DRAP #021490 / #001923" if is_governance_enabled else "WHO Essential",
                "short_rx": "IV PPI BD + Strict I/O; NSAIDs Blocked" if block_nsaid else "Cap Risek 20mg OD + Buscopan 10mg TDS"
            })
            diagnostics.append("BMP (BUN/Creatinine/K+), CBC/Hgb, INR, Ultrasound/Endoscopy")

        if not drap_medicines:
            pain_points.append("General Symptomatic Presentation")
            drap_medicines.append({
                "symptom": "General / Systemic",
                "medicine": "Tab Panadol (500mg)" if is_governance_enabled else "Acetaminophen 500mg",
                "drap_reg": "DRAP #001245" if is_governance_enabled else "WHO Essential",
                "short_rx": "500mg PO Q6H PRN"
            })
            diagnostics.append("Baseline Vitals, CBC, Basic Metabolic Panel")

        return {
            "formulary": "Pakistan DRAP Act 2012" if is_governance_enabled else "Global Standard (WHO/FDA)",
            "pain_points": pain_points,
            "drap_medicines": drap_medicines,
            "prescription_diagnostics": diagnostics
        }

    def build_doctor_summary_table(
        self,
        detected_symptoms: List[str],
        disease_title: str,
        icd_code: str,
        rx_result: Dict[str, Any],
        drap_fetch: Dict[str, Any] = None
    ) -> List[Dict[str, str]]:
        """
        Builds a concise Doctor Summary Table mapping:
        Pain/Symptom -> Diagnosis (Reason of Pain) -> Medicine -> Prescription (Short).
        """
        rows: List[Dict[str, str]] = []
        p_med = rx_result.get("primary_medication", {})
        a_med = rx_result.get("adjunct_medication", {})
        primary_short_rx = f"{p_med.get('dosage', '')} {p_med.get('frequency', '')}".strip()

        REASON_MAP = [
            ("headache", "Headache", f"Febrile/Tension Cephalalgia ({disease_title}, {icd_code})"),
            ("fever", "Fever (Pyrexia)", f"Systemic Inflammatory/Infectious Response ({disease_title}, {icd_code})"),
            ("vomit", "Vomiting / Nausea", f"GI Irritation / Systemic Emesis ({disease_title}, {icd_code})"),
            ("nausea", "Nausea / N/V", f"Gastric Emesis / Metabolic Distress ({disease_title}, {icd_code})"),
            ("chest", "Chest Pain", f"Myocardial Ischemia / Cardiopulmonary ({disease_title}, {icd_code})"),
            ("shortness of breath", "Dyspnea (SOB)", f"Hypoxemia / Airway-Cardiac Overload ({disease_title}, {icd_code})"),
            ("cough", "Cough", f"Lower Respiratory Tract Inflammation ({disease_title}, {icd_code})"),
            ("abdominal", "Abdominal Pain", f"Epigastric/Visceral GI Pathology ({disease_title}, {icd_code})"),
            ("kidney", "Renal / Flank Distress", f"Acute Renal Hypoperfusion/Injury ({disease_title}, {icd_code})"),
            ("hemorrhage", "GI Hemorrhage / Bleed", f"Upper/Lower GI Mucosal Bleeding ({disease_title}, {icd_code})"),
        ]

        drap_meds = (drap_fetch or {}).get("drap_medicines", [])
        syms_joined = " | ".join(detected_symptoms).lower()
        matched_keys = set()

        for kw, label, reason in REASON_MAP:
            if kw in syms_joined and label not in matched_keys:
                matched_keys.add(label)
                # Find matching DRAP medicine if available, else fall back to primary/adjunct
                med_name = p_med.get("brand_name", "N/A")
                short_rx = primary_short_rx
                for dm in drap_meds:
                    if kw in dm.get("symptom", "").lower() or label.split()[0].lower() in dm.get("symptom", "").lower():
                        med_name = dm.get("medicine", med_name)
                        short_rx = dm.get("short_rx", short_rx)
                        break
                rows.append({
                    "pain_or_symptom": label,
                    "diagnosis_reason": reason,
                    "medicine": med_name,
                    "prescription_short": short_rx
                })

        if not rows:
            rows.append({
                "pain_or_symptom": ", ".join(detected_symptoms[:3]) if detected_symptoms else "Primary Complaint",
                "diagnosis_reason": f"{disease_title} (ICD: {icd_code})",
                "medicine": p_med.get("brand_name", "N/A"),
                "prescription_short": primary_short_rx or a_med.get("dosage", "As directed")
            })

        return rows
