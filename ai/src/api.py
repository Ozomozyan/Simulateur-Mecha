"""
MSPR 2 MECHA - API de prédiction IA

Objectif
--------
Cette API expose le meilleur modèle entraîné pour le cas d'usage de maintenance
prédictive MECHA.

Elle permet à une application, un dashboard ou un autre service d'envoyer des
données machine et de recevoir :

- un score de risque ;
- un niveau de risque métier ;
- une prédiction failure_next_24h ;
- les facteurs principaux qui expliquent le risque ;
- une recommandation simple pour les équipes maintenance / production.

Prérequis
---------
Avant de lancer l'API, exécuter :

python ai/src/generate_ai_dataset.py
python ai/src/prepare_dataset.py
python ai/src/train_models.py

Lancement
---------
Depuis la racine du projet :

python -m uvicorn ai.src.api:app --host 0.0.0.0 --port 8001 --reload

Documentation Swagger
---------------------
http://localhost:8001/docs
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Chemins projet
# ---------------------------------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parents[2]

MODELS_DIR = ROOT_DIR / "ai" / "models"
DATA_PROCESSED_DIR = ROOT_DIR / "ai" / "data" / "processed"

FEATURE_COLUMNS_PATH = DATA_PROCESSED_DIR / "feature_columns.json"
MODEL_REPORT_PATH = MODELS_DIR / "model_report.json"
BEST_MODEL_PATH = MODELS_DIR / "best_model.joblib"
GRADIENT_BOOSTING_MODEL_PATH = MODELS_DIR / "gradient_boosting_model.joblib"
RANDOM_FOREST_MODEL_PATH = MODELS_DIR / "random_forest_model.joblib"
ISOLATION_FOREST_MODEL_PATH = MODELS_DIR / "isolation_forest_model.joblib"
FEATURE_IMPORTANCE_PATH = MODELS_DIR / "feature_importance_best_model.csv"


# ---------------------------------------------------------------------------
# Configuration métier
# ---------------------------------------------------------------------------

MODEL_VERSION = "v1"
TARGET_COLUMN = "failure_next_24h"

NUMERIC_FEATURE_DEFAULTS = {
    "temperature_c": 36.0,
    "vibration_rms": 0.16,
    "power_kw": 6.0,
    "cycle_time_s": 52.0,
    "good_count": 15,
    "scrap_count": 0,
    "scrap_rate": 0.0,
    "days_since_maintenance": 30,
    "temperature_c_rolling_1h": 36.0,
    "temperature_c_rolling_6h": 36.0,
    "vibration_rms_rolling_1h": 0.16,
    "vibration_rms_rolling_6h": 0.16,
    "power_kw_rolling_1h": 6.0,
    "power_kw_rolling_6h": 6.0,
    "cycle_time_s_rolling_1h": 52.0,
    "cycle_time_s_rolling_6h": 52.0,
    "downtime_last_24h_min": 0.0,
    "hour": 12,
    "day_of_week": 0,
    "is_cnc": 1,
    "is_running": 1,
    "high_temperature_flag": 0,
    "high_vibration_flag": 0,
    "high_power_flag": 0,
    "old_maintenance_flag": 0,
    "cycle_drift_flag": 0,
    "sensor_anomaly_count": 0,
}

CATEGORICAL_FEATURES = [
    "plant_code",
    "line_code",
    "machine_code",
    "machine_type",
    "state",
    "shift",
]

WARNING_THRESHOLD = 0.50
CRITICAL_THRESHOLD = 0.80


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------

class MachinePredictionRequest(BaseModel):
    """
    Requête de prédiction pour une machine.

    Les champs principaux sont les mesures actuelles de la machine.
    Les moyennes glissantes sont optionnelles : si elles ne sont pas fournies,
    l'API utilise les valeurs instantanées comme approximation.
    """

    plant_code: str = Field(default="PLANT_ES_ZAZ")
    line_code: str = Field(default="LINE_ES_B_PM")
    machine_code: str = Field(default="CNC-02")
    machine_type: str = Field(default="CNC")
    state: str = Field(default="RUN")
    shift: str = Field(default="afternoon")

    temperature_c: float = Field(default=39.5, ge=0, le=120)
    vibration_rms: float = Field(default=0.31, ge=0, le=2)
    power_kw: float = Field(default=7.8, ge=0, le=50)
    cycle_time_s: float = Field(default=63.0, ge=0, le=300)

    good_count: int = Field(default=14, ge=0)
    scrap_count: int = Field(default=1, ge=0)
    scrap_rate: Optional[float] = Field(default=None, ge=0, le=1)

    days_since_maintenance: int = Field(default=75, ge=0)
    downtime_last_24h_min: float = Field(default=35.0, ge=0)

    hour: int = Field(default=15, ge=0, le=23)
    day_of_week: int = Field(default=2, ge=0, le=6)

    temperature_c_rolling_1h: Optional[float] = None
    temperature_c_rolling_6h: Optional[float] = None
    vibration_rms_rolling_1h: Optional[float] = None
    vibration_rms_rolling_6h: Optional[float] = None
    power_kw_rolling_1h: Optional[float] = None
    power_kw_rolling_6h: Optional[float] = None
    cycle_time_s_rolling_1h: Optional[float] = None
    cycle_time_s_rolling_6h: Optional[float] = None

    class Config:
        json_schema_extra = {
            "example": {
                "plant_code": "PLANT_ES_ZAZ",
                "line_code": "LINE_ES_B_PM",
                "machine_code": "CNC-02",
                "machine_type": "CNC",
                "state": "RUN",
                "shift": "afternoon",
                "temperature_c": 39.5,
                "vibration_rms": 0.31,
                "power_kw": 7.8,
                "cycle_time_s": 63.0,
                "good_count": 14,
                "scrap_count": 1,
                "days_since_maintenance": 75,
                "downtime_last_24h_min": 35.0,
                "hour": 15,
                "day_of_week": 2
            }
        }


class PredictionResponse(BaseModel):
    plant_code: str
    line_code: str
    machine_code: str
    model_name: str
    model_version: str
    risk_score: float
    risk_level: str
    failure_next_24h: bool
    main_factors: List[str]
    recommendation: str


class BatchPredictionRequest(BaseModel):
    machines: List[MachinePredictionRequest]


class BatchPredictionResponse(BaseModel):
    predictions: List[PredictionResponse]


# ---------------------------------------------------------------------------
# Chargement des artefacts IA
# ---------------------------------------------------------------------------

class ModelStore:
    """Contient le modèle, les features et les rapports chargés au démarrage."""

    def __init__(self) -> None:
        self.feature_columns: List[str] = []
        self.model = None
        self.model_name = "not_loaded"
        self.model_report: Dict[str, object] = {}
        self.feature_importance: pd.DataFrame = pd.DataFrame(columns=["feature", "importance"])
        self.loaded = False
        self.load_error: Optional[str] = None

    def load(self) -> None:
        """Charge les artefacts générés par l'entraînement."""
        try:
            self.feature_columns = load_feature_columns(FEATURE_COLUMNS_PATH)
            self.model_report = load_json_if_exists(MODEL_REPORT_PATH)
            self.model, self.model_name = load_best_available_model()
            self.feature_importance = load_feature_importance(FEATURE_IMPORTANCE_PATH)

            self.loaded = True
            self.load_error = None

        except Exception as error:
            self.loaded = False
            self.load_error = str(error)


