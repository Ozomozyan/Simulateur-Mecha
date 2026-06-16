"""
MSPR 2 MECHA - Entraînement du MECHA Hybrid Risk Engine

Objectif
--------
Ce script entraîne un moteur de risque hybride pour la maintenance prédictive.

Contrairement à un modèle unique, ce moteur combine :
- modèle supervisé ;
- modèle d'anomalie ;
- profils machines ;
- index de dégradation ;
- score de risque final.

Entrées
-------
ai/data/processed/mecha_ai_train.csv
ai/data/processed/mecha_ai_test.csv
ai/data/processed/feature_columns.json

Sorties
-------
ai/models/mecha_risk_engine.joblib
ai/models/risk_engine_report.json
ai/models/risk_engine_predictions_test.csv
ai/models/risk_engine_component_summary.csv
ai/models/risk_engine_feature_importance.csv

Exécution
---------
Depuis la racine du projet :

python ai/src/train_risk_engine.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

try:
    from ai.src.mecha_risk_engine import (
        TARGET_COLUMN,
        MechaHybridRiskEngine,
        save_risk_engine,
    )
except ModuleNotFoundError:
    from mecha_risk_engine import (
        TARGET_COLUMN,
        MechaHybridRiskEngine,
        save_risk_engine,
    )


def load_json(path: Path) -> Any:
    """Charge un fichier JSON."""
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(data: Dict[str, Any], path: Path) -> None:
    """Sauvegarde un dictionnaire JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(to_json_safe(data), file, ensure_ascii=False, indent=2)


def save_dataframe(df: pd.DataFrame, path: Path) -> None:
    """Sauvegarde un DataFrame en CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8")


def to_json_safe(value: Any) -> Any:
    """Convertit les objets numpy/pandas en objets compatibles JSON."""
    if isinstance(value, dict):
        return {str(k): to_json_safe(v) for k, v in value.items()}

    if isinstance(value, list):
        return [to_json_safe(item) for item in value]

    if isinstance(value, tuple):
        return [to_json_safe(item) for item in value]

    if isinstance(value, np.integer):
        return int(value)

    if isinstance(value, np.floating):
        return float(value)

    if isinstance(value, np.ndarray):
        return value.tolist()

    if pd.isna(value):
        return None

    return value


def load_train_test(
    train_path: Path,
    test_path: Path,
    features_path: Path,
) -> Tuple[pd.DataFrame, pd.DataFrame, List[str]]:
    """Charge train, test et la liste des features."""
    if not train_path.exists():
        raise FileNotFoundError(
            f"Train file not found: {train_path}. "
            "Run python ai/src/prepare_dataset.py first."
        )

    if not test_path.exists():
        raise FileNotFoundError(
            f"Test file not found: {test_path}. "
            "Run python ai/src/prepare_dataset.py first."
        )

    train_df = pd.read_csv(train_path)
    test_df = pd.read_csv(test_path)
    feature_columns = load_json(features_path)

    if TARGET_COLUMN not in train_df.columns:
        raise ValueError(f"Missing target column in train: {TARGET_COLUMN}")

    if TARGET_COLUMN not in test_df.columns:
        raise ValueError(f"Missing target column in test: {TARGET_COLUMN}")

    missing_train = sorted(set(feature_columns) - set(train_df.columns))
    missing_test = sorted(set(feature_columns) - set(test_df.columns))

    if missing_train:
        raise ValueError(f"Missing train features: {missing_train}")

    if missing_test:
        raise ValueError(f"Missing test features: {missing_test}")

    train_df[TARGET_COLUMN] = train_df[TARGET_COLUMN].astype(int)
    test_df[TARGET_COLUMN] = test_df[TARGET_COLUMN].astype(int)

    return train_df, test_df, feature_columns


def safe_auc(y_true: pd.Series, y_score: pd.Series) -> Optional[float]:
    """Calcule l'AUC si les deux classes sont présentes."""
    if y_true.nunique() < 2:
        return None

    try:
        return round(float(roc_auc_score(y_true, y_score)), 4)
    except ValueError:
        return None


def evaluate_engine_predictions(
    y_true: pd.Series,
    predictions_df: pd.DataFrame,
) -> Dict[str, Any]:
    """Calcule les métriques du moteur hybride."""
    y_pred = predictions_df["failure_next_24h"].astype(int)
    y_score = predictions_df["final_risk_score"].astype(float)

    metrics = {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": safe_auc(y_true, y_score),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
        "positive_predictions": int(y_pred.sum()),
        "total_predictions": int(len(y_pred)),
    }

    return metrics


