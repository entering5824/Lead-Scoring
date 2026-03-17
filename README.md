# Lead Scoring

XGBoost lead conversion prediction with a FastAPI backend + two Vue apps:
- `collector/`: user app to submit leads and **record real data** (saved to `data/leads.db`)
- `frontend/`: analyst app to **analyze/predict** (no recording)

## Quickstart (Windows)

```bash
pip install -r requirements.txt
cd frontend && npm install
cd ../collector && npm install
```

Run everything:

```bash
start.bat
```

- **API**: `http://localhost:8000` (docs: `http://localhost:8000/docs`)
- **Analyst app**: `http://localhost:5173`
- **Collector app**: `http://localhost:5174`

## Key API endpoints

- **GET** `/` health
- **GET** `/model/info` model metadata + feature importance
- **POST** `/predict` predict (single)
- **POST** `/predict/batch` predict (batch)
- **POST** `/leads` create + store lead (predict + persist)
- **GET** `/leads?limit=50` list stored leads
- **GET** `/leads/{id}` get stored lead

## Training

```bash
python train_model.py
```

Artifacts:
- `model/lead_score_model.pkl`
- `model/metadata.json`
