"""
MSPR 2 MECHA - Préparation du dataset pour l'apprentissage automatique

Objectif
--------
Ce script transforme le dataset IA généré par `generate_ai_dataset.py` en dataset
prêt pour l'entraînement des modèles de machine learning.

Entrée
------
ai/data/processed/mecha_ai_dataset.csv

Sorties
-------
ai/data/processed/mecha_ai_modeling.csv
ai/data/processed/mecha_ai_train.csv
ai/data/processed/mecha_ai_test.csv
ai/data/processed/feature_columns.json
ai/data/processed/preparation_report.json

Pourquoi cette étape est importante ?
-------------------------------------
Le fichier généré contient des colonnes métier, des colonnes de traçabilité et des
colonnes liées à la simulation. Toutes ne doivent pas être utilisées comme entrées
du modèle.

Cette étape permet donc de :
- sélectionner les variables utilisables ;
- éviter les fuites de données ;
- encoder les variables catégorielles ;
- préparer un train/test split temporel ;
- sauvegarder les colonnes finales utilisées par les modèles ;
- produire un rapport de préparation pour la documentation technique.

Exécution
---------
Depuis la racine du projet :

python ai/src/prepare_dataset.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Configuration des colonnes
# ---------------------------------------------------------------------------

TARGET_COLUMN = "failure_next_24h"

METADATA_COLUMNS = [
    "timestamp",
    "plant_code",
    "plant_name",
    "country",
    "line_code",
    "line_name",
    "machine_code",
    "machine_type",
    "machine_role",
    "risk_level",
    "recommendation",
]

# Colonnes numériques utilisables comme features.
NUMERIC_FEATURES = [
    "temperature_c",
    "vibration_rms",
    "power_kw",
    "cycle_time_s",
    "good_count",
    "scrap_count",
    "scrap_rate",
    "days_since_maintenance",
    "temperature_c_rolling_1h",
    "temperature_c_rolling_6h",
    "vibration_rms_rolling_1h",
    "vibration_rms_rolling_6h",
    "power_kw_rolling_1h",
    "power_kw_rolling_6h",
    "cycle_time_s_rolling_1h",
    "cycle_time_s_rolling_6h",
    "downtime_last_24h_min",
    "hour",
    "day_of_week",
    "is_cnc",
    "is_running",
    "high_temperature_flag",
    "high_vibration_flag",
    "high_power_flag",
    "old_maintenance_flag",
    "cycle_drift_flag",
    "sensor_anomaly_count",
]

# Colonnes catégorielles que l'on encode en one-hot.
CATEGORICAL_FEATURES = [
    "plant_code",
    "line_code",
    "machine_code",
    "machine_type",
    "state",
    "shift",
]

# Colonnes à exclure pour éviter les fuites de données ou les informations non utilisables.
LEAKAGE_OR_EXCLUDED_COLUMNS = [
    "failure_event",
    "failure_next_24h",
    "risk_score_simulated",
    "risk_level",
    "recommendation",
    "downtime_reason",
    "maintenance_event",
    "maintenance_type",
]


# ---------------------------------------------------------------------------
# Fonctions utilitaires
# ---------------------------------------------------------------------------

def ensure_parent_dir(path: Path) -> None:
    """Crée le dossier parent si nécessaire."""
    path.parent.mkdir(parents=True, exist_ok=True)


def to_json_safe_value(value):
    """Convertit les types numpy/pandas en types compatibles JSON."""
    if isinstance(value, (np.integer,)):
        return int(value)

    if isinstance(value, (np.floating,)):
        return float(value)

    if isinstance(value, (np.bool_,)):
        return bool(value)

    if pd.isna(value):
        return None

    return value


def value_counts_as_dict(series: pd.Series) -> Dict[str, int]:
    """Retourne value_counts sous forme compatible JSON."""
    counts = series.value_counts(dropna=False).sort_index()

    result: Dict[str, int] = {}
    for key, value in counts.items():
        result[str(to_json_safe_value(key))] = int(value)

    return result


def validate_input_dataset(df: pd.DataFrame) -> None:
    """
    Vérifie que le dataset contient les colonnes minimales attendues.

    On préfère échouer clairement ici plutôt que découvrir l'erreur au moment
    de l'entraînement.
    """
    required_columns = set([TARGET_COLUMN, "timestamp"] + NUMERIC_FEATURES + CATEGORICAL_FEATURES)
    missing_columns = sorted(required_columns - set(df.columns))

    if missing_columns:
        missing = ", ".join(missing_columns)
        raise ValueError(f"Colonnes manquantes dans le dataset : {missing}")

    if df.empty:
        raise ValueError("Le dataset d'entrée est vide.")

    target_values = set(df[TARGET_COLUMN].dropna().unique().tolist())
    allowed_values = {0, 1, False, True}

    if not target_values.issubset(allowed_values):
        raise ValueError(
            f"La colonne cible {TARGET_COLUMN} doit contenir uniquement 0/1. "
            f"Valeurs trouvées : {target_values}"
        )


def load_dataset(input_path: Path) -> pd.DataFrame:
    """Charge le dataset généré par l'étape précédente."""
    if not input_path.exists():
        raise FileNotFoundError(
            f"Dataset introuvable : {input_path}. "
            "Exécute d'abord : python ai/src/generate_ai_dataset.py"
        )

    df = pd.read_csv(input_path)
    validate_input_dataset(df)

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

    if df["timestamp"].isna().any():
        raise ValueError("Certaines dates dans la colonne timestamp sont invalides.")

    df[TARGET_COLUMN] = df[TARGET_COLUMN].astype(int)

    return df