def load_feature_columns(path: Path) -> List[str]:
    if not path.exists():
        raise FileNotFoundError(
            f"Feature list introuvable : {path}. "
            "Exécute d'abord python ai/src/prepare_dataset.py."
        )

    with path.open("r", encoding="utf-8") as file:
        feature_columns = json.load(file)

    if not isinstance(feature_columns, list) or not feature_columns:
        raise ValueError("feature_columns.json doit contenir une liste non vide.")

    return feature_columns


def load_json_if_exists(path: Path) -> Dict[str, object]:
    if not path.exists():
        return {}

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_best_available_model():
    """
    Charge le meilleur modèle disponible.

    Ordre :
    1. best_model.joblib ;
    2. gradient_boosting_model.joblib ;
    3. random_forest_model.joblib ;
    4. isolation_forest_model.joblib.

    Si aucun modèle n'est disponible, l'API utilisera uniquement la baseline métier.
    """
    candidate_models = [
        (BEST_MODEL_PATH, "best_model"),
        (GRADIENT_BOOSTING_MODEL_PATH, "gradient_boosting"),
        (RANDOM_FOREST_MODEL_PATH, "random_forest"),
        (ISOLATION_FOREST_MODEL_PATH, "isolation_forest"),
    ]

    for path, name in candidate_models:
        if path.exists():
            return joblib.load(path), name

    return None, "business_rules_baseline"


