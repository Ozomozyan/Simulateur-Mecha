"""
MSPR 2 MECHA - Accès PostgreSQL pour les prédictions IA

Objectif
--------
Ce module gère le stockage des prédictions IA dans PostgreSQL.

Il permet :
- d'initialiser la table ai_predictions ;
- de vérifier la connexion PostgreSQL ;
- d'insérer une prédiction IA ;
- de récupérer les dernières prédictions ;
- de récupérer les prédictions critiques.

Pourquoi ce module ?
--------------------
L'API de prédiction ne doit pas seulement retourner un JSON.
Pour que la solution soit intégrée au cockpit MECHA, les prédictions doivent être
stockées dans la base PostgreSQL déjà utilisée par le projet.

Configuration
-------------
Par défaut, l'API se connecte à PostgreSQL en local :

postgresql://mecha:mecha@localhost:5432/mecha

Si l'API est lancée dans Docker, il faudra utiliser :

postgresql://mecha:mecha@postgres:5432/mecha

La valeur peut être remplacée avec la variable d'environnement DATABASE_URL.
"""

from __future__ import annotations

import os
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


DEFAULT_DATABASE_URL = "postgresql://mecha:mecha@localhost:5432/mecha"

ROOT_DIR = Path(__file__).resolve().parents[2]
SCHEMA_SQL_PATH = ROOT_DIR / "stack" / "postgres" / "ai" / "05_ai_predictions.sql"


def get_database_url() -> str:
    """Retourne l'URL PostgreSQL depuis l'environnement ou la valeur par défaut."""
    return os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)


def get_connection():
    """Ouvre une connexion PostgreSQL."""
    return psycopg.connect(
        get_database_url(),
        row_factory=dict_row,
        autocommit=True,
    )


def init_prediction_schema(sql_path: Optional[Path] = None) -> Dict[str, Any]:
    """
    Initialise la table et les vues IA.

    Cette fonction exécute le fichier SQL :
    stack/postgres/ai/05_ai_predictions.sql
    """
    path = sql_path or SCHEMA_SQL_PATH

    if not path.exists():
        raise FileNotFoundError(f"SQL schema file not found: {path}")

    sql = path.read_text(encoding="utf-8")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)

    return {
        "status": "ok",
        "message": "AI prediction schema initialized",
        "sql_path": str(path),
        "database_url": hide_password(get_database_url()),
    }


def hide_password(database_url: str) -> str:
    """
    Masque le mot de passe dans l'URL de connexion pour l'affichage.
    """
    if "@" not in database_url or ":" not in database_url:
        return database_url

    try:
        prefix, suffix = database_url.split("@", 1)
        protocol_and_user = prefix.rsplit(":", 1)[0]
        return f"{protocol_and_user}:***@{suffix}"
    except ValueError:
        return database_url


def check_db_health() -> Dict[str, Any]:
    """
    Vérifie la connexion PostgreSQL et l'existence de la table ai_predictions.
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT NOW() AS now;")
            now_row = cur.fetchone()

            cur.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                      AND table_name = 'ai_predictions'
                ) AS table_exists;
                """
            )
            table_row = cur.fetchone()

            prediction_count = None
            if table_row and table_row["table_exists"]:
                cur.execute("SELECT COUNT(*) AS n FROM ai_predictions;")
                count_row = cur.fetchone()
                prediction_count = count_row["n"] if count_row else 0

    return {
        "status": "ok",
        "database_url": hide_password(get_database_url()),
        "server_time": str(now_row["now"]) if now_row else None,
        "ai_predictions_table_exists": bool(table_row["table_exists"]) if table_row else False,
        "prediction_count": int(prediction_count) if prediction_count is not None else None,
    }