def clean_feature_values(df: pd.DataFrame) -> pd.DataFrame:
    """
    Applique des contrôles simples avant encodage.

    Le dataset processed est déjà nettoyé par l'étape précédente.
    Ici, on sécurise surtout les valeurs avant modélisation.
    """
    df = df.copy()

    # Valeurs numériques : conversion et imputation par médiane.
    for col in NUMERIC_FEATURES:
        df[col] = pd.to_numeric(df[col], errors="coerce")

        median_value = df[col].median()
        if pd.isna(median_value):
            median_value = 0.0

        df[col] = df[col].fillna(median_value)

    # Valeurs catégorielles : remplacement des valeurs manquantes par UNKNOWN.
    for col in CATEGORICAL_FEATURES:
        df[col] = df[col].fillna("UNKNOWN").astype(str)

    # Sécurisation de quelques bornes réalistes.
    df["temperature_c"] = df["temperature_c"].clip(lower=0, upper=120)
    df["vibration_rms"] = df["vibration_rms"].clip(lower=0, upper=2)
    df["power_kw"] = df["power_kw"].clip(lower=0, upper=50)
    df["cycle_time_s"] = df["cycle_time_s"].clip(lower=0, upper=300)
    df["scrap_rate"] = df["scrap_rate"].clip(lower=0, upper=1)
    df["days_since_maintenance"] = df["days_since_maintenance"].clip(lower=0)

    return df


