# Lead Scoring

**Lead conversion probability prediction** — XGBoost model trained on Lead Scoring dataset; FastAPI backend (single and batch predict, model info, demo leads) and Vue 3 + Vite frontend. Full-stack demo for sales/Marketing use.

---

## Problem Statement

- **Real-world problem**: Sales and marketing teams need to prioritize leads by likelihood to convert. A scored list (probability or rank) improves outreach efficiency and conversion rates.
- **Why it matters**: Demonstrates end-to-end ML product: train (sklearn + XGBoost), save artifacts (model + metadata), serve via API, and consume from a modern frontend (Vue 3).
- **Constraints**: Data from Lead Scoring CSV (e.g. Kaggle); target = Converted; numeric and categorical features; users are analysts (API/frontend) and systems (batch API).

---

## System Architecture

```
data/Lead Scoring.csv → train_model.py (preprocess, LabelEncoder, StandardScaler, XGBoost) → model/lead_score_model.pkl, metadata.json
User → Vue 3 frontend (Vite) → FastAPI (api/main.py) → load model + encoders → POST /predict, /predict/batch
       → GET /model/info, /leads/demo
```

- **FastAPI**: CORS enabled; GET / (health), GET /model/info (metadata, feature importances), POST /predict (single), POST /predict/batch, GET /leads/demo (20 demo leads with scores).
- **Frontend**: Vue 3, Vite; calls API (see frontend/src/api.js); build with npm run build.
- **No DB**: Model and metadata on disk; demo leads from API logic.

---

## Key Features

### AI Features

- **Model training**: XGBoost on Lead Scoring dataset; numeric + categorical features; LabelEncoder for categories; StandardScaler; train/test split; outputs model/lead_score_model.pkl and model/metadata.json (metrics, feature importances).
- **Inference**: Single and batch prediction; probability (and optional label) returned.
- **Evaluation**: classification_report, roc_auc_score, accuracy, f1_score, confusion_matrix in train_model.py; metadata.json stores metrics.
- **Model info API**: Feature importances and metadata via GET /model/info.

### Application Features

- **API**: Health, model info, single/batch predict, demo leads.
- **Dashboard**: Vue 3 frontend for submitting leads and viewing scores (see frontend/).
- **CLI**: train_model.py for one-off or periodic retraining.

### Engineering Features

- **Layout**: api/, frontend/, model/, data/; start.bat to run backend and frontend (or run separately).
- **Config**: Paths in train_model.py and api/main.py; CORS allow_origins in API.
- **Reproducibility**: Random state in training; metadata for feature list and encoders.

---

## Model & Methodology

- **Algorithm**: XGBClassifier (XGBoost); Lead Scoring dataset target = Converted.
- **Features**: Numeric (e.g. TotalVisits, …) and categorical (encoded via LabelEncoder); see train_model.py for full list.
- **Evaluation metrics**: Accuracy, F1, ROC-AUC, classification report, confusion matrix; written to metadata.json.

---

## Results

- **Metrics**: Stored in model/metadata.json after training (accuracy, F1, AUC, etc.). Run train_model.py and open metadata.json for values.
- **Latency**: Per-request prediction is fast; batch depends on size.

---

## Project Structure

```
Lead Scoring/
├── api/                 # FastAPI app (main.py)
├── frontend/            # Vue 3 + Vite (src/, public/, api.js)
├── model/               # lead_score_model.pkl, metadata.json (after train)
├── data/                # Lead Scoring.csv, bank datasets
├── train_model.py       # Training script
├── start.bat            # Run backend + frontend (Windows)
└── README.md
```

---

## Installation

### Backend

```bash
pip install -r requirements.txt
```

(Ensure FastAPI, uvicorn, joblib, pandas, numpy, pydantic, scikit-learn, xgboost are in requirements or install manually.)

Place Lead Scoring.csv in data/ (or update path in train_model.py).

### Frontend

```bash
cd frontend && npm install
```

---

## Usage

### Training

```bash
python train_model.py
```

Produces model/lead_score_model.pkl and model/metadata.json.

### API

```bash
uvicorn api.main:app --reload --port 8000
# or run via start.bat
```

- GET / — health  
- GET /model/info — metadata and feature importances  
- POST /predict — single lead  
- POST /predict/batch — batch  
- GET /leads/demo — 20 demo leads with scores  

### Frontend

```bash
cd frontend && npm run dev
```

Configure API base URL in frontend (e.g. api.js or env) to point to FastAPI.

---

## Demo

*(Add screenshot of Vue app with lead form and score result, or API /docs.)*

---

## Deployment

- **Docker**: Multi-stage or two containers (API + frontend static); mount model/ and data/ for API.
- **VPS**: Run uvicorn in production; serve frontend dist/ via nginx or same host.

---

## Future Improvements

- Auth and rate limiting for API.
- Model versioning and A/B deployment.
- Retraining pipeline (cron or trigger) and metrics dashboard.
- Caching for repeated batch inputs.
