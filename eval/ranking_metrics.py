"""
Ranking metrics for lead scoring: Precision@K and Lift chart.
Run from project root after training: python -m eval.ranking_metrics
"""

import os
import sys
import json
import joblib
import numpy as np
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

DATA_PATH = BASE_DIR / "data" / "Lead Scoring.csv"
FEATURES_CSV = BASE_DIR / "data" / "leads_features.csv"
MODEL_PATH = BASE_DIR / "model" / "lead_score_model.pkl"


def load_data_and_model():
    if FEATURES_CSV.exists():
        df = pd.read_csv(FEATURES_CSV)
    else:
        df = pd.read_csv(DATA_PATH)
    artefact = joblib.load(MODEL_PATH)
    model = artefact["model"]
    le = artefact["label_encoders"]
    num_cols = artefact["num_cols"]
    cat_cols = artefact["cat_cols"]
    all_cols = artefact["all_cols"]
    return df, model, le, num_cols, cat_cols, all_cols


def precision_at_k(y_true: np.ndarray, y_score: np.ndarray, k: int) -> float:
    """Precision@K: of top-K by score, how many are positive."""
    order = np.argsort(-y_score)
    top_k = order[:k]
    return float(np.sum(y_true[top_k])) / k if k else 0.0


def lift_at_k(y_true: np.ndarray, y_score: np.ndarray, k: int) -> float:
    """Lift@K = (Precision@K) / (baseline positive rate)."""
    baseline = float(np.mean(y_true))
    if baseline <= 0:
        return 0.0
    prec = precision_at_k(y_true, y_score, k)
    return prec / baseline


def main():
    df, model, label_encoders, num_cols, cat_cols, all_cols = load_data_and_model()
    missing = [c for c in all_cols if c not in df.columns]
    for c in missing:
        df[c] = 0
    df_model = df[all_cols + ["Converted"]].copy()
    for col in num_cols:
        if col in df_model.columns:
            df_model[col] = pd.to_numeric(df_model[col], errors="coerce").fillna(0)
    for col in cat_cols:
        if col in df_model.columns and col in label_encoders:
            le = label_encoders[col]
            df_model[col] = df_model[col].astype(str).apply(lambda x: le.transform([x])[0] if x in le.classes_ else 0)
    X = df_model[all_cols].values
    y = df_model["Converted"].values
    proba = model.predict_proba(X)[:, 1]
    y_true = y
    print("Precision@K (top K by score)")
    for k in [10, 20, 50, 100]:
        p = precision_at_k(y_true, proba, min(k, len(y_true)))
        print(f"  K={k}: {p:.4f}")
    print("Lift@K")
    for k in [10, 20, 50, 100]:
        l = lift_at_k(y_true, proba, min(k, len(y_true)))
        print(f"  K={k}: {l:.2f}")
    out = BASE_DIR / "results" / "ranking_metrics.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    metrics = {
        "precision_at_k": {k: precision_at_k(y_true, proba, min(k, len(y_true))) for k in [10, 20, 50, 100]},
        "lift_at_k": {k: lift_at_k(y_true, proba, min(k, len(y_true))) for k in [10, 20, 50, 100]},
    }
    with open(out, "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
