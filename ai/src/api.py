"""
MSPR 2 MECHA - API de prédiction IA avec MECHA Hybrid Risk Engine

Objectif
--------
Cette API expose le moteur de risque hybride MECHA pour le cas d'usage
de maintenance prédictive.

Elle permet à une application, un dashboard ou un autre service d'envoyer des
données machine et de recevoir :

- un score de risque final ;
- un niveau de risque métier ;
- une prédiction failure_next_24h ;
- une probabilité de panne supervisée ;
- un score d'anomalie ;
- un index de dégradation métier ;
- les facteurs principaux ;
- une recommandation opérationnelle.

Priorité de chargement
----------------------
1. ai/models/mecha_risk_engine.joblib
2. fallback vers ai/models/best_model.joblib
3. fallback vers baseline métier simple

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
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

try:
    from ai.src.mecha_risk_engine import (
        ENGINE_NAME,
        ENGINE_VERSION,
        MechaHybridRiskEngine,
        load_risk_engine,
    )
except ModuleNotFoundError:
    from mecha_risk_engine import (
        ENGINE_NAME,
        ENGINE_VERSION,
        MechaHybridRiskEngine,
        load_risk_engine,
    )


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parents[2]

MODELS_DIR = ROOT_DIR / "ai" / "models"
DATA_PROCESSED_DIR = ROOT_DIR / "ai" / "data" / "processed"

FEATURE_COLUMNS_PATH = DATA_PROCESSED_DIR / "feature_columns.json"

RISK_ENGINE_PATH = MODELS_DIR / "mecha_risk_engine.joblib"
RISK_ENGINE_REPORT_PATH = MODELS_DIR / "risk_engine_report.json"

MODEL_REPORT_PATH = MODELS_DIR / "model_report.json"
BEST_MODEL_PATH = MODELS_DIR / "best_model.joblib"
GRADIENT_BOOSTING_MODEL_PATH = MODELS_DIR / "gradient_boosting_model.joblib"
RANDOM_FOREST_MODEL_PATH = MODELS_DIR / "random_forest_model.joblib"
ISOLATION_FOREST_MODEL_PATH = MODELS_DIR / "isolation_forest_model.joblib"
FEATURE_IMPORTANCE_PATH = MODELS_DIR / "feature_importance_best_model.csv"


# ---------------------------------------------------------------------------
# Business configuration
# ---------------------------------------------------------------------------

TARGET_COLUMN = "failure_next_24h"

MODEL_VERSION = "v1"

WARNING_THRESHOLD = 0.50
CRITICAL_THRESHOLD = 0.80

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
    plant_name: Optional[str] = Field(default=None)

    country: Optional[str] = Field(default=None)

    line_code: str = Field(default="LINE_ES_B_PM")
    line_name: Optional[str] = Field(default=None)

    machine_code: str = Field(default="CNC-02")
    machine_type: str = Field(default="CNC")
    machine_role: Optional[str] = Field(default=None)

    state: str = Field(default="RUN")
    shift: Optional[str] = Field(default="afternoon")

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
                "plant_name": "MECHA_ES_Zaragoza",
                "country": "Spain",
                "line_code": "LINE_ES_B_PM",
                "line_name": "Precision Machining B",
                "machine_code": "CNC-02",
                "machine_type": "CNC",
                "machine_role": "Finishing machining",
                "state": "RUN",
                "shift": "afternoon",
                "temperature_c": 41.2,
                "vibration_rms": 0.34,
                "power_kw": 8.1,
                "cycle_time_s": 66.0,
                "good_count": 13,
                "scrap_count": 2,
                "days_since_maintenance": 82,
                "downtime_last_24h_min": 45.0,
                "hour": 15,
                "day_of_week": 2,
                "temperature_c_rolling_1h": 40.6,
                "temperature_c_rolling_6h": 38.4,
                "vibration_rms_rolling_1h": 0.32,
                "vibration_rms_rolling_6h": 0.23,
                "power_kw_rolling_1h": 7.9,
                "power_kw_rolling_6h": 6.9,
                "cycle_time_s_rolling_1h": 66.0,
                "cycle_time_s_rolling_6h": 59.0
            }
        }


class PredictionResponse(BaseModel):
    plant_code: str
    line_code: str
    machine_code: str

    model_name: str
    model_version: str
    engine_mode: str

    risk_score: float
    risk_level: str
    failure_next_24h: bool

    failure_probability: Optional[float] = None
    anomaly_score: Optional[float] = None
    degradation_index: Optional[float] = None

    main_factors: List[str]
    recommendation: str


class BatchPredictionRequest(BaseModel):
    machines: List[MachinePredictionRequest]


class BatchPredictionResponse(BaseModel):
    predictions: List[PredictionResponse]


# ---------------------------------------------------------------------------
# Model store
# ---------------------------------------------------------------------------

class ModelStore:
    """
    Charge les artefacts IA au démarrage.

    Priorité :
    1. MECHA Hybrid Risk Engine ;
    2. ancien meilleur modèle ;
    3. baseline métier.
    """

    def __init__(self) -> None:
        self.feature_columns: List[str] = []

        self.risk_engine: Optional[MechaHybridRiskEngine] = None
        self.fallback_model: Any = None

        self.engine_mode = "not_loaded"
        self.model_name = "not_loaded"
        self.model_version = MODEL_VERSION

        self.risk_engine_report: Dict[str, Any] = {}
        self.model_report: Dict[str, Any] = {}
        self.feature_importance: pd.DataFrame = pd.DataFrame(columns=["feature", "importance"])

        self.loaded = False
        self.load_error: Optional[str] = None

    def load(self) -> None:
        try:
            self.feature_columns = load_feature_columns(FEATURE_COLUMNS_PATH)
            self.risk_engine_report = load_json_if_exists(RISK_ENGINE_REPORT_PATH)
            self.model_report = load_json_if_exists(MODEL_REPORT_PATH)
            self.feature_importance = load_feature_importance(FEATURE_IMPORTANCE_PATH)

            if RISK_ENGINE_PATH.exists():
                self.risk_engine = load_risk_engine(RISK_ENGINE_PATH)
                self.fallback_model = None
                self.engine_mode = "hybrid_risk_engine"
                self.model_name = ENGINE_NAME
                self.model_version = ENGINE_VERSION
            else:
                self.risk_engine = None
                self.fallback_model, self.model_name = load_best_available_fallback_model()
                self.engine_mode = "fallback_model" if self.fallback_model is not None else "business_rules_baseline"
                self.model_version = MODEL_VERSION

            self.loaded = True
            self.load_error = None

        except Exception as error:
            self.loaded = False
            self.load_error = str(error)


def load_feature_columns(path: Path) -> List[str]:
    if not path.exists():
        raise FileNotFoundError(
            f"Feature list not found: {path}. "
            "Run python ai/src/prepare_dataset.py first."
        )

    with path.open("r", encoding="utf-8") as file:
        feature_columns = json.load(file)

    if not isinstance(feature_columns, list) or not feature_columns:
        raise ValueError("feature_columns.json must contain a non-empty list.")

    return feature_columns


def load_json_if_exists(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_best_available_fallback_model() -> Tuple[Any, str]:
    """
    Charge un ancien modèle si le moteur hybride n'est pas disponible.
    """
    candidates = [
        (BEST_MODEL_PATH, "best_model"),
        (GRADIENT_BOOSTING_MODEL_PATH, "gradient_boosting"),
        (RANDOM_FOREST_MODEL_PATH, "random_forest"),
        (ISOLATION_FOREST_MODEL_PATH, "isolation_forest"),
    ]

    for path, name in candidates:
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
# Feature construction
# ---------------------------------------------------------------------------

def infer_shift_from_hour(hour: int) -> str:
    if 6 <= hour < 14:
        return "morning"

    if 14 <= hour < 22:
        return "afternoon"

    return "night"


def compute_scrap_rate(
    good_count: int,
    scrap_count: int,
    provided_scrap_rate: Optional[float],
) -> float:
    if provided_scrap_rate is not None:
        return float(provided_scrap_rate)

    total = good_count + scrap_count

    if total <= 0:
        return 0.0

    return round(scrap_count / total, 4)


def build_numeric_values(request: MachinePredictionRequest) -> Dict[str, float]:
    scrap_rate = compute_scrap_rate(
        good_count=request.good_count,
        scrap_count=request.scrap_count,
        provided_scrap_rate=request.scrap_rate,
    )

    temperature_1h = request.temperature_c_rolling_1h if request.temperature_c_rolling_1h is not None else request.temperature_c
    temperature_6h = request.temperature_c_rolling_6h if request.temperature_c_rolling_6h is not None else request.temperature_c

    vibration_1h = request.vibration_rms_rolling_1h if request.vibration_rms_rolling_1h is not None else request.vibration_rms
    vibration_6h = request.vibration_rms_rolling_6h if request.vibration_rms_rolling_6h is not None else request.vibration_rms

    power_1h = request.power_kw_rolling_1h if request.power_kw_rolling_1h is not None else request.power_kw
    power_6h = request.power_kw_rolling_6h if request.power_kw_rolling_6h is not None else request.power_kw

    cycle_1h = request.cycle_time_s_rolling_1h if request.cycle_time_s_rolling_1h is not None else request.cycle_time_s
    cycle_6h = request.cycle_time_s_rolling_6h if request.cycle_time_s_rolling_6h is not None else request.cycle_time_s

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
        "temperature_c": float(request.temperature_c),
        "vibration_rms": float(request.vibration_rms),
        "power_kw": float(request.power_kw),
        "cycle_time_s": float(request.cycle_time_s),
        "good_count": float(request.good_count),
        "scrap_count": float(request.scrap_count),
        "scrap_rate": float(scrap_rate),
        "days_since_maintenance": float(request.days_since_maintenance),
        "temperature_c_rolling_1h": float(temperature_1h),
        "temperature_c_rolling_6h": float(temperature_6h),
        "vibration_rms_rolling_1h": float(vibration_1h),
        "vibration_rms_rolling_6h": float(vibration_6h),
        "power_kw_rolling_1h": float(power_1h),
        "power_kw_rolling_6h": float(power_6h),
        "cycle_time_s_rolling_1h": float(cycle_1h),
        "cycle_time_s_rolling_6h": float(cycle_6h),
        "downtime_last_24h_min": float(request.downtime_last_24h_min),
        "hour": float(request.hour),
        "day_of_week": float(request.day_of_week),
        "is_cnc": float(is_cnc),
        "is_running": float(is_running),
        "high_temperature_flag": float(high_temperature_flag),
        "high_vibration_flag": float(high_vibration_flag),
        "high_power_flag": float(high_power_flag),
        "old_maintenance_flag": float(old_maintenance_flag),
        "cycle_drift_flag": float(cycle_drift_flag),
        "sensor_anomaly_count": float(sensor_anomaly_count),
    }


def request_metadata(request: MachinePredictionRequest) -> Dict[str, Any]:
    return {
        "plant_code": request.plant_code,
        "plant_name": request.plant_name or request.plant_code,
        "country": request.country or "UNKNOWN",
        "line_code": request.line_code,
        "line_name": request.line_name or request.line_code,
        "machine_code": request.machine_code,
        "machine_type": request.machine_type,
        "machine_role": request.machine_role or request.machine_type,
        "state": request.state,
        "shift": request.shift or infer_shift_from_hour(request.hour),
    }


def build_feature_dataframe(
    request: MachinePredictionRequest,
    feature_columns: List[str],
    include_metadata: bool = True,
) -> pd.DataFrame:
    """
    Transforme la requête API en DataFrame compatible avec :
    - le moteur hybride ;
    - les anciens modèles fallback.
    """
    row: Dict[str, Any] = {}

    if include_metadata:
        row.update(request_metadata(request))

    numeric_values = build_numeric_values(request)

    for feature in feature_columns:
        row[feature] = 0.0

    for feature, value in numeric_values.items():
        if feature in row:
            row[feature] = value

    metadata = request_metadata(request)

    categorical_values = {
        "plant_code": metadata["plant_code"],
        "line_code": metadata["line_code"],
        "machine_code": metadata["machine_code"],
        "machine_type": metadata["machine_type"],
        "state": metadata["state"],
        "shift": metadata["shift"],
    }

    for category_name, category_value in categorical_values.items():
        encoded_column = f"{category_name}_{category_value}"

        if encoded_column in row:
            row[encoded_column] = 1.0

    dataframe = pd.DataFrame([row])

    for feature in feature_columns:
        if feature not in dataframe.columns:
            dataframe[feature] = 0.0

    dataframe[feature_columns] = (
        dataframe[feature_columns]
        .replace([np.inf, -np.inf], np.nan)
        .fillna(0)
    )

    return dataframe


# ---------------------------------------------------------------------------
# Prediction helpers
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
    max_factors: int = 5,
) -> List[str]:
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

    if not factors:
        factors.append("No major abnormal factor detected")

    return factors[:max_factors]


def predict_with_hybrid_engine(request: MachinePredictionRequest) -> PredictionResponse:
    if model_store.risk_engine is None:
        raise ValueError("Hybrid risk engine is not loaded.")

    df = build_feature_dataframe(
        request=request,
        feature_columns=model_store.feature_columns,
        include_metadata=True,
    )

    prediction = model_store.risk_engine.predict_dataframe(df).iloc[0].to_dict()

    risk_score = float(prediction.get("final_risk_score", 0.0))
    risk_level = str(prediction.get("risk_level", "normal"))
    failure_next_24h = bool(prediction.get("failure_next_24h", False))

    main_factors_raw = prediction.get("main_factors", [])
    if isinstance(main_factors_raw, list):
        main_factors = [str(item) for item in main_factors_raw]
    else:
        main_factors = [str(main_factors_raw)]

    return PredictionResponse(
        plant_code=request.plant_code,
        line_code=request.line_code,
        machine_code=request.machine_code,
        model_name=str(prediction.get("model_name", ENGINE_NAME)),
        model_version=str(prediction.get("model_version", ENGINE_VERSION)),
        engine_mode=model_store.engine_mode,
        risk_score=round(risk_score, 4),
        risk_level=risk_level,
        failure_next_24h=failure_next_24h,
        failure_probability=round(float(prediction.get("failure_probability", 0.0)), 4),
        anomaly_score=round(float(prediction.get("anomaly_score", 0.0)), 4),
        degradation_index=round(float(prediction.get("degradation_index", 0.0)), 4),
        main_factors=main_factors,
        recommendation=str(prediction.get("recommendation", recommendation_from_risk_level(risk_level))),
    )


def predict_with_fallback_model(request: MachinePredictionRequest) -> PredictionResponse:
    feature_df = build_feature_dataframe(
        request=request,
        feature_columns=model_store.feature_columns,
        include_metadata=False,
    )

    x = feature_df[model_store.feature_columns]

    if model_store.fallback_model is None:
        score = baseline_rule_score(request)
        prediction = bool(score >= WARNING_THRESHOLD)
    elif hasattr(model_store.fallback_model, "predict_proba"):
        probability = model_store.fallback_model.predict_proba(x)[0]
        if len(probability) >= 2:
            score = round(float(probability[1]), 4)
            prediction = bool(score >= WARNING_THRESHOLD)
        else:
            score = baseline_rule_score(request)
            prediction = bool(score >= WARNING_THRESHOLD)
    elif hasattr(model_store.fallback_model, "predict"):
        raw_prediction = model_store.fallback_model.predict(x)[0]

        if raw_prediction == -1:
            score = 0.80
            prediction = True
        else:
            prediction = bool(int(raw_prediction) == 1)
            score = 0.80 if prediction else 0.20
    else:
        score = baseline_rule_score(request)
        prediction = bool(score >= WARNING_THRESHOLD)

    risk_level = risk_level_from_score(score, prediction)

    return PredictionResponse(
        plant_code=request.plant_code,
        line_code=request.line_code,
        machine_code=request.machine_code,
        model_name=model_store.model_name,
        model_version=model_store.model_version,
        engine_mode=model_store.engine_mode,
        risk_score=round(float(score), 4),
        risk_level=risk_level,
        failure_next_24h=prediction,
        failure_probability=round(float(score), 4),
        anomaly_score=None,
        degradation_index=None,
        main_factors=explain_main_factors(request),
        recommendation=recommendation_from_risk_level(risk_level),
    )


def build_prediction_response(request: MachinePredictionRequest) -> PredictionResponse:
    if not model_store.loaded:
        raise HTTPException(
            status_code=503,
            detail={
                "message": "Model artifacts are not loaded.",
                "error": model_store.load_error,
                "help": (
                    "Run generate_ai_dataset.py, prepare_dataset.py, train_models.py "
                    "and train_risk_engine.py first."
                ),
            },
        )

    if model_store.risk_engine is not None:
        try:
            return predict_with_hybrid_engine(request)
        except Exception as error:
            raise HTTPException(
                status_code=500,
                detail={
                    "message": "Hybrid risk engine prediction failed.",
                    "error": str(error),
                },
            ) from error

    return predict_with_fallback_model(request)


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="MECHA Predict AI API",
    description=(
        "API de maintenance prédictive pour le projet MSPR 2 MECHA. "
        "Elle expose le MECHA Hybrid Risk Engine capable d'estimer le risque "
        "machine dans les prochaines 24 heures."
    ),
    version="2.0.0",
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
        "preferred_model": "MECHA Hybrid Risk Engine",
    }


@app.get("/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok" if model_store.loaded else "degraded",
        "model_loaded": model_store.loaded,
        "engine_mode": model_store.engine_mode,
        "model_name": model_store.model_name,
        "model_version": model_store.model_version,
        "hybrid_engine_loaded": model_store.risk_engine is not None,
        "feature_count": len(model_store.feature_columns),
        "load_error": model_store.load_error,
    }


@app.get("/model-info")
def model_info() -> Dict[str, Any]:
    if not model_store.loaded:
        raise HTTPException(
            status_code=503,
            detail=model_store.load_error or "Model not loaded",
        )

    return {
        "engine_mode": model_store.engine_mode,
        "model_name": model_store.model_name,
        "model_version": model_store.model_version,
        "target": TARGET_COLUMN,
        "feature_count": len(model_store.feature_columns),
        "hybrid_engine_loaded": model_store.risk_engine is not None,
        "thresholds": {
            "warning_threshold": WARNING_THRESHOLD,
            "critical_threshold": CRITICAL_THRESHOLD,
        },
        "hybrid_engine_report_available": bool(model_store.risk_engine_report),
        "fallback_model_report_available": bool(model_store.model_report),
        "artifacts": {
            "risk_engine": str(RISK_ENGINE_PATH),
            "risk_engine_report": str(RISK_ENGINE_REPORT_PATH),
            "feature_columns": str(FEATURE_COLUMNS_PATH),
            "fallback_best_model": str(BEST_MODEL_PATH),
        },
    }


@app.get("/metrics")
def metrics() -> Dict[str, Any]:
    if model_store.risk_engine_report:
        return {
            "engine_mode": "hybrid_risk_engine",
            "report_type": "risk_engine_report",
            "evaluation": model_store.risk_engine_report.get("evaluation", {}),
            "engine_configuration": model_store.risk_engine_report.get("engine_configuration", {}),
            "risk_level_distribution": model_store.risk_engine_report.get("risk_level_distribution", {}),
            "business_interpretation": model_store.risk_engine_report.get("business_interpretation", {}),
            "limitations": model_store.risk_engine_report.get("limitations", []),
        }

    if model_store.model_report:
        return {
            "engine_mode": "fallback_model",
            "report_type": "model_report",
            "metrics": model_store.model_report.get("metrics", []),
            "best_model": model_store.model_report.get("best_model", {}),
            "business_interpretation": model_store.model_report.get("business_interpretation", {}),
            "limitations": model_store.model_report.get("important_limitations", []),
        }

    raise HTTPException(
        status_code=404,
        detail="No model report found. Run train_models.py and train_risk_engine.py first.",
    )


@app.post("/predict", response_model=PredictionResponse)
def predict(request: MachinePredictionRequest) -> PredictionResponse:
    return build_prediction_response(request)


@app.post("/predict-batch", response_model=BatchPredictionResponse)
def predict_batch(request: BatchPredictionRequest) -> BatchPredictionResponse:
    predictions = [
        build_prediction_response(machine)
        for machine in request.machines
    ]

    return BatchPredictionResponse(predictions=predictions)


@app.get("/demo/zaz-cnc02", response_model=PredictionResponse)
def demo_zaragoza_cnc02() -> PredictionResponse:
    """
    Endpoint de démonstration pour la soutenance.

    Il simule une situation à risque sur Zaragoza / CNC-02.
    """
    request = MachinePredictionRequest(
        plant_code="PLANT_ES_ZAZ",
        plant_name="MECHA_ES_Zaragoza",
        country="Spain",
        line_code="LINE_ES_B_PM",
        line_name="Precision Machining B",
        machine_code="CNC-02",
        machine_type="CNC",
        machine_role="Finishing machining",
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
        plant_name="MECHA_FR_Lyon",
        country="France",
        line_code="LINE_FR_C_PM",
        line_name="Precision Machining C",
        machine_code="CNC-01",
        machine_type="CNC",
        machine_role="Rough machining",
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