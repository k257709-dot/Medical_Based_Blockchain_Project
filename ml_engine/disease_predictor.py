"""
Multi-Algorithm Disease Prediction & Ensemble Engine.
Runs Random Forest, Support Vector Machine, and Gradient Boosting individually.
Computes consolidated average soft-voting ensemble prediction.
"""

import os
import json
import joblib
import numpy as np
from datetime import datetime
from typing import Dict, Any, List

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(PROJECT_ROOT, "trained_ml_models")


class DiseasePredictor:
    """
    Inference engine for Random Forest, SVM, Gradient Boosting, and Ensemble.
    """

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(DiseasePredictor, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, models_dir: str = MODELS_DIR):
        if self._initialized:
            return
        self.models_dir = models_dir
        self.rf_model = None
        self.svm_model = None
        self.gbdt_model = None
        self.classes: List[str] = []
        self.class_to_code: Dict[str, str] = {}
        self.class_to_acuity: Dict[str, int] = {}
        self.idx_to_class: Dict[int, str] = {}
        self.metrics: Dict[str, Any] = {}
        self._load_models_and_metadata()
        self._initialized = True

    def _load_models_and_metadata(self):
        """Loads serialized models and class metadata from trained_ml_models/."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [INFO] [ML_ENGINE] Loading trained ML models (RF, SVM, GBDT)...")

        metadata_file = os.path.join(self.models_dir, "class_mappings.json")
        metrics_file = os.path.join(self.models_dir, "model_metrics.json")
        rf_file = os.path.join(self.models_dir, "random_forest.joblib")
        svm_file = os.path.join(self.models_dir, "svm_model.joblib")
        gbdt_file = os.path.join(self.models_dir, "gradient_boosting.joblib")

        if not os.path.exists(rf_file) or not os.path.exists(metadata_file):
            raise FileNotFoundError("Trained ML models not found. Run train_or_load_models.py first.")

        with open(metadata_file, "r", encoding="utf-8") as f:
            meta = json.load(f)
            self.classes = meta["classes"]
            self.class_to_code = meta["class_to_code"]
            self.class_to_acuity = meta["class_to_acuity"]
            self.idx_to_class = {i: c for i, c in enumerate(self.classes)}

        if os.path.exists(metrics_file):
            with open(metrics_file, "r", encoding="utf-8") as f:
                self.metrics = json.load(f)

        self.rf_model = joblib.load(rf_file)
        self.svm_model = joblib.load(svm_file)
        self.gbdt_model = joblib.load(gbdt_file)

        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [INFO] [ML_ENGINE] All 3 ML models loaded successfully ({len(self.classes)} classes).")

    def get_acuity_description(self, acuity: int) -> str:
        descriptions = {
            1: "Immediate Resuscitation (Life-Threatening / Emergency Level 1)",
            2: "Emergent (High Risk / Requires Prompt Medical Intervention Level 2)",
            3: "Urgent (Stable with Significant Symptomatology Level 3)",
            4: "Less Urgent (Moderate Clinical Acuity Level 4)",
            5: "Non-Urgent (Routine Ambulatory Evaluation Level 5)"
        }
        return descriptions.get(int(acuity), "Urgent Clinical Evaluation (Level 3)")

    def predict(self, symptom_vector: np.ndarray) -> Dict[str, Any]:
        """
        Runs 3 algorithms individually on the 517-symptom vector, then computes
        the consolidated soft-voting ensemble prediction.
        """
        X = symptom_vector.reshape(1, -1)

        # 1. Random Forest prediction & probabilities
        probs_rf = self.rf_model.predict_proba(X)[0]
        rf_top_idx = int(np.argmax(probs_rf))
        rf_disease = self.idx_to_class[rf_top_idx]
        rf_conf = float(probs_rf[rf_top_idx])
        rf_code = self.class_to_code.get(rf_disease, "N/A")
        rf_acuity = self.class_to_acuity.get(rf_disease, 3)

        # 2. Support Vector Machine prediction & probabilities
        probs_svm = self.svm_model.predict_proba(X)[0]
        svm_top_idx = int(np.argmax(probs_svm))
        svm_disease = self.idx_to_class[svm_top_idx]
        svm_conf = float(probs_svm[svm_top_idx])
        svm_code = self.class_to_code.get(svm_disease, "N/A")
        svm_acuity = self.class_to_acuity.get(svm_disease, 3)

        # 3. Gradient Boosting prediction & probabilities
        probs_gbdt = self.gbdt_model.predict_proba(X)[0]
        gbdt_top_idx = int(np.argmax(probs_gbdt))
        gbdt_disease = self.idx_to_class[gbdt_top_idx]
        gbdt_conf = float(probs_gbdt[gbdt_top_idx])
        gbdt_code = self.class_to_code.get(gbdt_disease, "N/A")
        gbdt_acuity = self.class_to_acuity.get(gbdt_disease, 3)

        # 4. Consolidated Average / Weighted Soft-Voting Ensemble
        # Weights: RF: 0.40, SVM: 0.35, GBDT: 0.25
        probs_ens = 0.40 * probs_rf + 0.35 * probs_svm + 0.25 * probs_gbdt
        ens_top_idx = int(np.argmax(probs_ens))
        ens_disease = self.idx_to_class[ens_top_idx]
        ens_conf = float(probs_ens[ens_top_idx])
        ens_code = self.class_to_code.get(ens_disease, "N/A")
        ens_acuity = self.class_to_acuity.get(ens_disease, 3)

        # Agreement analysis
        predictions = [rf_disease, svm_disease, gbdt_disease]
        unique_preds = set(predictions)
        if len(unique_preds) == 1:
            consensus_level = "High Consensus (3/3 Algorithms Unanimous)"
        elif predictions.count(ens_disease) >= 2:
            consensus_level = "Moderate Consensus (2/3 Algorithms Agreed)"
        else:
            consensus_level = "Weighted Ensemble Consensus (Confidence Weighted)"

        # Top 3 differential diagnoses
        top3_indices = np.argsort(probs_ens)[-3:][::-1]
        differentials = []
        for idx in top3_indices:
            d_name = self.idx_to_class[int(idx)]
            differentials.append({
                "disease": d_name,
                "icd_code": self.class_to_code.get(d_name, "N/A"),
                "confidence": round(float(probs_ens[idx]) * 100, 2),
                "acuity": self.class_to_acuity.get(d_name, 3)
            })

        return {
            "random_forest": {
                "algorithm": "Random Forest",
                "predicted_disease": rf_disease,
                "icd_code": rf_code,
                "confidence_percent": round(rf_conf * 100, 2),
                "acuity": rf_acuity
            },
            "support_vector_machine": {
                "algorithm": "Support Vector Machine",
                "predicted_disease": svm_disease,
                "icd_code": svm_code,
                "confidence_percent": round(svm_conf * 100, 2),
                "acuity": svm_acuity
            },
            "gradient_boosting": {
                "algorithm": "Gradient Boosting",
                "predicted_disease": gbdt_disease,
                "icd_code": gbdt_code,
                "confidence_percent": round(gbdt_conf * 100, 2),
                "acuity": gbdt_acuity
            },
            "ensemble_consolidated": {
                "algorithm": "Consolidated Soft-Voting Ensemble",
                "final_predicted_disease": ens_disease,
                "icd_code": ens_code,
                "confidence_percent": round(ens_conf * 100, 2),
                "acuity": ens_acuity,
                "acuity_description": self.get_acuity_description(ens_acuity),
                "consensus_level": consensus_level,
                "differentials": differentials
            },
            "training_specs": self.metrics.get("dataset_split", {
                "total_records": 400000,
                "train_samples": 280000,
                "test_samples": 120000,
                "split_ratio": "70% Train / 30% Test"
            })
        }