def load_feature_importance(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=["feature", "importance"])

    df = pd.read_csv(path)

    if "feature" not in df.columns or "importance" not in df.columns:
        return pd.DataFrame(columns=["feature", "importance"])

    return df.sort_values("importance", ascending=False).reset_index(drop=True)


model_store = ModelStore()


# ---------------------------------------------------------------------------
# Transformation requête API -> features modèle
# ---------------------------------------------------------------------------

def infer_shift_from_hour(hour: int) -> str:
    if 6 <= hour < 14:
        return "morning"
    if 14 <= hour < 22:
        return "afternoon"
    return "night"


def compute_scrap_rate(good_count: int, scrap_count: int, provided_scrap_rate: Optional[float]) -> float:
    if provided_scrap_rate is not None:
        return float(provided_scrap_rate)

    total = good_count + scrap_count
    if total <= 0:
        return 0.0

    return round(scrap_count / total, 4)


def build_numeric_values(request: MachinePredictionRequest) -> Dict[str, float]:
    """
    Construit les variables numériques nécessaires au modèle.

    Si certaines moyennes glissantes ne sont pas fournies, on utilise une approximation
    à partir de la valeur instantanée.
    """
    scrap_rate = compute_scrap_rate(
        good_count=request.good_count,
        scrap_count=request.scrap_count,
        provided_scrap_rate=request.scrap_rate,
    )

    temperature_1h = request.temperature_c_rolling_1h or request.temperature_c
    temperature_6h = request.temperature_c_rolling_6h or request.temperature_c

    vibration_1h = request.vibration_rms_rolling_1h or request.vibration_rms
    vibration_6h = request.vibration_rms_rolling_6h or request.vibration_rms

    power_1h = request.power_kw_rolling_1h or request.power_kw
    power_6h = request.power_kw_rolling_6h or request.power_kw

    cycle_1h = request.cycle_time_s_rolling_1h or request.cycle_time_s
    cycle_6h = request.cycle_time_s_rolling_6h or request.cycle_time_s

    high_temperature_flag = int(request.temperature_c >= 40)
    high_vibration_flag = int(request.vibration_rms >= 0.25)
    high_power_flag = int(request.power_kw >= 7.2)
    old_maintenance_flag = int(request.days_since_maintenance >= 60)

    if cycle_6h > 0:
        cycle_drift_flag = int(cycle_1h >= cycle_6h * 1.08)
    else:
        cycle_drift_flag = 0

    is_cnc = int(request.machine_type.upper() == "CNC")
    is_running = int(request.state.upper() == "RUN")

    sensor_anomaly_count = (
        high_temperature_flag
        + high_vibration_flag
        + high_power_flag
        + old_maintenance_flag
        + cycle_drift_flag
    )

    return {
        "temperature_c": request.temperature_c,
        "vibration_rms": request.vibration_rms,
        "power_kw": request.power_kw,
        "cycle_time_s": request.cycle_time_s,
        "good_count": request.good_count,
        "scrap_count": request.scrap_count,
        "scrap_rate": scrap_rate,
        "days_since_maintenance": request.days_since_maintenance,
        "temperature_c_rolling_1h": temperature_1h,
        "temperature_c_rolling_6h": temperature_6h,
        "vibration_rms_rolling_1h": vibration_1h,
        "vibration_rms_rolling_6h": vibration_6h,
        "power_kw_rolling_1h": power_1h,
        "power_kw_rolling_6h": power_6h,
        "cycle_time_s_rolling_1h": cycle_1h,
        "cycle_time_s_rolling_6h": cycle_6h,
        "downtime_last_24h_min": request.downtime_last_24h_min,
        "hour": request.hour,
        "day_of_week": request.day_of_week,
        "is_cnc": is_cnc,
        "is_running": is_running,
        "high_temperature_flag": high_temperature_flag,
        "high_vibration_flag": high_vibration_flag,
        "high_power_flag": high_power_flag,
        "old_maintenance_flag": old_maintenance_flag,
        "cycle_drift_flag": cycle_drift_flag,
        "sensor_anomaly_count": sensor_anomaly_count,
    }


