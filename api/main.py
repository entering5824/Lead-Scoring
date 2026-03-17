"""
Lead Scoring API
================
FastAPI backend that serves predictions from the trained XGBoost model.

Endpoints:
  GET  /              – health check
  GET  /model/info    – model metadata & feature importances
  POST /predict       – single lead prediction
  POST /predict/batch – batch predictions
  GET  /leads/demo    – 20 demo leads with scores
"""

from __future__ import annotations

import json
import os
import re
import random
import string
import time
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .storage import LeadRecord, get_session, init_db, loads, dumps

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, "model", "lead_score_model.pkl")
META_PATH  = os.path.join(BASE_DIR, "model", "metadata.json")

# ─── Load artefacts ───────────────────────────────────────────────────────────
print("Loading model...", end=" ", flush=True)
artefact        = joblib.load(MODEL_PATH)
model           = artefact["model"]
label_encoders  = artefact["label_encoders"]
num_cols        = artefact["num_cols"]
cat_cols        = artefact["cat_cols"]
all_cols        = artefact["all_cols"]

with open(META_PATH) as f:
    metadata = json.load(f)
print("OK")

# ─── FastAPI app ─────────────────────────────────────────────────────────────
app = FastAPI(
    title="Lead Scoring API",
    description="Predict lead conversion probability using XGBoost",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def _startup():
    init_db()


# ─── Schemas ──────────────────────────────────────────────────────────────────
class LeadFeatures(BaseModel):
    """Input features for a single lead."""
    # Numeric
    TotalVisits:                    Optional[float] = Field(None, description="Total website visits")
    TotalTimeSpentOnWebsite:        Optional[float] = Field(None, alias="Total Time Spent on Website")
    PageViewsPerVisit:              Optional[float] = Field(None, alias="Page Views Per Visit")
    AsymmetriqueActivityScore:      Optional[float] = Field(None, alias="Asymmetrique Activity Score")
    AsymmetriqueProfileScore:       Optional[float] = Field(None, alias="Asymmetrique Profile Score")
    # Categorical
    LeadOrigin:                     Optional[str]   = Field(None, alias="Lead Origin")
    LeadSource:                     Optional[str]   = Field(None, alias="Lead Source")
    DoNotEmail:                     Optional[str]   = Field(None, alias="Do Not Email")
    DoNotCall:                      Optional[str]   = Field(None, alias="Do Not Call")
    LastActivity:                   Optional[str]   = Field(None, alias="Last Activity")
    Country:                        Optional[str]   = None
    Specialization:                 Optional[str]   = None
    Occupation:                     Optional[str]   = Field(None, alias="What is your current occupation")
    Search:                         Optional[str]   = None
    Magazine:                       Optional[str]   = None
    NewspaperArticle:               Optional[str]   = Field(None, alias="Newspaper Article")
    XEducationForums:               Optional[str]   = Field(None, alias="X Education Forums")
    Newspaper:                      Optional[str]   = None
    DigitalAdvertisement:           Optional[str]   = Field(None, alias="Digital Advertisement")
    ThroughRecommendations:         Optional[str]   = Field(None, alias="Through Recommendations")
    Tags:                           Optional[str]   = None
    LeadQuality:                    Optional[str]   = Field(None, alias="Lead Quality")
    LeadProfile:                    Optional[str]   = Field(None, alias="Lead Profile")
    City:                           Optional[str]   = None
    FreeCopyMasteringInterview:     Optional[str]   = Field(None, alias="A free copy of Mastering The Interview")
    LastNotableActivity:            Optional[str]   = Field(None, alias="Last Notable Activity")
    AsymmetriqueActivityIndex:      Optional[str]   = Field(None, alias="Asymmetrique Activity Index")
    AsymmetriqueProfileIndex:       Optional[str]   = Field(None, alias="Asymmetrique Profile Index")

    class Config:
        populate_by_name = True


class PredictionRequest(BaseModel):
    lead_name: Optional[str] = None
    features:  LeadFeatures


class PredictionResult(BaseModel):
    lead_name:          Optional[str]
    score:              int           # 0-100
    probability:        float         # 0-1
    label:              str           # "Converted" | "Not Converted"
    tier:               str           # Hot / Warm / Cold
    top_factors:        List[Dict]
    inference_ms:       float


class StoredLead(PredictionResult):
    id: int
    created_at: str
    features: Dict[str, Any]


class BatchRequest(BaseModel):
    leads: List[PredictionRequest]


# ─── Helper functions ─────────────────────────────────────────────────────────
ALIAS_MAP: Dict[str, str] = {
    "TotalVisits":                  "TotalVisits",
    "TotalTimeSpentOnWebsite":      "Total Time Spent on Website",
    "PageViewsPerVisit":            "Page Views Per Visit",
    "AsymmetriqueActivityScore":    "Asymmetrique Activity Score",
    "AsymmetriqueProfileScore":     "Asymmetrique Profile Score",
    "LeadOrigin":                   "Lead Origin",
    "LeadSource":                   "Lead Source",
    "DoNotEmail":                   "Do Not Email",
    "DoNotCall":                    "Do Not Call",
    "LastActivity":                 "Last Activity",
    "Country":                      "Country",
    "Specialization":               "Specialization",
    "Occupation":                   "What is your current occupation",
    "Search":                       "Search",
    "Magazine":                     "Magazine",
    "NewspaperArticle":             "Newspaper Article",
    "XEducationForums":             "X Education Forums",
    "Newspaper":                    "Newspaper",
    "DigitalAdvertisement":         "Digital Advertisement",
    "ThroughRecommendations":       "Through Recommendations",
    "Tags":                         "Tags",
    "LeadQuality":                  "Lead Quality",
    "LeadProfile":                  "Lead Profile",
    "City":                         "City",
    "FreeCopyMasteringInterview":   "A free copy of Mastering The Interview",
    "LastNotableActivity":          "Last Notable Activity",
    "AsymmetriqueActivityIndex":    "Asymmetrique Activity Index",
    "AsymmetriqueProfileIndex":     "Asymmetrique Profile Index",
}


def features_to_row(features: LeadFeatures) -> pd.DataFrame:
    raw = {}
    for field_name, col_name in ALIAS_MAP.items():
        val = getattr(features, field_name, None)
        raw[col_name] = val

    row = {}
    for col in num_cols:
        v = raw.get(col)
        row[col] = float(v) if v is not None else 0.0

    for col in cat_cols:
        v = raw.get(col)
        v = str(v).strip() if v is not None else "Unknown"
        le = label_encoders.get(col)
        if le is not None:
            if v in le.classes_:
                row[col] = int(le.transform([v])[0])
            else:
                row[col] = 0
        else:
            row[col] = 0

    return pd.DataFrame([row], columns=all_cols)


def score_to_tier(score: int) -> str:
    if score >= 70:  return "Hot"
    if score >= 40:  return "Warm"
    return "Cold"


def build_top_factors(row_df: pd.DataFrame, n: int = 5) -> List[Dict]:
    importances = metadata["feature_importance"]
    top = importances[:n]
    result = []
    for item in top:
        name = item["name"]
        imp  = item["importance"]
        raw_val = row_df[name].values[0] if name in row_df else None
        result.append({
            "feature":    name,
            "importance": round(imp, 4),
            "raw_value":  float(raw_val) if raw_val is not None else None,
        })
    return result


def make_prediction(req: PredictionRequest) -> PredictionResult:
    t0 = time.time()
    try:
        row_df = features_to_row(req.features)
        proba  = float(model.predict_proba(row_df.values)[0, 1])
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))

    score   = int(round(proba * 100))
    label   = "Converted" if proba >= 0.5 else "Not Converted"
    tier    = score_to_tier(score)
    factors = build_top_factors(row_df)
    ms      = round((time.time() - t0) * 1000, 2)

    return PredictionResult(
        lead_name    = req.lead_name,
        score        = score,
        probability  = round(proba, 4),
        label        = label,
        tier         = tier,
        top_factors  = factors,
        inference_ms = ms,
    )


