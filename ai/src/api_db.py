"""
MSPR 2 MECHA - API IA avec intégration PostgreSQL

Objectif
--------
Ce module étend l'API de prédiction créée dans ai/src/api.py.

Il ajoute :
- initialisation du schéma PostgreSQL ;
- stockage des prédictions dans la table ai_predictions ;
- consultation des dernières prédictions ;
- consultation des prédictions critiques ;
- endpoints de démonstration pour stocker une prédiction.

Pourquoi un fichier séparé ?
----------------------------
Nous gardons ai/src/api.py comme API de prédiction pure.
Ce fichier ajoute la couche d'intégration applicative avec PostgreSQL.

Lancement
---------
Depuis la racine du projet :

python -m uvicorn ai.src.api_db:app --host 0.0.0.0 --port 8001 --reload
"""

from __future__ import annotations

from typing import Any, Dict, List

from fastapi import HTTPException
from pydantic import BaseModel

from ai.src.api import (
    BatchPredictionRequest,
    MachinePredictionRequest,
    PredictionResponse,
    app,
    build_prediction_response,
)
from ai.src.prediction_db import (
    check_db_health,
    fetch_latest_by_machine,
    fetch_latest_predictions,
    fetch_risk_summary_by_plant,
    fetch_risky_predictions,
    init_prediction_schema,
    insert_prediction,
)


# ---------------------------------------------------------------------------
# Schemas API
# ---------------------------------------------------------------------------

class StoredPredictionResponse(BaseModel):
    stored: bool
    prediction_id: int
    prediction: PredictionResponse
    db_row: Dict[str, Any]


class StoredBatchPredictionResponse(BaseModel):
    stored: bool
    count: int
    predictions: List[StoredPredictionResponse]


class PredictionListResponse(BaseModel):
    count: int
    rows: List[Dict[str, Any]]


class DbHealthResponse(BaseModel):
    status: str
    database_url: str
    server_time: str | None
    ai_predictions_table_exists: bool
    prediction_count: int | None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def request_to_dict(request: MachinePredictionRequest) -> Dict[str, Any]:
    """
    Convertit la requête Pydantic en dictionnaire.
    Compatible avec Pydantic v2.
    """
    return request.model_dump()


def prediction_to_dict(prediction: PredictionResponse) -> Dict[str, Any]:
    """
    Convertit la réponse de prédiction en dictionnaire.
    Compatible avec Pydantic v2.
    """
    return prediction.model_dump()


def predict_and_store_one(request: MachinePredictionRequest) -> StoredPredictionResponse:
    """
    Exécute une prédiction puis la stocke en base.
    """
    prediction = build_prediction_response(request)

    try:
        db_row = insert_prediction(
            prediction=prediction_to_dict(prediction),
            source_request=request_to_dict(request),
        )
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail={
                "message": "Prediction computed but could not be stored in PostgreSQL.",
                "error": str(error),
                "help": "Check that PostgreSQL is running and ai_predictions table exists.",
            },
        ) from error

    return StoredPredictionResponse(
        stored=True,
        prediction_id=int(db_row["prediction_id"]),
        prediction=prediction,
        db_row=db_row,
    )


# ---------------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------------

@app.on_event("startup")
def startup_db_event() -> None:
    """
    Tente d'initialiser le schéma PostgreSQL au démarrage.

    Si PostgreSQL n'est pas lancé, l'API reste disponible pour /predict,
    mais les endpoints de stockage retourneront une erreur claire.
    """
    try:
        init_prediction_schema()
    except Exception:
        # On évite de bloquer complètement l'API si la base n'est pas disponible.
        pass


# ---------------------------------------------------------------------------
# Endpoints PostgreSQL
# ---------------------------------------------------------------------------

@app.post("/db/init")
def db_init() -> Dict[str, Any]:
    """
    Initialise ou réinitialise la structure de stockage des prédictions IA.

    Cet endpoint exécute :
    stack/postgres/ai/05_ai_predictions.sql
    """
    try:
        return init_prediction_schema()
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail={
                "message": "Could not initialize PostgreSQL AI schema.",
                "error": str(error),
            },
        ) from error


