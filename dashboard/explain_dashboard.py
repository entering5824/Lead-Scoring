"""
Explainability dashboard: Why this lead is hot? SHAP values.
Run from Lead Scoring root: streamlit run dashboard/explain_dashboard.py
"""

import os
import sys
import requests
import streamlit as st

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API_URL = os.getenv("LEAD_SCORING_API", "http://localhost:8000")

st.set_page_config(page_title="Lead Explainability", layout="wide")
st.title("Why is this lead hot? SHAP explainability")

# Use demo leads from API
@st.cache_data(ttl=60)
def get_demo_leads():
    try:
        r = requests.get(f"{API_URL}/leads/demo", timeout=5)
        if r.ok:
            return r.json()
    except Exception:
        pass
    return []

demo = get_demo_leads()
if not demo:
    st.warning("Start the Lead Scoring API (uvicorn api.main:app) and set LEAD_SCORING_API if needed.")
    st.stop()

options = [f"{d.get('lead_name', 'Lead')} (score={d.get('score', 0)}, {d.get('tier', '')})" for d in demo]
idx = st.selectbox("Select a lead", range(len(options)), format_func=lambda i: options[i])
lead = demo[idx]

if st.button("Get SHAP explanation"):
    try:
        r = requests.get(f"{API_URL}/explain/demo/{idx}", timeout=10)
        if r.ok:
            data = r.json()
            st.subheader(f"SHAP values — {data.get('lead_name', 'Lead')}")
            contribs = sorted(data.get("feature_contributions", []), key=lambda x: abs(x["shap"]), reverse=True)
            for c in contribs[:15]:
                st.write(f"**{c['feature']}**: {c['shap']:+.4f}")
        else:
            st.error(r.text)
    except Exception as e:
        st.error(str(e))

st.subheader("Top factors (from prediction)")
for f in lead.get("top_factors", []):
    st.write(f"**{f.get('feature')}** — importance: {f.get('importance')}, value: {f.get('raw_value')}")
