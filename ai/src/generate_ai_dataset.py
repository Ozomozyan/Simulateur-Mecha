"""
MSPR 2 MECHA - Génération du dataset IA

Objectif
--------
Ce script génère un jeu de données industriel simulé pour le projet MECHA Predict AI.

Le dataset sert à entraîner un modèle de maintenance prédictive capable de prédire
si une machine CNC présente un risque de panne ou de comportement anormal dans
les prochaines 24 heures.

Le script produit deux fichiers :
- ai/data/raw/mecha_ai_raw.csv
- ai/data/processed/mecha_ai_dataset.csv

Pourquoi des données simulées ?
-------------------------------
Le cahier des charges MSPR autorise l'utilisation de données publiques ou simulées.
Dans notre cas, les données sont simulées pour rester cohérentes avec le PoC MECHA
de la MSPR 1 et éviter toute donnée industrielle confidentielle.

Exécution
---------
Depuis la racine du projet :

python ai/src/generate_ai_dataset.py

Optionnel :

python ai/src/generate_ai_dataset.py --days 14 --freq-min 10 --seed 42
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Configuration du contexte MECHA
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Plant:
    plant_code: str
    plant_name: str
    country: str
    line_code: str
    line_name: str


@dataclass(frozen=True)
class Machine:
    machine_code: str
    machine_type: str
    role: str
    base_temperature_c: float
    base_vibration_rms: float
    base_power_kw: float
    base_cycle_time_s: float


PLANTS: List[Plant] = [
    Plant(
        plant_code="PLANT_FR_TLS",
        plant_name="MECHA_FR_Toulouse",
        country="France",
        line_code="LINE_FR_A_PM",
        line_name="Precision Machining A",
    ),
    Plant(
        plant_code="PLANT_ES_ZAZ",
        plant_name="MECHA_ES_Zaragoza",
        country="Spain",
        line_code="LINE_ES_B_PM",
        line_name="Precision Machining B",
    ),
    Plant(
        plant_code="PLANT_FR_LYO",
        plant_name="MECHA_FR_Lyon",
        country="France",
        line_code="LINE_FR_C_PM",
        line_name="Precision Machining C",
    ),
    Plant(
        plant_code="PLANT_FR_LIL",
        plant_name="MECHA_FR_Lille",
        country="France",
        line_code="LINE_FR_D_PM",
        line_name="Precision Machining D",
    ),
    Plant(
        plant_code="PLANT_ES_VLC",
        plant_name="MECHA_ES_Valencia",
        country="Spain",
        line_code="LINE_ES_E_PM",
        line_name="Precision Machining E",
    ),
]


MACHINES: List[Machine] = [
    Machine(
        machine_code="CNC-01",
        machine_type="CNC",
        role="Rough machining",
        base_temperature_c=34.0,
        base_vibration_rms=0.12,
        base_power_kw=5.4,
        base_cycle_time_s=45.0,
    ),
    Machine(
        machine_code="CNC-02",
        machine_type="CNC",
        role="Finishing machining",
        base_temperature_c=36.0,
        base_vibration_rms=0.16,
        base_power_kw=6.0,
        base_cycle_time_s=52.0,
    ),
    Machine(
        machine_code="QC-01",
        machine_type="QC",
        role="Quality control",
        base_temperature_c=28.5,
        base_vibration_rms=0.05,
        base_power_kw=1.2,
        base_cycle_time_s=32.0,
    ),
]


RAW_COLUMNS = [
    "timestamp",
    "plant_code",
    "plant_name",
    "country",
    "line_code",
    "line_name",
    "machine_code",
    "machine_type",
    "machine_role",
    "state",
    "temperature_c",
    "vibration_rms",
    "power_kw",
    "cycle_time_s",
    "good_count",
    "scrap_count",
    "scrap_rate",
    "downtime_event",
    "downtime_reason",
    "maintenance_event",
    "maintenance_type",
    "days_since_maintenance",
    "failure_event",
]


# ---------------------------------------------------------------------------
# Fonctions de simulation
# ---------------------------------------------------------------------------

def planned_production_state(timestamp: pd.Timestamp, rng: np.random.Generator) -> str:
    """
    Détermine l'état général d'une machine selon l'heure.

    Hypothèse métier :
    - MECHA produit sur deux shifts principaux : 06:00-14:00 et 14:00-22:00.
    - La nuit, les machines sont majoritairement IDLE.
    - De petits micro-arrêts peuvent apparaître pendant les shifts.
    """
    hour = timestamp.hour

    if 6 <= hour < 22:
        random_value = rng.random()
        if random_value < 0.925:
            return "RUN"
        if random_value < 0.975:
            return "IDLE"
        return "STOP"

    random_value = rng.random()
    if random_value < 0.85:
        return "IDLE"
    if random_value < 0.95:
        return "RUN"
    return "STOP"


def compute_shift(timestamp: pd.Timestamp) -> str:
    """Retourne le shift métier associé à l'heure."""
    hour = timestamp.hour
    if 6 <= hour < 14:
        return "morning"
    if 14 <= hour < 22:
        return "afternoon"
    return "night"


