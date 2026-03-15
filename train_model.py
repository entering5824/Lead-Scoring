"""
Lead Scoring Model Training Script
===================================
Trains an XGBoost model on the Kaggle 'Lead Scoring' dataset.
Outputs: model/lead_score_model.pkl + model/metadata.json
"""

import os
import json
import warnings
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import (
    classification_report, roc_auc_score, accuracy_score,
    confusion_matrix, f1_score
)
from sklearn.ensemble import RandomForestClassifier
from sklearn.calibration import CalibratedClassifierCV
from xgboost import XGBClassifier
import joblib

warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────
#  Paths
# ─────────────────────────────────────────────
DATA_PATH        = os.path.join("data", "Lead Scoring.csv")
FEATURES_CSV     = os.path.join("data", "leads_features.csv")
MODEL_DIR        = "model"
MODEL_PATH       = os.path.join(MODEL_DIR, "lead_score_model.pkl")
META_PATH        = os.path.join(MODEL_DIR, "metadata.json")

os.makedirs(MODEL_DIR, exist_ok=True)

# ─────────────────────────────────────────────
#  1. Load data (use feature-engineered CSV if present)
# ─────────────────────────────────────────────
print("📥  Loading dataset …")
if os.path.exists(FEATURES_CSV):
    df = pd.read_csv(FEATURES_CSV)
    print(f"    Using feature-engineered data: {FEATURES_CSV}")
else:
    df = pd.read_csv(DATA_PATH)
print(f"    Shape: {df.shape}")
print(f"    Target distribution:\n{df['Converted'].value_counts()}\n")

# ─────────────────────────────────────────────
#  2. Select features
# ─────────────────────────────────────────────
TARGET = "Converted"

# Numeric features
NUM_COLS = [
    "TotalVisits",
    "Total Time Spent on Website",
    "Page Views Per Visit",
    "Asymmetrique Activity Score",
    "Asymmetrique Profile Score",
]

# Categorical features
CAT_COLS = [
    "Lead Origin",
    "Lead Source",
    "Do Not Email",
    "Do Not Call",
    "Last Activity",
    "Country",
    "Specialization",
    "What is your current occupation",
    "Search",
    "Magazine",
    "Newspaper Article",
    "X Education Forums",
    "Newspaper",
    "Digital Advertisement",
    "Through Recommendations",
    "Tags",
    "Lead Quality",
    "Lead Profile",
    "City",
    "A free copy of Mastering The Interview",
    "Last Notable Activity",
    "Asymmetrique Activity Index",
    "Asymmetrique Profile Index",
]

# Optional engineered numeric features (from features/feature_engineering.py)
EXTRA_NUM = [c for c in ["lead_engagement_score", "is_high_activity", "last_activity_is_email"] if c in df.columns]
NUM_COLS = NUM_COLS + EXTRA_NUM

ALL_COLS = NUM_COLS + CAT_COLS

# Keep only existing columns
NUM_COLS = [c for c in NUM_COLS if c in df.columns]
CAT_COLS = [c for c in CAT_COLS if c in df.columns]
ALL_COLS = NUM_COLS + CAT_COLS

df_model = df[ALL_COLS + [TARGET]].copy()

# ─────────────────────────────────────────────
#  3. Preprocessing
# ─────────────────────────────────────────────
print("🔧  Preprocessing …")

# Fill missing
for col in NUM_COLS:
    df_model[col] = df_model[col].fillna(df_model[col].median())

for col in CAT_COLS:
    df_model[col] = df_model[col].fillna("Unknown").str.strip()

# Encode categoricals
label_encoders = {}
for col in CAT_COLS:
    le = LabelEncoder()
    df_model[col] = le.fit_transform(df_model[col].astype(str))
    label_encoders[col] = le

X = df_model[ALL_COLS].values
y = df_model[TARGET].values

print(f"    Features: {X.shape[1]}")
print(f"    Positive rate: {y.mean():.2%}\n")

# ─────────────────────────────────────────────
#  4. Train / test split
# ─────────────────────────────────────────────
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# ─────────────────────────────────────────────
#  5. Baseline – Random Forest
# ─────────────────────────────────────────────
print("🌲  Training Random Forest baseline …")
rf = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
rf.fit(X_train, y_train)
rf_auc = roc_auc_score(y_test, rf.predict_proba(X_test)[:, 1])
rf_acc = accuracy_score(y_test, rf.predict(X_test))
print(f"    RF  AUC={rf_auc:.4f}  ACC={rf_acc:.4f}\n")

