"""
Lead Scoring - Streamlit app for Streamlit Cloud.
Chạy: streamlit run streamlit_app.py (từ thư mục Lead Scoring)
"""
import os
import sys
import json
import joblib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="Lead Scoring", page_icon="📊", layout="wide")
st.title("📊 Lead Scoring – Xác suất chuyển đổi")

@st.cache_resource
def load_model_and_meta():
    model_path = BASE_DIR / "model" / "lead_score_model.pkl"
    meta_path = BASE_DIR / "model" / "metadata.json"
    if not model_path.exists() or not meta_path.exists():
        return None, None
    artefact = joblib.load(model_path)
    with open(meta_path) as f:
        metadata = json.load(f)
    return artefact, metadata

artefact, metadata = load_model_and_meta()
if artefact is None:
    st.warning("Chưa có model. Chạy `python train_model.py` và đảm bảo có thư mục `model/` với lead_score_model.pkl và metadata.json.")
    st.stop()

model = artefact["model"]
label_encoders = artefact["label_encoders"]
num_cols = artefact["num_cols"]
cat_cols = artefact["cat_cols"]
all_cols = artefact["all_cols"]

# Form chỉ cần một số cột chính; cột khác dùng mặc định
KEY_NUM = ["TotalVisits", "Total Time Spent on Website", "Page Views Per Visit", "Asymmetrique Activity Score", "Asymmetrique Profile Score"]
KEY_CAT = [
    ("Lead Source", ["Google", "Organic Search", "Direct Traffic", "Referral Sites"]),
    ("Lead Origin", ["Landing Page Submission", "API", "Lead Add Form"]),
    ("What is your current occupation", ["Unemployed", "Working Professional", "Student"]),
    ("City", ["Mumbai", "Select", "Thane & Outskirts", "Other Cities"]),
    ("Lead Quality", ["High in Relevance", "Might be", "Not Sure", "Low in Relevance"]),
    ("Do Not Email", ["No", "Yes"]),
    ("Do Not Call", ["No", "Yes"]),
]

with st.form("lead_form"):
    st.subheader("Thông tin lead")
    raw = {}
    for col in num_cols:
        if col in KEY_NUM:
            raw[col] = st.number_input(col, min_value=0, value=5, key=f"n_{col}")
        else:
            raw[col] = 0.0
    for col, opts in KEY_CAT:
        if col in cat_cols:
            raw[col] = st.selectbox(col, options=["Unknown"] + opts, key=f"c_{col}")
    for col in cat_cols:
        if col not in raw:
            raw[col] = "Unknown"
    submitted = st.form_submit_button("Chấm điểm")

if submitted:
    row = {}
    for c in num_cols:
        row[c] = float(raw.get(c, 0))
    for c in cat_cols:
        v = str(raw.get(c, "Unknown")).strip()
        le = label_encoders.get(c)
        if le is not None and v in le.classes_:
            row[c] = int(le.transform([v])[0])
        else:
            row[c] = 0
    row_df = pd.DataFrame([row], columns=all_cols)
    proba = float(model.predict_proba(row_df.values)[0, 1])
    score = int(round(proba * 100))
    tier = "Hot" if score >= 70 else "Warm" if score >= 40 else "Cold"
    st.metric("Điểm", score)
    st.metric("Xác suất chuyển đổi", f"{proba*100:.1f}%")
    st.metric("Phân loại", tier)
    try:
        import shap
        base = model.calibrated_classifiers_[0].estimator if hasattr(model, "calibrated_classifiers_") else model
        ex = shap.TreeExplainer(base)
        sh = ex.shap_values(row_df.values)
        if isinstance(sh, list):
            sh = sh[1]
        shap_df = pd.DataFrame({"feature": all_cols, "SHAP": sh[0]}).sort_values("SHAP", key=abs, ascending=False)
        st.subheader("Giải thích (SHAP)")
        st.bar_chart(shap_df.set_index("feature")["SHAP"])
    except Exception as e:
        st.caption(f"SHAP: {e}")

st.caption("Train model: python train_model.py (cần data/Lead Scoring.csv)")