# ─── Demo leads dataset ───────────────────────────────────────────────────────
NAMES = [
    "Anh Nguyen", "Minh Tran", "Lan Pham", "Duc Le", "Hoa Bui",
    "Tuan Hoang", "Mai Dang", "Phong Ngo", "Thu Vu", "Long Do",
    "Linh Cao", "Hieu Dinh", "Nga Ly", "Son Trinh", "Thao Nguyen",
    "Khanh Phan", "Dung Ha", "Yen Truong", "Huong Lam", "Bao Vo",
]

DEMO_LEADS_RAW = []
random.seed(2024)
for i, name in enumerate(NAMES):
    visits     = random.randint(0, 20)
    time_spent = random.randint(0, 2000)
    pv_per     = round(random.uniform(0, 10), 2)
    act_score  = random.randint(8, 20)
    prof_score = random.randint(8, 20)
    source     = random.choice(["Google", "Organic Search", "Direct Traffic", "Referral Sites"])
    origin     = random.choice(["Landing Page Submission", "API", "Lead Add Form"])
    occ        = random.choice(["Unemployed", "Working Professional", "Student"])
    city       = random.choice(["Mumbai", "Select", "Thane & Outskirts", "Other Cities"])
    quality    = random.choice(["High in Relevance", "Might be", "Not Sure", "Low in Relevance"])

    DEMO_LEADS_RAW.append(PredictionRequest(
        lead_name=name,
        features=LeadFeatures(
            TotalVisits                 = visits,
            TotalTimeSpentOnWebsite     = time_spent,
            PageViewsPerVisit           = pv_per,
            AsymmetriqueActivityScore   = act_score,
            AsymmetriqueProfileScore    = prof_score,
            LeadSource                  = source,
            LeadOrigin                  = origin,
            Occupation                  = occ,
            City                        = city,
            LeadQuality                 = quality,
            DoNotEmail                  = "No",
            DoNotCall                   = "No",
        )
    ))


