"""
Feature engineering pipeline for Lead Scoring.
Raw data -> derived features -> output for training.

Derived features (when columns exist):
- lead_engagement_score: weighted combination of TotalVisits, Total Time Spent, Page Views
- is_high_activity: TotalVisits > median
- last_activity_is_email: 1 if Last Activity relates to email (e.g. "Email Opened")
When date columns exist (e.g. Created On, Last Activity Date):
- lead_age_days, time_since_last_contact_days
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "Lead Scoring.csv"
OUTPUT_PATH = BASE_DIR / "data" / "leads_features.csv"


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add derived features to raw lead dataframe."""
    out = df.copy()

    # Engagement score (normalize and combine)
    if "Total Visits" in out.columns or "TotalVisits" in out.columns:
        v = out.get("TotalVisits", out.get("Total Visits", 0))
        out["lead_engagement_visits"] = pd.to_numeric(v, errors="coerce").fillna(0)
    if "Total Time Spent on Website" in out.columns:
        t = pd.to_numeric(out["Total Time Spent on Website"], errors="coerce").fillna(0)
        out["lead_engagement_time"] = t / (t.max() + 1e-6)
    if "Page Views Per Visit" in out.columns:
        pv = pd.to_numeric(out["Page Views Per Visit"], errors="coerce").fillna(0)
        out["lead_engagement_pages"] = pv / (pv.max() + 1e-6)

    # Composite engagement score
    cols_eng = [c for c in ["lead_engagement_visits", "lead_engagement_time", "lead_engagement_pages"] if c in out.columns]
    if cols_eng:
        out["lead_engagement_score"] = out[cols_eng].mean(axis=1)
    else:
        out["lead_engagement_score"] = 0.0

    # High activity flag
    if "TotalVisits" in out.columns:
        med = out["TotalVisits"].median()
        out["is_high_activity"] = (out["TotalVisits"] > med).astype(int)
    elif "Total Visits" in out.columns:
        med = out["Total Visits"].median()
        out["is_high_activity"] = (out["Total Visits"] > med).astype(int)
    else:
        out["is_high_activity"] = 0

    # Last activity related to email
    if "Last Activity" in out.columns:
        out["last_activity_is_email"] = out["Last Activity"].astype(str).str.lower().str.contains("email", na=False).astype(int)
    else:
        out["last_activity_is_email"] = 0

    return out


def run_pipeline(
    input_path: Path = DATA_PATH,
    output_path: Path = OUTPUT_PATH,
) -> pd.DataFrame:
    """
    Run pipeline: load raw data -> feature engineering -> save.
    Returns the feature-enriched dataframe.
    """
    if not input_path.exists():
        raise FileNotFoundError(f"Raw data not found: {input_path}")
    df = pd.read_csv(input_path)
    df = build_features(df)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Feature engineering done. Saved to {output_path}")
    return df


if __name__ == "__main__":
    run_pipeline()