def scenario_degradation_factor(
    plant_code: str,
    machine_code: str,
    timestamp: pd.Timestamp,
    start_ts: pd.Timestamp,
    total_days: int,
) -> float:
    """
    Crée des scénarios métiers réalistes.

    Scénario principal :
    - Zaragoza / CNC-02 présente des signaux précurseurs de panne :
      vibration, puissance et température montent progressivement.

    Scénario secondaire :
    - Toulouse / CNC-01 présente une dérive progressive, utile pour relier
      maintenance prédictive et qualité produit.
    """
    day_index = (timestamp.normalize() - start_ts.normalize()).days

    # Scénario fort : Zaragoza CNC-02
    if plant_code == "PLANT_ES_ZAZ" and machine_code == "CNC-02":
        # La dégradation augmente après quelques jours, puis devient forte.
        if day_index >= max(3, total_days // 3):
            progress = min(1.0, (day_index - max(3, total_days // 3)) / max(1, total_days // 3))
            return 0.35 + (1.25 * progress)

    # Scénario secondaire : Toulouse CNC-01
    if plant_code == "PLANT_FR_TLS" and machine_code == "CNC-01":
        if day_index >= max(4, total_days // 2):
            progress = min(1.0, (day_index - max(4, total_days // 2)) / max(1, total_days // 3))
            return 0.15 + (0.65 * progress)

    # Les autres machines restent globalement nominales.
    return 0.0


def simulate_days_since_maintenance(
    plant_code: str,
    machine_code: str,
    day_index: int,
    rng: np.random.Generator,
) -> int:
    """
    Simule l'âge de maintenance.

    Pour rendre le scénario IA compréhensible :
    - Zaragoza / CNC-02 a un âge de maintenance élevé.
    - Les autres machines ont un âge plus normal.
    """
    if plant_code == "PLANT_ES_ZAZ" and machine_code == "CNC-02":
        return 62 + day_index

    if plant_code == "PLANT_FR_TLS" and machine_code == "CNC-01":
        return 38 + day_index

    base_age = int(rng.integers(5, 35))
    return base_age + day_index


def simulate_sensor_values(
    machine: Machine,
    state: str,
    degradation_factor: float,
    days_since_maintenance: int,
    timestamp: pd.Timestamp,
    rng: np.random.Generator,
) -> Dict[str, float]:
    """
    Génère température, vibration, puissance et temps de cycle.

    Les valeurs augmentent avec :
    - la dégradation simulée ;
    - l'ancienneté de la maintenance ;
    - le bruit normal des capteurs ;
    - certains pics horaires.
    """
    hour = timestamp.hour

    maintenance_pressure = max(0.0, (days_since_maintenance - 45) / 60)

    daily_wave = np.sin((hour / 24) * 2 * np.pi)
    production_load = 1.0 if state == "RUN" else 0.35 if state == "IDLE" else 0.15

    temperature = (
        machine.base_temperature_c
        + 1.4 * daily_wave
        + 4.2 * degradation_factor
        + 2.0 * maintenance_pressure
        + rng.normal(0, 0.75)
    )

    vibration = (
        machine.base_vibration_rms
        + 0.005 * daily_wave
        + 0.070 * degradation_factor
        + 0.020 * maintenance_pressure
        + rng.normal(0, 0.010)
    )

    power = (
        machine.base_power_kw * production_load
        + 0.35 * daily_wave
        + 1.25 * degradation_factor
        + 0.65 * maintenance_pressure
        + rng.normal(0, 0.25)
    )

    cycle_time = (
        machine.base_cycle_time_s
        + 3.0 * degradation_factor
        + 2.0 * maintenance_pressure
        + rng.normal(0, 1.8)
    )

    if state == "STOP":
        power *= 0.18
        cycle_time = 0.0

    if state == "IDLE":
        cycle_time = 0.0

    # Quelques pics plus visibles pour le scénario Zaragoza CNC-02.
    if degradation_factor > 0.9 and hour in {9, 15, 20}:
        temperature += 2.2
        vibration += 0.035
        power += 0.85

    return {
        "temperature_c": round(max(15.0, temperature), 2),
        "vibration_rms": round(max(0.0, vibration), 4),
        "power_kw": round(max(0.0, power), 2),
        "cycle_time_s": round(max(0.0, cycle_time), 2),
    }


def simulate_production_counts(
    machine: Machine,
    state: str,
    degradation_factor: float,
    rng: np.random.Generator,
) -> Dict[str, float]:
    """
    Simule la production et les rebuts.

    Les machines CNC produisent des pièces.
    Le poste QC contrôle plutôt qu'il ne produit directement.
    """
    if state != "RUN":
        return {
            "good_count": 0,
            "scrap_count": 0,
            "scrap_rate": 0.0,
        }

    if machine.machine_type == "QC":
        good_count = int(rng.integers(4, 12))
    else:
        good_count = int(rng.integers(8, 24))

    base_scrap_probability = 0.006 if machine.machine_type == "CNC" else 0.003
    scrap_probability = min(0.18, base_scrap_probability + (0.028 * degradation_factor))

    scrap_count = int(rng.binomial(max(good_count, 1), scrap_probability))
    total = good_count + scrap_count
    scrap_rate = scrap_count / total if total > 0 else 0.0

    return {
        "good_count": good_count,
        "scrap_count": scrap_count,
        "scrap_rate": round(scrap_rate, 4),
    }


def simulate_events(
    plant_code: str,
    machine_code: str,
    state: str,
    degradation_factor: float,
    timestamp: pd.Timestamp,
    rng: np.random.Generator,
) -> Dict[str, object]:
    """
    Simule les événements d'arrêt, maintenance et panne.

    Important :
    - failure_event n'est pas une feature utilisée par le modèle.
    - C'est un signal de vérité terrain simulé pour construire le label
      failure_next_24h.
    """
    downtime_event = False
    downtime_reason = "NONE"
    maintenance_event = False
    maintenance_type = "NONE"
    failure_event = False

    if state == "STOP":
        downtime_event = True

        if degradation_factor > 0.75:
            downtime_reason = rng.choice(
                ["OVERTEMP", "LUBE_ALARM", "MECH_FAULT", "UNPLANNED_STOP"],
                p=[0.25, 0.25, 0.35, 0.15],
            )
        else:
            downtime_reason = rng.choice(
                ["MICRO_STOP", "CHANGEOVER", "MINOR_BLOCKAGE"],
                p=[0.50, 0.30, 0.20],
            )

    # Les arrêts graves deviennent des événements de panne simulés.
    if downtime_reason in {"OVERTEMP", "LUBE_ALARM", "MECH_FAULT", "UNPLANNED_STOP"}:
        if rng.random() < min(0.85, 0.20 + degradation_factor * 0.45):
            failure_event = True

    # Maintenance corrective parfois après un défaut sérieux.
    if failure_event and rng.random() < 0.35:
        maintenance_event = True
        maintenance_type = "CORRECTIVE"

    # Maintenance préventive rare.
    if not maintenance_event and timestamp.hour == 6 and rng.random() < 0.002:
        maintenance_event = True
        maintenance_type = "PREVENTIVE"

    return {
        "downtime_event": downtime_event,
        "downtime_reason": downtime_reason,
        "maintenance_event": maintenance_event,
        "maintenance_type": maintenance_type,
        "failure_event": failure_event,
    }


def inject_raw_data_quality_issues(
    df: pd.DataFrame,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """
    Injecte volontairement quelques imperfections dans le fichier brut.

    Objectif pédagogique :
    montrer que le fichier raw n'est pas utilisé directement et qu'une phase
    de préparation est nécessaire avant l'apprentissage.
    """
    df = df.copy()

    if len(df) == 0:
        return df

    n_missing = max(1, int(len(df) * 0.002))
    missing_indices = rng.choice(df.index.to_numpy(), size=n_missing, replace=False)
    df.loc[missing_indices, "temperature_c"] = np.nan

    n_outliers = max(1, int(len(df) * 0.001))
    outlier_indices = rng.choice(df.index.to_numpy(), size=n_outliers, replace=False)
    df.loc[outlier_indices, "vibration_rms"] = df.loc[outlier_indices, "vibration_rms"] * 4

    n_negative_power = max(1, int(len(df) * 0.0005))
    negative_indices = rng.choice(df.index.to_numpy(), size=n_negative_power, replace=False)
    df.loc[negative_indices, "power_kw"] = -1.0

    return df


# ---------------------------------------------------------------------------
# Construction du dataset
# ---------------------------------------------------------------------------

def generate_raw_dataset(
    days: int,
    freq_min: int,
    seed: int,
) -> pd.DataFrame:
    """Génère le fichier brut simulé."""
    rng = np.random.default_rng(seed)

    start_ts = pd.Timestamp("2026-01-01 00:00:00")
    periods = int((days * 24 * 60) / freq_min)

    timestamps = pd.date_range(
        start=start_ts,
        periods=periods,
        freq=f"{freq_min}min",
    )

    rows: List[Dict[str, object]] = []

    for timestamp in timestamps:
        day_index = (timestamp.normalize() - start_ts.normalize()).days

        for plant in PLANTS:
            for machine in MACHINES:
                state = planned_production_state(timestamp, rng)

                degradation_factor = scenario_degradation_factor(
                    plant_code=plant.plant_code,
                    machine_code=machine.machine_code,
                    timestamp=timestamp,
                    start_ts=start_ts,
                    total_days=days,
                )

                days_since_maintenance = simulate_days_since_maintenance(
                    plant_code=plant.plant_code,
                    machine_code=machine.machine_code,
                    day_index=day_index,
                    rng=rng,
                )

                sensors = simulate_sensor_values(
                    machine=machine,
                    state=state,
                    degradation_factor=degradation_factor,
                    days_since_maintenance=days_since_maintenance,
                    timestamp=timestamp,
                    rng=rng,
                )

                production = simulate_production_counts(
                    machine=machine,
                    state=state,
                    degradation_factor=degradation_factor,
                    rng=rng,
                )

                events = simulate_events(
                    plant_code=plant.plant_code,
                    machine_code=machine.machine_code,
                    state=state,
                    degradation_factor=degradation_factor,
                    timestamp=timestamp,
                    rng=rng,
                )

                rows.append(
                    {
                        "timestamp": timestamp,
                        "plant_code": plant.plant_code,
                        "plant_name": plant.plant_name,
                        "country": plant.country,
                        "line_code": plant.line_code,
                        "line_name": plant.line_name,
                        "machine_code": machine.machine_code,
                        "machine_type": machine.machine_type,
                        "machine_role": machine.role,
                        "state": state,
                        **sensors,
                        **production,
                        **events,
                        "days_since_maintenance": days_since_maintenance,
                    }
                )

    raw_df = pd.DataFrame(rows, columns=RAW_COLUMNS)
    raw_df = inject_raw_data_quality_issues(raw_df, rng)

    return raw_df


def clean_raw_dataset(raw_df: pd.DataFrame) -> pd.DataFrame:
    """
    Nettoie les données brutes.

    Règles simples :
    - timestamp converti au format datetime ;
    - température manquante imputée par médiane groupe machine ;
    - puissance négative remise à 0 ;
    - vibration aberrante plafonnée ;
    - valeurs numériques arrondies.
    """
    df = raw_df.copy()

    df["timestamp"] = pd.to_datetime(df["timestamp"])

    group_keys = ["plant_code", "machine_code"]

    df["temperature_c"] = df.groupby(group_keys)["temperature_c"].transform(
        lambda s: s.fillna(s.median())
    )
    df["temperature_c"] = df["temperature_c"].fillna(df["temperature_c"].median())

    df["power_kw"] = df["power_kw"].clip(lower=0)
    df["vibration_rms"] = df["vibration_rms"].clip(lower=0, upper=0.75)
    df["cycle_time_s"] = df["cycle_time_s"].clip(lower=0, upper=120)

    numeric_cols = [
        "temperature_c",
        "vibration_rms",
        "power_kw",
        "cycle_time_s",
        "scrap_rate",
    ]

    for col in numeric_cols:
        df[col] = df[col].round(4)

    return df


def add_features_and_labels(
    cleaned_df: pd.DataFrame,
    freq_min: int,
) -> pd.DataFrame:
    """
    Ajoute les variables nécessaires à l'apprentissage.

    Variables créées :
    - moyennes glissantes 1h ;
    - moyennes glissantes 6h ;
    - downtime_last_24h_min ;
    - sensor_anomaly_count ;
    - target failure_next_24h ;
    - risk_score_simulated ;
    - risk_level.
    """
    df = cleaned_df.copy()
    df = df.sort_values(["plant_code", "machine_code", "timestamp"]).reset_index(drop=True)

    group_keys = ["plant_code", "machine_code"]
    window_1h = max(1, int(60 / freq_min))
    window_6h = max(1, int(360 / freq_min))
    window_24h = max(1, int((24 * 60) / freq_min))

    rolling_cols = ["temperature_c", "vibration_rms", "power_kw", "cycle_time_s"]

    for col in rolling_cols:
        df[f"{col}_rolling_1h"] = (
            df.groupby(group_keys)[col]
            .transform(lambda s: s.rolling(window=window_1h, min_periods=1).mean())
            .round(4)
        )
        df[f"{col}_rolling_6h"] = (
            df.groupby(group_keys)[col]
            .transform(lambda s: s.rolling(window=window_6h, min_periods=1).mean())
            .round(4)
        )

    df["downtime_event_int"] = df["downtime_event"].astype(int)

    df["downtime_last_24h_min"] = (
        df.groupby(group_keys)["downtime_event_int"]
        .transform(lambda s: s.rolling(window=window_24h, min_periods=1).sum() * freq_min)
        .round(2)
    )

    df["hour"] = df["timestamp"].dt.hour
    df["day_of_week"] = df["timestamp"].dt.dayofweek
    df["shift"] = df["timestamp"].apply(compute_shift)

    df["is_cnc"] = (df["machine_type"] == "CNC").astype(int)
    df["is_running"] = (df["state"] == "RUN").astype(int)

    df["high_temperature_flag"] = (df["temperature_c"] >= 40).astype(int)
    df["high_vibration_flag"] = (df["vibration_rms"] >= 0.25).astype(int)
    df["high_power_flag"] = (df["power_kw"] >= 7.2).astype(int)
    df["old_maintenance_flag"] = (df["days_since_maintenance"] >= 60).astype(int)
    df["cycle_drift_flag"] = (
        (df["cycle_time_s"] > 0)
        & (df["cycle_time_s_rolling_1h"] >= df["cycle_time_s_rolling_6h"] * 1.08)
    ).astype(int)

    df["sensor_anomaly_count"] = (
        df["high_temperature_flag"]
        + df["high_vibration_flag"]
        + df["high_power_flag"]
        + df["old_maintenance_flag"]
        + df["cycle_drift_flag"]
    )

    # Target : failure_next_24h.
    # On regarde dans le futur pour créer le label pédagogique.
    # Cette colonne est la vérité terrain simulée et ne sera pas utilisée comme feature.
    df["failure_event_int"] = df["failure_event"].astype(int)

    def future_max_failure(series: pd.Series) -> pd.Series:
        reversed_series = series.iloc[::-1]
        future_roll = reversed_series.rolling(window=window_24h, min_periods=1).max()
        return future_roll.iloc[::-1]

    df["failure_next_24h"] = (
        df.groupby(group_keys)["failure_event_int"]
        .transform(future_max_failure)
        .fillna(0)
        .astype(int)
    )

    # Score simulé de risque, utile pour expliquer le dataset et produire un niveau métier.
    # Ce n'est pas le score du modèle final, mais une règle métier de génération du dataset.
    df["risk_score_simulated"] = (
        0.20 * df["high_temperature_flag"]
        + 0.25 * df["high_vibration_flag"]
        + 0.18 * df["high_power_flag"]
        + 0.17 * df["old_maintenance_flag"]
        + 0.10 * df["cycle_drift_flag"]
        + 0.10 * (df["downtime_last_24h_min"] > 20).astype(int)
    ).clip(0, 1)

    df["risk_score_simulated"] = df["risk_score_simulated"].round(4)

    def to_risk_level(row: pd.Series) -> str:
        if row["failure_next_24h"] == 1 or row["risk_score_simulated"] >= 0.75:
            return "critical"
        if row["risk_score_simulated"] >= 0.45:
            return "warning"
        return "normal"

    df["risk_level"] = df.apply(to_risk_level, axis=1)

    # Recommendation métier simple pour le guide utilisateur.
    def to_recommendation(row: pd.Series) -> str:
        if row["risk_level"] == "critical":
            return "Plan maintenance inspection within 24 hours"
        if row["risk_level"] == "warning":
            return "Monitor machine and inspect during next planned stop"
        return "Continue normal monitoring"

    df["recommendation"] = df.apply(to_recommendation, axis=1)

    # Colonnes inutiles pour le dataset processed.
    df = df.drop(columns=["downtime_event_int", "failure_event_int"])

    return df


def save_dataset(
    raw_df: pd.DataFrame,
    processed_df: pd.DataFrame,
    raw_path: Path,
    processed_path: Path,
) -> None:
    """Sauvegarde les fichiers CSV."""
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    processed_path.parent.mkdir(parents=True, exist_ok=True)

    raw_df.to_csv(raw_path, index=False, encoding="utf-8")
    processed_df.to_csv(processed_path, index=False, encoding="utf-8")


def print_summary(processed_df: pd.DataFrame, raw_path: Path, processed_path: Path) -> None:
    """Affiche un résumé pour vérifier rapidement le résultat."""
    print("\nDataset MECHA généré avec succès.")
    print(f"Raw file       : {raw_path}")
    print(f"Processed file : {processed_path}")

    print("\nDimensions processed:")
    print(f"Rows    : {len(processed_df)}")
    print(f"Columns : {len(processed_df.columns)}")

    print("\nTarget distribution failure_next_24h:")
    print(processed_df["failure_next_24h"].value_counts(dropna=False).sort_index())

    print("\nRisk level distribution:")
    print(processed_df["risk_level"].value_counts(dropna=False))

    print("\nTop risky machines:")
    risky = (
        processed_df[processed_df["risk_level"] == "critical"]
        .groupby(["plant_code", "machine_code"])
        .size()
        .sort_values(ascending=False)
        .head(10)
    )
    print(risky if not risky.empty else "No critical machine found")

    print("\nSample rows:")
    print(processed_df.head(5).to_string(index=False))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate MECHA AI predictive maintenance dataset."
    )

    parser.add_argument(
        "--days",
        type=int,
        default=14,
        help="Number of simulated days.",
    )
    parser.add_argument(
        "--freq-min",
        type=int,
        default=10,
        help="Telemetry frequency in minutes.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility.",
    )
    parser.add_argument(
        "--raw-output",
        type=Path,
        default=Path("ai/data/raw/mecha_ai_raw.csv"),
        help="Path for raw CSV output.",
    )
    parser.add_argument(
        "--processed-output",
        type=Path,
        default=Path("ai/data/processed/mecha_ai_dataset.csv"),
        help="Path for processed CSV output.",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.days < 3:
        raise ValueError("--days must be at least 3 to create useful scenarios.")

    if args.freq_min <= 0:
        raise ValueError("--freq-min must be positive.")

    raw_df = generate_raw_dataset(
        days=args.days,
        freq_min=args.freq_min,
        seed=args.seed,
    )

    cleaned_df = clean_raw_dataset(raw_df)

    processed_df = add_features_and_labels(
        cleaned_df=cleaned_df,
        freq_min=args.freq_min,
    )

    save_dataset(
        raw_df=raw_df,
        processed_df=processed_df,
        raw_path=args.raw_output,
        processed_path=args.processed_output,
    )

    print_summary(
        processed_df=processed_df,
        raw_path=args.raw_output,
        processed_path=args.processed_output,
    )


if __name__ == "__main__":
    main()