def insert_prediction(
    prediction: Dict[str, Any],
    source_request: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Insère une prédiction IA dans PostgreSQL.

    prediction doit contenir :
    - plant_code
    - line_code
    - machine_code
    - model_name
    - model_version
    - risk_score
    - risk_level
    - failure_next_24h
    - main_factors
    - recommendation
    """
    sql = """
        INSERT INTO ai_predictions (
            plant_code,
            line_code,
            machine_code,
            model_name,
            model_version,
            risk_score,
            risk_level,
            failure_next_24h,
            main_factors,
            recommendation,
            source_request
        )
        VALUES (
            %(plant_code)s,
            %(line_code)s,
            %(machine_code)s,
            %(model_name)s,
            %(model_version)s,
            %(risk_score)s,
            %(risk_level)s,
            %(failure_next_24h)s,
            %(main_factors)s,
            %(recommendation)s,
            %(source_request)s
        )
        RETURNING
            prediction_id,
            prediction_ts,
            plant_code,
            line_code,
            machine_code,
            model_name,
            model_version,
            risk_score,
            risk_level,
            failure_next_24h,
            main_factors,
            recommendation,
            created_at;
    """

    params = {
        "plant_code": prediction["plant_code"],
        "line_code": prediction["line_code"],
        "machine_code": prediction["machine_code"],
        "model_name": prediction["model_name"],
        "model_version": prediction["model_version"],
        "risk_score": prediction["risk_score"],
        "risk_level": prediction["risk_level"],
        "failure_next_24h": prediction["failure_next_24h"],
        "main_factors": Jsonb(prediction.get("main_factors", [])),
        "recommendation": prediction["recommendation"],
        "source_request": Jsonb(source_request),
    }

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            row = cur.fetchone()

    return normalize_row(row)


def fetch_latest_predictions(limit: int = 20) -> List[Dict[str, Any]]:
    """
    Récupère les dernières prédictions insérées.
    """
    limit = max(1, min(limit, 200))

    sql = """
        SELECT
            prediction_id,
            prediction_ts,
            plant_code,
            line_code,
            machine_code,
            model_name,
            model_version,
            risk_score,
            risk_level,
            failure_next_24h,
            main_factors,
            recommendation,
            created_at
        FROM ai_predictions
        ORDER BY prediction_ts DESC
        LIMIT %(limit)s;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, {"limit": limit})
            rows = cur.fetchall()

    return [normalize_row(row) for row in rows]


def fetch_latest_by_machine(limit: int = 50) -> List[Dict[str, Any]]:
    """
    Récupère la dernière prédiction connue pour chaque machine.
    """
    limit = max(1, min(limit, 200))

    sql = """
        SELECT
            prediction_id,
            prediction_ts,
            plant_code,
            line_code,
            machine_code,
            model_name,
            model_version,
            risk_score,
            risk_level,
            failure_next_24h,
            main_factors,
            recommendation,
            created_at
        FROM v_ai_latest_predictions
        ORDER BY prediction_ts DESC
        LIMIT %(limit)s;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, {"limit": limit})
            rows = cur.fetchall()

    return [normalize_row(row) for row in rows]


def fetch_risky_predictions(limit: int = 50) -> List[Dict[str, Any]]:
    """
    Récupère les prédictions warning/critical.
    """
    limit = max(1, min(limit, 200))

    sql = """
        SELECT
            prediction_id,
            prediction_ts,
            plant_code,
            line_code,
            machine_code,
            model_name,
            model_version,
            risk_score,
            risk_level,
            failure_next_24h,
            main_factors,
            recommendation,
            created_at
        FROM v_ai_risky_predictions
        ORDER BY prediction_ts DESC
        LIMIT %(limit)s;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, {"limit": limit})
            rows = cur.fetchall()

    return [normalize_row(row) for row in rows]


def fetch_risk_summary_by_plant() -> List[Dict[str, Any]]:
    """
    Récupère une synthèse par usine et niveau de risque.
    """
    sql = """
        SELECT
            plant_code,
            risk_level,
            prediction_count,
            avg_risk_score,
            last_prediction_ts
        FROM v_ai_risk_summary_by_plant;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()

    return [normalize_row(row) for row in rows]


def normalize_row(row: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Convertit une ligne PostgreSQL en dictionnaire compatible JSON.
    """
    if row is None:
        return {}

    normalized: Dict[str, Any] = {}

    for key, value in row.items():
        if isinstance(value, Decimal):
            normalized[key] = float(value)
        elif isinstance(value, datetime):
            normalized[key] = value.isoformat()
        else:
            normalized[key] = value

    return normalized