def build_modeling_dataset(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    """
    Construit le dataset final pour les modèles.

    La sortie contient :
    - des colonnes metadata pour tracer les lignes ;
    - la cible failure_next_24h ;
    - les features numériques ;
    - les features catégorielles encodées en one-hot.
    """
    df = clean_feature_values(df)

    available_metadata_cols = [col for col in METADATA_COLUMNS if col in df.columns]

    metadata_df = df[available_metadata_cols].copy()
    target_df = df[[TARGET_COLUMN]].copy()

    numeric_df = df[NUMERIC_FEATURES].copy()

    categorical_df = pd.get_dummies(
        df[CATEGORICAL_FEATURES],
        columns=CATEGORICAL_FEATURES,
        prefix=CATEGORICAL_FEATURES,
        dtype=int,
    )

    feature_df = pd.concat([numeric_df, categorical_df], axis=1)

    # Sécurité : aucun nom de colonne dupliqué.
    if feature_df.columns.duplicated().any():
        duplicated = feature_df.columns[feature_df.columns.duplicated()].tolist()
        raise ValueError(f"Colonnes features dupliquées : {duplicated}")

    feature_columns = feature_df.columns.tolist()

    modeling_df = pd.concat([metadata_df, target_df, feature_df], axis=1)

    # Tri temporel pour garder une logique industrielle.
    modeling_df = modeling_df.sort_values(["timestamp", "plant_code", "machine_code"]).reset_index(drop=True)

    return modeling_df, feature_columns


def temporal_train_test_split(
    modeling_df: pd.DataFrame,
    train_ratio: float,
) -> Tuple[pd.DataFrame, pd.DataFrame, str]:
    """
    Réalise un train/test split temporel.

    Pourquoi temporel ?
    -------------------
    En maintenance prédictive, il faut éviter d'entraîner le modèle sur des données
    futures pour prédire le passé. Le split temporel est donc plus réaliste qu'un
    split aléatoire.

    Méthode :
    - on trie les timestamps ;
    - les premiers 80% du temps servent à l'entraînement ;
    - les derniers 20% servent au test.
    """
    if not 0.5 <= train_ratio < 1.0:
        raise ValueError("train_ratio doit être compris entre 0.5 et 1.0 exclu.")

    unique_timestamps = modeling_df["timestamp"].drop_duplicates().sort_values().reset_index(drop=True)

    if len(unique_timestamps) < 5:
        raise ValueError("Pas assez de timestamps pour faire un split temporel fiable.")

    cutoff_index = int(len(unique_timestamps) * train_ratio)
    cutoff_index = min(max(cutoff_index, 1), len(unique_timestamps) - 1)

    cutoff_timestamp = unique_timestamps.iloc[cutoff_index]

    train_df = modeling_df[modeling_df["timestamp"] < cutoff_timestamp].copy()
    test_df = modeling_df[modeling_df["timestamp"] >= cutoff_timestamp].copy()

    if train_df.empty or test_df.empty:
        raise ValueError("Le split temporel a produit un train ou un test vide.")

    cutoff_str = str(cutoff_timestamp)

    return train_df, test_df, cutoff_str


def build_preparation_report(
    original_df: pd.DataFrame,
    modeling_df: pd.DataFrame,
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    feature_columns: List[str],
    cutoff_timestamp: str,
) -> Dict[str, object]:
    """Construit un rapport JSON pour la documentation et la soutenance."""
    report = {
        "input_rows": int(len(original_df)),
        "modeling_rows": int(len(modeling_df)),
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "train_ratio_effective": round(len(train_df) / len(modeling_df), 4),
        "test_ratio_effective": round(len(test_df) / len(modeling_df), 4),
        "cutoff_timestamp": cutoff_timestamp,
        "target_column": TARGET_COLUMN,
        "target_distribution_full": value_counts_as_dict(modeling_df[TARGET_COLUMN]),
        "target_distribution_train": value_counts_as_dict(train_df[TARGET_COLUMN]),
        "target_distribution_test": value_counts_as_dict(test_df[TARGET_COLUMN]),
        "risk_level_distribution_full": value_counts_as_dict(modeling_df["risk_level"])
        if "risk_level" in modeling_df.columns
        else {},
        "feature_count": int(len(feature_columns)),
        "numeric_feature_count": int(len(NUMERIC_FEATURES)),
        "categorical_feature_count_before_encoding": int(len(CATEGORICAL_FEATURES)),
        "categorical_features_before_encoding": CATEGORICAL_FEATURES,
        "numeric_features": NUMERIC_FEATURES,
        "excluded_columns": LEAKAGE_OR_EXCLUDED_COLUMNS,
        "feature_columns": feature_columns,
    }

    return report


def save_outputs(
    modeling_df: pd.DataFrame,
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    feature_columns: List[str],
    report: Dict[str, object],
    modeling_output: Path,
    train_output: Path,
    test_output: Path,
    features_output: Path,
    report_output: Path,
) -> None:
    """Sauvegarde les fichiers produits par l'étape de préparation."""
    for path in [modeling_output, train_output, test_output, features_output, report_output]:
        ensure_parent_dir(path)

    modeling_df.to_csv(modeling_output, index=False, encoding="utf-8")
    train_df.to_csv(train_output, index=False, encoding="utf-8")
    test_df.to_csv(test_output, index=False, encoding="utf-8")

    with features_output.open("w", encoding="utf-8") as file:
        json.dump(feature_columns, file, ensure_ascii=False, indent=2)

    with report_output.open("w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)


def print_summary(report: Dict[str, object], output_paths: Dict[str, Path]) -> None:
    """Affiche un résumé clair dans le terminal."""
    print("\nPréparation du dataset terminée avec succès.")

    print("\nFichiers générés :")
    for label, path in output_paths.items():
        print(f"- {label}: {path}")

    print("\nRésumé :")
    print(f"- Lignes input      : {report['input_rows']}")
    print(f"- Lignes modeling   : {report['modeling_rows']}")
    print(f"- Lignes train      : {report['train_rows']}")
    print(f"- Lignes test       : {report['test_rows']}")
    print(f"- Cutoff temporel   : {report['cutoff_timestamp']}")
    print(f"- Nombre de features: {report['feature_count']}")

    print("\nDistribution de la cible complète :")
    print(report["target_distribution_full"])

    print("\nDistribution de la cible train :")
    print(report["target_distribution_train"])

    print("\nDistribution de la cible test :")
    print(report["target_distribution_test"])

    print("\nColonnes exclues pour éviter les fuites :")
    for col in report["excluded_columns"]:
        print(f"- {col}")


def parse_args() -> argparse.Namespace:
    """Définit les paramètres de ligne de commande."""
    parser = argparse.ArgumentParser(
        description="Prepare MECHA AI dataset for machine learning."
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=Path("ai/data/processed/mecha_ai_dataset.csv"),
        help="Input processed dataset generated by generate_ai_dataset.py.",
    )

    parser.add_argument(
        "--modeling-output",
        type=Path,
        default=Path("ai/data/processed/mecha_ai_modeling.csv"),
        help="Output full modeling dataset.",
    )

    parser.add_argument(
        "--train-output",
        type=Path,
        default=Path("ai/data/processed/mecha_ai_train.csv"),
        help="Output train dataset.",
    )

    parser.add_argument(
        "--test-output",
        type=Path,
        default=Path("ai/data/processed/mecha_ai_test.csv"),
        help="Output test dataset.",
    )

    parser.add_argument(
        "--features-output",
        type=Path,
        default=Path("ai/data/processed/feature_columns.json"),
        help="Output JSON file containing model feature columns.",
    )

    parser.add_argument(
        "--report-output",
        type=Path,
        default=Path("ai/data/processed/preparation_report.json"),
        help="Output JSON preparation report.",
    )

    parser.add_argument(
        "--train-ratio",
        type=float,
        default=0.80,
        help="Temporal train ratio.",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    original_df = load_dataset(args.input)

    modeling_df, feature_columns = build_modeling_dataset(original_df)

    train_df, test_df, cutoff_timestamp = temporal_train_test_split(
        modeling_df=modeling_df,
        train_ratio=args.train_ratio,
    )

    report = build_preparation_report(
        original_df=original_df,
        modeling_df=modeling_df,
        train_df=train_df,
        test_df=test_df,
        feature_columns=feature_columns,
        cutoff_timestamp=cutoff_timestamp,
    )

    save_outputs(
        modeling_df=modeling_df,
        train_df=train_df,
        test_df=test_df,
        feature_columns=feature_columns,
        report=report,
        modeling_output=args.modeling_output,
        train_output=args.train_output,
        test_output=args.test_output,
        features_output=args.features_output,
        report_output=args.report_output,
    )

    print_summary(
        report=report,
        output_paths={
            "modeling": args.modeling_output,
            "train": args.train_output,
            "test": args.test_output,
            "features": args.features_output,
            "report": args.report_output,
        },
    )


if __name__ == "__main__":
    main()