def build_feature_row(request: MachinePredictionRequest, feature_columns: List[str]) -> pd.DataFrame:
    """
    Transforme la requête API en DataFrame avec exactement les colonnes attendues
    par le modèle.
    """
    row = {feature: 0 for feature in feature_columns}

    numeric_values = build_numeric_values(request)

    for feature, value in numeric_values.items():
        if feature in row:
            row[feature] = value

    categorical_values = {
        "plant_code": request.plant_code,
        "line_code": request.line_code,
        "machine_code": request.machine_code,
        "machine_type": request.machine_type,
        "state": request.state,
        "shift": request.shift or infer_shift_from_hour(request.hour),
    }

    for category_name, category_value in categorical_values.items():
        encoded_column = f"{category_name}_{category_value}"

        if encoded_column in row:
            row[encoded_column] = 1

    dataframe = pd.DataFrame([row], columns=feature_columns)
    dataframe = dataframe.replace([np.inf, -np.inf], np.nan).fillna(0)

    return dataframe


# ---------------------------------------------------------------------------
# Prédiction
# ---------------------------------------------------------------------------

def baseline_rule_score(request: MachinePredictionRequest) -> float:
    values = build_numeric_values(request)

    score = (
        0.22 * values["high_temperature_flag"]
        + 0.25 * values["high_vibration_flag"]
        + 0.20 * values["high_power_flag"]
        + 0.15 * values["old_maintenance_flag"]
        + 0.10 * values["cycle_drift_flag"]
        + 0.05 * int(values["sensor_anomaly_count"] >= 2)
        + 0.03 * int(values["downtime_last_24h_min"] >= 20)
    )

    return round(float(min(max(score, 0.0), 1.0)), 4)


def predict_risk_score(model, feature_row: pd.DataFrame, request: MachinePredictionRequest) -> Tuple[float, bool]:
    """
    Calcule le score de risque.

    Si le modèle supervisé propose predict_proba, on utilise la probabilité de classe 1.
    Si c'est un Isolation Forest, on transforme le score d'anomalie.
    Si aucun modèle n'est disponible, on utilise la baseline métier.
    """
    if model is None:
        score = baseline_rule_score(request)
        return score, score >= WARNING_THRESHOLD

    if hasattr(model, "predict_proba"):
        probability = model.predict_proba(feature_row)[0]

        if len(probability) >= 2:
            score = round(float(probability[1]), 4)
            prediction = bool(score >= WARNING_THRESHOLD)
            return score, prediction

    if hasattr(model, "predict"):
        raw_prediction = model.predict(feature_row)[0]

        # Isolation Forest : -1 = anomalie, 1 = normal.
        if raw_prediction == -1:
            if hasattr(model, "decision_function"):
                anomaly_score = -float(model.decision_function(feature_row)[0])
                score = round(float(1 / (1 + np.exp(-anomaly_score * 5))), 4)
            else:
                score = 0.80

            return score, True

        # Classifier classique : 0/1.
        prediction = bool(int(raw_prediction) == 1)
        score = 0.80 if prediction else 0.20
        return score, prediction

    score = baseline_rule_score(request)
    return score, score >= WARNING_THRESHOLD