# ─────────────────────────────────────────────
#  6. Main model – XGBoost
# ─────────────────────────────────────────────
print("🚀  Training XGBoost …")

scale_pos = (y_train == 0).sum() / (y_train == 1).sum()

xgb = XGBClassifier(
    n_estimators=400,
    max_depth=6,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    scale_pos_weight=scale_pos,
    eval_metric="auc",
    random_state=42,
    n_jobs=-1,
    verbosity=0,
)
xgb.fit(
    X_train, y_train,
    eval_set=[(X_test, y_test)],
    verbose=False,
)

# Probability calibration (Platt scaling) for better conversion probability estimates
print("📐  Calibrating probabilities (Platt scaling) …")
calibrated = CalibratedClassifierCV(xgb, method="sigmoid", cv=3)
calibrated.fit(X_train, y_train)
xgb = calibrated  # use calibrated model for save and metrics

y_pred_proba = xgb.predict_proba(X_test)[:, 1]
y_pred       = (y_pred_proba >= 0.5).astype(int)

xgb_auc = roc_auc_score(y_test, y_pred_proba)
xgb_acc = accuracy_score(y_test, y_pred)
xgb_f1  = f1_score(y_test, y_pred)
cm       = confusion_matrix(y_test, y_pred)

print(f"    XGB AUC={xgb_auc:.4f}  ACC={xgb_acc:.4f}  F1={xgb_f1:.4f}")
print(f"\n    Confusion Matrix:\n{cm}")
print(f"\n{classification_report(y_test, y_pred, target_names=['Not Converted','Converted'])}")

# ─────────────────────────────────────────────
#  7. Cross-validation
# ─────────────────────────────────────────────
print("📊  5-fold cross-validation …")
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
cv_scores = cross_val_score(xgb, X, y, cv=cv, scoring="roc_auc", n_jobs=-1)
print(f"    CV AUC: {cv_scores.mean():.4f} ± {cv_scores.std():.4f}\n")

# ─────────────────────────────────────────────
#  8. Feature importances
# ─────────────────────────────────────────────
importances = xgb.feature_importances_
feat_imp = sorted(
    zip(ALL_COLS, importances.tolist()),
    key=lambda x: x[1], reverse=True
)
print("🏆  Top 10 features:")
for name, imp in feat_imp[:10]:
    bar = "█" * int(imp * 200)
    print(f"    {name:<45s} {imp:.4f}  {bar}")

# ─────────────────────────────────────────────
#  9. Save artefacts
# ─────────────────────────────────────────────
print("\n💾  Saving model …")
artefact = {
    "model":          xgb,
    "label_encoders": label_encoders,
    "num_cols":       NUM_COLS,
    "cat_cols":       CAT_COLS,
    "all_cols":       ALL_COLS,
    "calibrated":     True,
}
joblib.dump(artefact, MODEL_PATH)

metadata = {
    "model_type":       "XGBoost",
    "n_features":       len(ALL_COLS),
    "feature_names":    ALL_COLS,
    "num_features":     NUM_COLS,
    "cat_features":     CAT_COLS,
    "feature_importance": [{"name": n, "importance": round(float(i), 6)} for n, i in feat_imp],
    "metrics": {
        "auc":          round(float(xgb_auc), 4),
        "accuracy":     round(float(xgb_acc), 4),
        "f1":           round(float(xgb_f1), 4),
        "cv_auc_mean":  round(float(cv_scores.mean()), 4),
        "cv_auc_std":   round(float(cv_scores.std()),  4),
        "baseline_rf_auc": round(float(rf_auc), 4),
    },
    "confusion_matrix": cm.tolist(),
    "train_samples":    int(len(X_train)),
    "test_samples":     int(len(X_test)),
    "positive_rate":    round(float(y.mean()), 4),
}
with open(META_PATH, "w") as f:
    json.dump(metadata, f, indent=2)

print(f"    ✅  Model  → {MODEL_PATH}")
print(f"    ✅  Meta   → {META_PATH}")
print("\n🎉  Training complete!")