def build_component_summary(predictions_df: pd.DataFrame) -> pd.DataFrame:
    """
    Crée un résumé des composants du moteur.

    Cela permet de voir ce qui pèse le plus dans les risques détectés.
    """
    component_columns = [
        col for col in predictions_df.columns
        if col.startswith("component_")
    ]

    if not component_columns:
        return pd.DataFrame()

    summary_rows: List[Dict[str, Any]] = []

    for risk_level, group_df in predictions_df.groupby("risk_level"):
        row: Dict[str, Any] = {
            "risk_level": risk_level,
            "rows": len(group_df),
            "avg_final_risk_score": round(float(group_df["final_risk_score"].mean()), 4),
            "avg_failure_probability": round(float(group_df["failure_probability"].mean()), 4),
            "avg_anomaly_score": round(float(group_df["anomaly_score"].mean()), 4),
            "avg_degradation_index": round(float(group_df["degradation_index"].mean()), 4),
        }

        for col in component_columns:
            row[f"avg_{col}"] = round(float(group_df[col].mean()), 4)

        summary_rows.append(row)

    return pd.DataFrame(summary_rows).sort_values("risk_level")


def extract_demo_rows(predictions_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Extrait quelques lignes utiles pour la soutenance.
    """
    demo: Dict[str, Any] = {}

    if {"plant_code", "machine_code"}.issubset(predictions_df.columns):
        zaz_cnc02 = predictions_df[
            (predictions_df["plant_code"] == "PLANT_ES_ZAZ")
            & (predictions_df["machine_code"] == "CNC-02")
        ].sort_values("final_risk_score", ascending=False)

        if not zaz_cnc02.empty:
            demo["zaz_cnc02_highest_risk"] = zaz_cnc02.iloc[0].to_dict()

        normal = predictions_df[
            predictions_df["risk_level"] == "normal"
        ].sort_values("final_risk_score", ascending=True)

        if not normal.empty:
            demo["normal_lowest_risk"] = normal.iloc[0].to_dict()

    return demo


def load_previous_model_report(path: Path) -> Dict[str, Any]:
    """
    Charge le rapport des modèles simples si disponible.

    Cela permet de comparer la démarche précédente avec le moteur hybride.
    """
    if not path.exists():
        return {}

    try:
        return load_json(path)
    except Exception:
        return {}


def build_engine_report(
    engine: MechaHybridRiskEngine,
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    predictions_df: pd.DataFrame,
    metrics: Dict[str, Any],
    component_summary: pd.DataFrame,
    previous_model_report: Dict[str, Any],
) -> Dict[str, Any]:
    """Construit le rapport final du moteur hybride."""
    report = {
        "metadata": {
            "project": "MSPR 2 MECHA",
            "module": "MECHA Hybrid Risk Engine",
            "use_case": "Predictive maintenance",
            "target": TARGET_COLUMN,
            "objective": (
                "Combine supervised failure prediction, anomaly detection "
                "and business degradation scoring into one industrial risk score."
            ),
        },
        "dataset": {
            "train_rows": int(len(train_df)),
            "test_rows": int(len(test_df)),
            "feature_count": int(len(engine.feature_columns)),
            "train_target_distribution": {
                str(k): int(v)
                for k, v in train_df[TARGET_COLUMN].value_counts().sort_index().items()
            },
            "test_target_distribution": {
                str(k): int(v)
                for k, v in test_df[TARGET_COLUMN].value_counts().sort_index().items()
            },
        },
        "engine_configuration": engine.get_metadata(),
        "evaluation": metrics,
        "risk_level_distribution": {
            str(k): int(v)
            for k, v in predictions_df["risk_level"].value_counts().items()
        },
        "average_scores_by_risk_level": component_summary.to_dict(orient="records"),
        "demo_rows": extract_demo_rows(predictions_df),
        "previous_simple_model_best": previous_model_report.get("best_model", {}),
        "business_interpretation": {
            "why_hybrid": (
                "The hybrid engine is more relevant than a single model because industrial failures "
                "are rare and labels may be incomplete. The engine therefore combines supervised "
                "learning, anomaly detection and machine-specific degradation logic."
            ),
            "how_to_read": (
                "A high final_risk_score means the machine is both statistically similar to past "
                "risk cases, potentially anomalous, and degraded compared with its own baseline."
            ),
            "important_warning": (
                "The results are based on simulated data. The engine demonstrates feasibility "
                "and architecture, but production deployment would require validation on real "
                "industrial data."
            ),
        },
        "limitations": [
            "The dataset is simulated.",
            "The degradation rules are simplified for a prototype.",
            "The fusion weights are expert assumptions and should be tuned with real data.",
            "The model does not replace maintenance experts.",
            "A real deployment would require monitoring drift and recalibrating thresholds.",
        ],
    }

    return report


def print_summary(
    metrics: Dict[str, Any],
    predictions_df: pd.DataFrame,
    output_paths: Dict[str, Path],
) -> None:
    """Affiche un résumé terminal."""
    print("\nMECHA Hybrid Risk Engine trained successfully.")

    print("\nEvaluation:")
    print(f"- Accuracy : {metrics['accuracy']}")
    print(f"- Precision: {metrics['precision']}")
    print(f"- Recall   : {metrics['recall']}")
    print(f"- F1-score : {metrics['f1_score']}")
    print(f"- ROC-AUC  : {metrics['roc_auc']}")

    print("\nRisk level distribution:")
    print(predictions_df["risk_level"].value_counts().to_string())

    print("\nGenerated files:")
    for label, path in output_paths.items():
        status = "OK" if path.exists() else "missing"
        print(f"- {label}: {path} [{status}]")


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Train MECHA Hybrid Risk Engine."
    )

    parser.add_argument(
        "--train",
        type=Path,
        default=Path("ai/data/processed/mecha_ai_train.csv"),
        help="Train dataset path.",
    )

    parser.add_argument(
        "--test",
        type=Path,
        default=Path("ai/data/processed/mecha_ai_test.csv"),
        help="Test dataset path.",
    )

    parser.add_argument(
        "--features",
        type=Path,
        default=Path("ai/data/processed/feature_columns.json"),
        help="Feature columns JSON path.",
    )

    parser.add_argument(
        "--models-dir",
        type=Path,
        default=Path("ai/models"),
        help="Models output directory.",
    )

    parser.add_argument(
        "--previous-model-report",
        type=Path,
        default=Path("ai/models/model_report.json"),
        help="Previous simple model report path.",
    )

    parser.add_argument(
        "--random-state",
        type=int,
        default=42,
        help="Random state.",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    train_df, test_df, feature_columns = load_train_test(
        train_path=args.train,
        test_path=args.test,
        features_path=args.features,
    )

    engine = MechaHybridRiskEngine(
        feature_columns=feature_columns,
        target_column=TARGET_COLUMN,
        random_state=args.random_state,
    )

    engine.fit(train_df)

    predictions_df = engine.predict_dataframe(test_df)

    metrics = evaluate_engine_predictions(
        y_true=test_df[TARGET_COLUMN],
        predictions_df=predictions_df,
    )

    component_summary = build_component_summary(predictions_df)
    feature_importance = engine.get_feature_importance_dataframe()

    previous_model_report = load_previous_model_report(args.previous_model_report)

    report = build_engine_report(
        engine=engine,
        train_df=train_df,
        test_df=test_df,
        predictions_df=predictions_df,
        metrics=metrics,
        component_summary=component_summary,
        previous_model_report=previous_model_report,
    )

    models_dir = args.models_dir
    models_dir.mkdir(parents=True, exist_ok=True)

    engine_path = models_dir / "mecha_risk_engine.joblib"
    report_path = models_dir / "risk_engine_report.json"
    predictions_path = models_dir / "risk_engine_predictions_test.csv"
    component_summary_path = models_dir / "risk_engine_component_summary.csv"
    feature_importance_path = models_dir / "risk_engine_feature_importance.csv"

    save_risk_engine(engine, engine_path)
    save_json(report, report_path)
    save_dataframe(predictions_df, predictions_path)
    save_dataframe(component_summary, component_summary_path)
    save_dataframe(feature_importance, feature_importance_path)

    print_summary(
        metrics=metrics,
        predictions_df=predictions_df,
        output_paths={
            "engine": engine_path,
            "report": report_path,
            "test_predictions": predictions_path,
            "component_summary": component_summary_path,
            "feature_importance": feature_importance_path,
        },
    )


if __name__ == "__main__":
    main()