def risk_level_from_score(score: float, prediction: bool) -> str:
    if score >= CRITICAL_THRESHOLD:
        return "critical"

    if prediction or score >= WARNING_THRESHOLD:
        return "warning"

    return "normal"


def recommendation_from_risk_level(risk_level: str) -> str:
    if risk_level == "critical":
        return "Plan maintenance inspection within 24 hours"

    if risk_level == "warning":
        return "Monitor machine and inspect during next planned stop"

    return "Continue normal monitoring"


def explain_main_factors(
    request: MachinePredictionRequest,
    feature_importance: pd.DataFrame,
    max_factors: int = 5,
) -> List[str]:
    """
    Retourne une explication simple.

    On privilégie les facteurs métier compréhensibles plutôt qu'une explication opaque.
    """
    values = build_numeric_values(request)
    factors: List[str] = []

    if values["high_vibration_flag"] == 1:
        factors.append(f"High vibration ({request.vibration_rms})")

    if values["high_temperature_flag"] == 1:
        factors.append(f"High temperature ({request.temperature_c} °C)")

    if values["high_power_flag"] == 1:
        factors.append(f"High power consumption ({request.power_kw} kW)")

    if values["old_maintenance_flag"] == 1:
        factors.append(f"Old maintenance age ({request.days_since_maintenance} days)")

    if values["downtime_last_24h_min"] >= 20:
        factors.append(f"Recent downtime ({request.downtime_last_24h_min} min over 24h)")

    if values["cycle_drift_flag"] == 1:
        factors.append("Cycle time drift detected")

    if not factors and not feature_importance.empty:
        top_features = feature_importance.head(max_factors)["feature"].tolist()
        factors.extend([f"Model important feature: {feature}" for feature in top_features])

    if not factors:
        factors.append("No major abnormal factor detected")

    return factors[:max_factors]


def build_prediction_response(request: MachinePredictionRequest) -> PredictionResponse:
    if not model_store.loaded:
        raise HTTPException(
            status_code=503,
            detail={
                "message": "Model artifacts are not loaded.",
                "error": model_store.load_error,
                "help": "Run generate_ai_dataset.py, prepare_dataset.py and train_models.py first."
            },
        )

    feature_row = build_feature_row(request, model_store.feature_columns)

    risk_score, predicted_failure = predict_risk_score(
        model=model_store.model,
        feature_row=feature_row,
        request=request,
    )

    risk_level = risk_level_from_score(risk_score, predicted_failure)

    main_factors = explain_main_factors(
        request=request,
        feature_importance=model_store.feature_importance,
    )

    recommendation = recommendation_from_risk_level(risk_level)

    return PredictionResponse(
        plant_code=request.plant_code,
        line_code=request.line_code,
        machine_code=request.machine_code,
        model_name=model_store.model_name,
        model_version=MODEL_VERSION,
        risk_score=risk_score,
        risk_level=risk_level,
        failure_next_24h=predicted_failure,
        main_factors=main_factors,
        recommendation=recommendation,
    )


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="MECHA Predict AI API",
    description=(
        "API de maintenance prédictive pour le projet MSPR 2 MECHA. "
        "Elle expose un modèle IA capable d'estimer le risque machine dans les prochaines 24 heures."
    ),
    version="1.0.0",
)


@app.on_event("startup")
def startup_event() -> None:
    model_store.load()