@app.get("/db/health", response_model=DbHealthResponse)
def db_health() -> DbHealthResponse:
    """
    Vérifie la connexion PostgreSQL et l'existence de la table ai_predictions.
    """
    try:
        result = check_db_health()
        return DbHealthResponse(**result)
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail={
                "message": "PostgreSQL is not reachable.",
                "error": str(error),
            },
        ) from error


@app.post("/predict-and-store", response_model=StoredPredictionResponse)
def predict_and_store(request: MachinePredictionRequest) -> StoredPredictionResponse:
    """
    Prédit le risque machine puis stocke le résultat dans PostgreSQL.
    """
    return predict_and_store_one(request)


@app.post("/predict-batch-and-store", response_model=StoredBatchPredictionResponse)
def predict_batch_and_store(request: BatchPredictionRequest) -> StoredBatchPredictionResponse:
    """
    Prédit le risque pour plusieurs machines puis stocke chaque résultat.
    """
    stored_predictions = [
        predict_and_store_one(machine_request)
        for machine_request in request.machines
    ]

    return StoredBatchPredictionResponse(
        stored=True,
        count=len(stored_predictions),
        predictions=stored_predictions,
    )


@app.get("/predictions/latest", response_model=PredictionListResponse)
def latest_predictions(limit: int = 20) -> PredictionListResponse:
    """
    Retourne les dernières prédictions IA stockées.
    """
    try:
        rows = fetch_latest_predictions(limit=limit)
        return PredictionListResponse(count=len(rows), rows=rows)
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail={
                "message": "Could not fetch latest predictions.",
                "error": str(error),
            },
        ) from error


@app.get("/predictions/latest-by-machine", response_model=PredictionListResponse)
def latest_predictions_by_machine(limit: int = 50) -> PredictionListResponse:
    """
    Retourne la dernière prédiction connue pour chaque machine.
    """
    try:
        rows = fetch_latest_by_machine(limit=limit)
        return PredictionListResponse(count=len(rows), rows=rows)
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail={
                "message": "Could not fetch latest predictions by machine.",
                "error": str(error),
            },
        ) from error


@app.get("/predictions/risky", response_model=PredictionListResponse)
def risky_predictions(limit: int = 50) -> PredictionListResponse:
    """
    Retourne les prédictions warning ou critical.
    """
    try:
        rows = fetch_risky_predictions(limit=limit)
        return PredictionListResponse(count=len(rows), rows=rows)
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail={
                "message": "Could not fetch risky predictions.",
                "error": str(error),
            },
        ) from error


@app.get("/predictions/summary-by-plant", response_model=PredictionListResponse)
def summary_by_plant() -> PredictionListResponse:
    """
    Retourne une synthèse des niveaux de risque par usine.
    """
    try:
        rows = fetch_risk_summary_by_plant()
        return PredictionListResponse(count=len(rows), rows=rows)
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail={
                "message": "Could not fetch risk summary by plant.",
                "error": str(error),
            },
        ) from error


# ---------------------------------------------------------------------------
# Endpoints de démonstration avec stockage
# ---------------------------------------------------------------------------

@app.get("/demo/store-zaz-cnc02", response_model=StoredPredictionResponse)
def demo_store_zaragoza_cnc02() -> StoredPredictionResponse:
    """
    Démo jury :
    crée une prédiction critique pour Zaragoza / CNC-02 et la stocke en base.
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

    return predict_and_store_one(request)


@app.get("/demo/store-normal-machine", response_model=StoredPredictionResponse)
def demo_store_normal_machine() -> StoredPredictionResponse:
    """
    Démo jury :
    crée une prédiction normale pour Lyon / CNC-01 et la stocke en base.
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

    return predict_and_store_one(request)