# ─── Routes ───────────────────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
def root():
    return {
        "status":  "ok",
        "service": "Lead Scoring API",
        "version": "1.0.0",
        "model":   metadata["model_type"],
    }


@app.get("/model/info", tags=["Model"])
def model_info():
    return metadata


@app.post("/predict", response_model=PredictionResult, tags=["Predict"])
def predict(req: PredictionRequest):
    return make_prediction(req)


@app.post("/predict/batch", response_model=List[PredictionResult], tags=["Predict"])
def predict_batch(req: BatchRequest):
    if len(req.leads) > 200:
        raise HTTPException(status_code=400, detail="Batch size must be ≤ 200")
    return [make_prediction(lead) for lead in req.leads]


@app.get("/leads/demo", response_model=List[PredictionResult], tags=["Demo"])
def demo_leads():
    return [make_prediction(lead) for lead in DEMO_LEADS_RAW]


@app.get("/leads/ranked", response_model=List[PredictionResult], tags=["Predict"])
def ranked_leads(k: int = 50):
    """Return top-K leads to contact today, ranked by conversion probability."""
    results = [make_prediction(lead) for lead in DEMO_LEADS_RAW]
    results.sort(key=lambda r: r.probability, reverse=True)
    return results[:k]


@app.post("/leads", response_model=StoredLead, tags=["Leads"])
def create_lead(req: PredictionRequest):
    """
    Persist a real lead submission + its prediction result.
    This is the "product" piece that records real user data.
    """
    result = make_prediction(req)
    with get_session() as session:
        rec = LeadRecord(
            lead_name=req.lead_name,
            features_json=dumps(req.features.model_dump(by_alias=True)),
            result_json=dumps(result.model_dump()),
        )
        session.add(rec)
        session.commit()
        session.refresh(rec)

        return StoredLead(
            id=rec.id,
            created_at=rec.created_at.isoformat(),
            features=loads(rec.features_json),
            **loads(rec.result_json),
        )


@app.get("/leads", response_model=List[StoredLead], tags=["Leads"])
def list_leads(limit: int = 50):
    if limit < 1 or limit > 200:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 200")
    with get_session() as session:
        rows = (
            session.query(LeadRecord)
            .order_by(LeadRecord.id.desc())
            .limit(limit)
            .all()
        )
        return [
            StoredLead(
                id=r.id,
                created_at=r.created_at.isoformat(),
                features=loads(r.features_json),
                **loads(r.result_json),
            )
            for r in rows
        ]


@app.get("/leads/{lead_id}", response_model=StoredLead, tags=["Leads"])
def get_lead(lead_id: int):
    with get_session() as session:
        r = session.get(LeadRecord, lead_id)
        if not r:
            raise HTTPException(status_code=404, detail="Lead not found")
        return StoredLead(
            id=r.id,
            created_at=r.created_at.isoformat(),
            features=loads(r.features_json),
            **loads(r.result_json),
        )


def _get_base_model():
    """Return base XGBoost for SHAP (unwrap CalibratedClassifierCV if needed)."""
    m = model
    if hasattr(m, "calibrated_classifiers_") and m.calibrated_classifiers_:
        m = m.calibrated_classifiers_[0].estimator
    return m


@app.post("/explain", tags=["Explain"])
def explain_lead(req: PredictionRequest):
    """Why this lead is hot: SHAP values per feature."""
    try:
        import shap
        row_df = features_to_row(req.features)
        base_model = _get_base_model()
        explainer = shap.TreeExplainer(base_model)
        sh = explainer.shap_values(row_df.values)
        if isinstance(sh, list):
            sh = sh[1]
        shap_vals = sh[0].tolist()
        return {
            "lead_name": req.lead_name,
            "features": all_cols,
            "shap_values": [round(float(x), 6) for x in shap_vals],
            "feature_contributions": [{"feature": n, "shap": round(float(v), 4)} for n, v in zip(all_cols, shap_vals)],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/explain/demo/{index}", tags=["Explain"])
def explain_demo_lead(index: int):
    """SHAP explanation for demo lead by index (0..len(DEMO_LEADS_RAW)-1)."""
    if index < 0 or index >= len(DEMO_LEADS_RAW):
        raise HTTPException(status_code=404, detail="Invalid demo index")
    req = DEMO_LEADS_RAW[index]
    try:
        import shap
        row_df = features_to_row(req.features)
        base_model = _get_base_model()
        explainer = shap.TreeExplainer(base_model)
        sh = explainer.shap_values(row_df.values)
        if isinstance(sh, list):
            sh = sh[1]
        shap_vals = sh[0].tolist()
        return {
            "lead_name": req.lead_name,
            "features": all_cols,
            "shap_values": [round(float(x), 6) for x in shap_vals],
            "feature_contributions": [{"feature": n, "shap": round(float(v), 4)} for n, v in zip(all_cols, shap_vals)],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