@app.get("/")
def root() -> Dict[str, str]:
    return {
        "service": "MECHA Predict AI API",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
def health() -> Dict[str, object]:
    return {
        "status": "ok" if model_store.loaded else "degraded",
        "model_loaded": model_store.loaded,
        "model_name": model_store.model_name,
        "feature_count": len(model_store.feature_columns),
        "load_error": model_store.load_error,
    }


@app.get("/model-info")
def model_info() -> Dict[str, object]:
    if not model_store.loaded:
        raise HTTPException(
            status_code=503,
            detail=model_store.load_error or "Model not loaded",
        )

    best_model_from_report = model_store.model_report.get("best_model", {})

    return {
        "model_name": model_store.model_name,
        "model_version": MODEL_VERSION,
        "target": TARGET_COLUMN,
        "feature_count": len(model_store.feature_columns),
        "best_model_from_training_report": best_model_from_report,
        "thresholds": {
            "warning_threshold": WARNING_THRESHOLD,
            "critical_threshold": CRITICAL_THRESHOLD,
        },
        "artifacts": {
            "feature_columns": str(FEATURE_COLUMNS_PATH),
            "model_report": str(MODEL_REPORT_PATH),
            "best_model": str(BEST_MODEL_PATH),
        },
    }


@app.get("/metrics")
def metrics() -> Dict[str, object]:
    if not model_store.model_report:
        raise HTTPException(
            status_code=404,
            detail="model_report.json not found. Run train_models.py first.",
        )

    return {
        "metrics": model_store.model_report.get("metrics", []),
        "best_model": model_store.model_report.get("best_model", {}),
        "business_interpretation": model_store.model_report.get("business_interpretation", {}),
        "limitations": model_store.model_report.get("important_limitations", []),
    }


@app.post("/predict", response_model=PredictionResponse)
def predict(request: MachinePredictionRequest) -> PredictionResponse:
    return build_prediction_response(request)


@app.post("/predict-batch", response_model=BatchPredictionResponse)
def predict_batch(request: BatchPredictionRequest) -> BatchPredictionResponse:
    predictions = [build_prediction_response(machine) for machine in request.machines]

    return BatchPredictionResponse(predictions=predictions)


@app.get("/demo/zaz-cnc02", response_model=PredictionResponse)
def demo_zaragoza_cnc02() -> PredictionResponse:
    """
    Endpoint de démonstration pour la soutenance.

    Il simule une situation à risque sur Zaragoza / CNC-02.
    """
    request = MachinePredictionRequest(
        plant_code="PLANT_ES_ZAZ",
        line_code="LINE_ES_B_PM",
        machine_code="CNC-02",
        machine_type="CNC",
        state="RUN",
        shift="afternoon",
        temperature_c=41.2,
        vibration_rms=0.34,
        power_kw=8.1,
        cycle_time_s=66.0,
        good_count=13,
        scrap_count=2,
        days_since_maintenance=82,
        downtime_last_24h_min=45.0,
        hour=15,
        day_of_week=2,
        temperature_c_rolling_1h=40.6,
        temperature_c_rolling_6h=38.4,
        vibration_rms_rolling_1h=0.32,
        vibration_rms_rolling_6h=0.23,
        power_kw_rolling_1h=7.9,
        power_kw_rolling_6h=6.9,
        cycle_time_s_rolling_1h=66.0,
        cycle_time_s_rolling_6h=59.0,
    )

    return build_prediction_response(request)


@app.get("/demo/normal-machine", response_model=PredictionResponse)
def demo_normal_machine() -> PredictionResponse:
    """
    Endpoint de démonstration pour une machine nominale.
    """
    request = MachinePredictionRequest(
        plant_code="PLANT_FR_LYO",
        line_code="LINE_FR_C_PM",
        machine_code="CNC-01",
        machine_type="CNC",
        state="RUN",
        shift="morning",
        temperature_c=34.5,
        vibration_rms=0.13,
        power_kw=5.5,
        cycle_time_s=45.0,
        good_count=18,
        scrap_count=0,
        days_since_maintenance=18,
        downtime_last_24h_min=0.0,
        hour=9,
        day_of_week=1,
    )

    return build_prediction_response(request)