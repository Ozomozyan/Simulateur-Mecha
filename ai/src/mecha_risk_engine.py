"""
MSPR 2 MECHA - MECHA Hybrid Risk Engine

Objectif
--------
Ce module contient un moteur de risque hybride conçu pour le cas d'usage
de maintenance prédictive MECHA.

Au lieu d'utiliser uniquement un modèle de machine learning isolé, le moteur combine :

1. un modèle supervisé de prédiction de panne ;
2. un modèle non supervisé de détection d'anomalies ;
3. un index de dégradation métier basé sur les écarts machine ;
4. une fusion finale en score de risque exploitable.

Pourquoi ce moteur ?
--------------------
Dans un contexte industriel réel, les labels de panne sont souvent rares,
incomplets ou bruités. Un modèle supervisé seul peut donc être insuffisant.

Le moteur hybride MECHA permet de combiner :
- la capacité prédictive d'un modèle supervisé ;
- la capacité de détection d'anomalies ;
- une logique métier explicable ;
- des seuils de risque compréhensibles par les équipes maintenance.

Sortie principale
-----------------
Pour chaque machine, le moteur retourne :

- failure_probability ;
- anomaly_score ;
- degradation_index ;
- final_risk_score ;
- risk_level ;
- failure_next_24h ;
- main_factors ;
- recommendation.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier


TARGET_COLUMN = "failure_next_24h"

ENGINE_NAME = "mecha_hybrid_risk_engine"
ENGINE_VERSION = "v1"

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
]

BASELINE_NUMERIC_COLUMNS = [
    "temperature_c",
    "vibration_rms",
    "power_kw",
    "cycle_time_s",
    "scrap_rate",
    "days_since_maintenance",
    "downtime_last_24h_min",
]

TREND_PAIRS = [
    ("temperature_c_rolling_1h", "temperature_c_rolling_6h", "temperature_trend"),
    ("vibration_rms_rolling_1h", "vibration_rms_rolling_6h", "vibration_trend"),
    ("power_kw_rolling_1h", "power_kw_rolling_6h", "power_trend"),
    ("cycle_time_s_rolling_1h", "cycle_time_s_rolling_6h", "cycle_time_trend"),
]

COMPONENT_WEIGHTS = {
    "vibration_deviation": 0.24,
    "temperature_deviation": 0.16,
    "power_deviation": 0.16,
    "cycle_deviation": 0.10,
    "maintenance_age": 0.12,
    "downtime_history": 0.10,
    "sensor_flags": 0.07,
    "trend": 0.05,
}

FACTOR_LABELS = {
    "vibration_deviation": "Vibration above machine baseline",
    "temperature_deviation": "Temperature above machine baseline",
    "power_deviation": "Power consumption above machine baseline",
    "cycle_deviation": "Cycle time drift",
    "maintenance_age": "Maintenance age is high",
    "downtime_history": "Recent downtime detected",
    "sensor_flags": "Multiple abnormal sensor flags",
    "trend": "Recent upward trend detected",
}


@dataclass
class HybridWeights:
    """
    Pondération finale du moteur hybride.

    supervised_weight :
        Importance de la probabilité de panne issue du modèle supervisé.

    anomaly_weight :
        Importance du score d'anomalie.

    degradation_weight :
        Importance de l'index métier de dégradation.
    """

    supervised_weight: float = 0.55
    anomaly_weight: float = 0.25
    degradation_weight: float = 0.20


@dataclass
class RiskThresholds:
    """
    Seuils métier utilisés pour transformer le score final en niveau de risque.
    """

    warning_threshold: float = 0.50
    critical_threshold: float = 0.80


def clamp01(value: float) -> float:
    """Force une valeur entre 0 et 1."""
    if pd.isna(value):
        return 0.0

    return float(max(0.0, min(1.0, value)))


def safe_float(value: Any, default: float = 0.0) -> float:
    """Convertit une valeur en float avec valeur par défaut."""
    try:
        if pd.isna(value):
            return default

        return float(value)
    except (TypeError, ValueError):
        return default


def normalize_score(value: float, low: float, high: float) -> float:
    """
    Normalise une valeur entre 0 et 1 selon deux bornes.

    Si high == low, on retourne 0 pour éviter une division par zéro.
    """
    if high <= low:
        return 0.0

    return clamp01((value - low) / (high - low))


def recommendation_from_level(risk_level: str) -> str:
    """Retourne une recommandation métier simple."""
    if risk_level == "critical":
        return "Plan maintenance inspection within 24 hours"

    if risk_level == "warning":
        return "Monitor machine and inspect during next planned stop"

    return "Continue normal monitoring"


class MechaHybridRiskEngine:
    """
    Moteur hybride de risque pour la maintenance prédictive MECHA.

    Ce moteur combine :
    - RandomForestClassifier pour la probabilité de panne ;
    - IsolationForest pour l'anomalie ;
    - profils de référence par machine ;
    - index de dégradation métier ;
    - score final fusionné.
    """

    def __init__(
        self,
        feature_columns: List[str],
        target_column: str = TARGET_COLUMN,
        random_state: int = 42,
        weights: Optional[HybridWeights] = None,
        thresholds: Optional[RiskThresholds] = None,
    ) -> None:
        self.feature_columns = feature_columns
        self.target_column = target_column
        self.random_state = random_state

        self.weights = weights or HybridWeights()
        self.thresholds = thresholds or RiskThresholds()

        self.supervised_model: Optional[RandomForestClassifier] = None
        self.anomaly_model: Optional[IsolationForest] = None

        self.machine_profiles: Dict[str, Dict[str, Dict[str, float]]] = {}
        self.machine_type_profiles: Dict[str, Dict[str, Dict[str, float]]] = {}
        self.global_profile: Dict[str, Dict[str, float]] = {}

        self.anomaly_low_: float = 0.0
        self.anomaly_high_: float = 1.0

        self.training_metadata: Dict[str, Any] = {}
        self.is_fitted: bool = False

    # ---------------------------------------------------------------------
    # Training
    # ---------------------------------------------------------------------

    def fit(self, train_df: pd.DataFrame) -> "MechaHybridRiskEngine":
        """
        Entraîne les composants du moteur hybride.

        train_df doit contenir :
        - les colonnes features préparées ;
        - la colonne cible failure_next_24h ;
        - idéalement les colonnes metadata plant_code, machine_code, machine_type.
        """
        self._validate_training_dataframe(train_df)

        x_train = self._build_x(train_df)
        y_train = train_df[self.target_column].astype(int)

        self.supervised_model = self._train_supervised_model(x_train, y_train)
        self.anomaly_model = self._train_anomaly_model(x_train, y_train)

        self._fit_anomaly_calibration(x_train)
        self._fit_baseline_profiles(train_df)

        self.training_metadata = {
            "engine_name": ENGINE_NAME,
            "engine_version": ENGINE_VERSION,
            "rows": int(len(train_df)),
            "feature_count": int(len(self.feature_columns)),
            "target_distribution": {
                str(k): int(v)
                for k, v in y_train.value_counts().sort_index().items()
            },
            "weights": asdict(self.weights),
            "thresholds": asdict(self.thresholds),
            "machine_profile_count": len(self.machine_profiles),
            "machine_type_profile_count": len(self.machine_type_profiles),
        }

        self.is_fitted = True

        return self

    def _validate_training_dataframe(self, df: pd.DataFrame) -> None:
        """Vérifie les colonnes nécessaires."""
        missing_features = sorted(set(self.feature_columns) - set(df.columns))
        if missing_features:
            raise ValueError(f"Missing feature columns: {missing_features}")

        if self.target_column not in df.columns:
            raise ValueError(f"Missing target column: {self.target_column}")

        if df.empty:
            raise ValueError("Training dataframe is empty.")

        if df[self.target_column].nunique() < 2:
            raise ValueError(
                "The training target contains only one class. "
                "The hybrid risk engine needs positive and negative examples."
            )

    def _build_x(self, df: pd.DataFrame) -> pd.DataFrame:
        """Construit X avec les colonnes attendues."""
        x = df[self.feature_columns].copy()
        x = x.replace([np.inf, -np.inf], np.nan).fillna(0)
        return x

    def _train_supervised_model(
        self,
        x_train: pd.DataFrame,
        y_train: pd.Series,
    ) -> RandomForestClassifier:
        """
        Entraîne le modèle supervisé.

        Random Forest est utilisé car il est robuste, compatible avec des données
        tabulaires et explicable via les importances de variables.
        """
        model = RandomForestClassifier(
            n_estimators=350,
            max_depth=14,
            min_samples_split=8,
            min_samples_leaf=4,
            class_weight="balanced",
            random_state=self.random_state,
            n_jobs=-1,
        )

        model.fit(x_train, y_train)

        return model

    def _train_anomaly_model(
        self,
        x_train: pd.DataFrame,
        y_train: pd.Series,
    ) -> IsolationForest:
        """
        Entraîne le modèle d'anomalie.

        On entraîne de préférence sur les observations normales, car le but est
        d'apprendre le comportement nominal de la machine.
        """
        normal_mask = y_train == 0

        if normal_mask.sum() >= 50:
            x_fit = x_train[normal_mask]
        else:
            x_fit = x_train

        model = IsolationForest(
            n_estimators=250,
            contamination=0.08,
            random_state=self.random_state,
            n_jobs=-1,
        )

        model.fit(x_fit)

        return model

    def _fit_anomaly_calibration(self, x_train: pd.DataFrame) -> None:
        """
        Calibre la normalisation du score d'anomalie.

        IsolationForest donne un score brut qui n'est pas naturellement entre 0 et 1.
        On utilise les percentiles 5 et 95 pour obtenir un score exploitable.
        """
        if self.anomaly_model is None:
            self.anomaly_low_ = 0.0
            self.anomaly_high_ = 1.0
            return

        raw_scores = -self.anomaly_model.decision_function(x_train)

        self.anomaly_low_ = float(np.percentile(raw_scores, 5))
        self.anomaly_high_ = float(np.percentile(raw_scores, 95))

        if self.anomaly_high_ <= self.anomaly_low_:
            self.anomaly_low_ = float(np.min(raw_scores))
            self.anomaly_high_ = float(np.max(raw_scores))

        if self.anomaly_high_ <= self.anomaly_low_:
            self.anomaly_low_ = 0.0
            self.anomaly_high_ = 1.0

    def _fit_baseline_profiles(self, train_df: pd.DataFrame) -> None:
        """
        Calcule les profils de référence.

        Les profils servent à comparer une machine avec son comportement normal.
        """
        available_columns = [
            col for col in BASELINE_NUMERIC_COLUMNS
            if col in train_df.columns
        ]

        self.global_profile = self._compute_profile(train_df, available_columns)

        if {"plant_code", "machine_code"}.issubset(train_df.columns):
            for group_values, group_df in train_df.groupby(["plant_code", "machine_code"]):
                plant_code, machine_code = group_values
                key = self._machine_key(str(plant_code), str(machine_code))
                self.machine_profiles[key] = self._compute_profile(group_df, available_columns)

        if "machine_type" in train_df.columns:
            for machine_type, group_df in train_df.groupby("machine_type"):
                self.machine_type_profiles[str(machine_type)] = self._compute_profile(
                    group_df,
                    available_columns,
                )

    def _compute_profile(
        self,
        df: pd.DataFrame,
        columns: List[str],
    ) -> Dict[str, Dict[str, float]]:
        """Calcule médiane, quartiles et écart-type pour chaque colonne."""
        profile: Dict[str, Dict[str, float]] = {}

        for col in columns:
            series = pd.to_numeric(df[col], errors="coerce").dropna()

            if series.empty:
                continue

            profile[col] = {
                "median": float(series.median()),
                "q25": float(series.quantile(0.25)),
                "q75": float(series.quantile(0.75)),
                "std": float(series.std(ddof=0)),
            }

        return profile

    # ---------------------------------------------------------------------
    # Prediction
    # ---------------------------------------------------------------------

    def predict_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Retourne les prédictions hybrides pour un DataFrame.

        Le DataFrame doit contenir les feature_columns.
        Les colonnes metadata sont conservées si elles existent.
        """
        self._check_fitted()

        x = self._build_x(df)

        failure_probability = self._predict_failure_probability(x)
        anomaly_score = self._predict_anomaly_score(x)

        degradation_results = [
            self._compute_degradation_for_row(row)
            for _, row in df.iterrows()
        ]

        degradation_index = np.array(
            [item["degradation_index"] for item in degradation_results],
            dtype=float,
        )

        component_rows = [
            item["components"] for item in degradation_results
        ]

        final_risk_score = (
            self.weights.supervised_weight * failure_probability
            + self.weights.anomaly_weight * anomaly_score
            + self.weights.degradation_weight * degradation_index
        )

        final_risk_score = np.array([clamp01(v) for v in final_risk_score], dtype=float)

        prediction_df = self._build_prediction_frame(
            original_df=df,
            failure_probability=failure_probability,
            anomaly_score=anomaly_score,
            degradation_index=degradation_index,
            final_risk_score=final_risk_score,
            component_rows=component_rows,
        )

        return prediction_df

    def predict_one(self, row: Mapping[str, Any]) -> Dict[str, Any]:
        """Prédit le risque pour une seule ligne."""
        df = pd.DataFrame([dict(row)])
        prediction_df = self.predict_dataframe(df)

        return prediction_df.iloc[0].to_dict()

    def _predict_failure_probability(self, x: pd.DataFrame) -> np.ndarray:
        """Retourne la probabilité de panne issue du modèle supervisé."""
        if self.supervised_model is None:
            return np.zeros(len(x), dtype=float)

        probabilities = self.supervised_model.predict_proba(x)

        if probabilities.shape[1] < 2:
            return np.zeros(len(x), dtype=float)

        return probabilities[:, 1].astype(float)

    def _predict_anomaly_score(self, x: pd.DataFrame) -> np.ndarray:
        """
        Retourne le score d'anomalie normalisé entre 0 et 1.
        """
        if self.anomaly_model is None:
            return np.zeros(len(x), dtype=float)

        raw_scores = -self.anomaly_model.decision_function(x)

        normalized = [
            normalize_score(float(score), self.anomaly_low_, self.anomaly_high_)
            for score in raw_scores
        ]

        return np.array(normalized, dtype=float)

    def _compute_degradation_for_row(self, row: pd.Series) -> Dict[str, Any]:
        """
        Calcule l'index de dégradation métier pour une ligne.

        L'index compare les valeurs actuelles avec le profil normal de la machine.
        """
        profile = self._select_profile(row)

        components = {
            "vibration_deviation": self._robust_positive_deviation(row, profile, "vibration_rms"),
            "temperature_deviation": self._robust_positive_deviation(row, profile, "temperature_c"),
            "power_deviation": self._robust_positive_deviation(row, profile, "power_kw"),
            "cycle_deviation": self._robust_positive_deviation(row, profile, "cycle_time_s"),
            "maintenance_age": self._maintenance_score(row, profile),
            "downtime_history": self._downtime_score(row),
            "sensor_flags": self._sensor_flag_score(row),
            "trend": self._trend_score(row),
        }

        weighted_sum = 0.0
        total_weight = 0.0

        for name, weight in COMPONENT_WEIGHTS.items():
            weighted_sum += components.get(name, 0.0) * weight
            total_weight += weight

        degradation_index = weighted_sum / total_weight if total_weight > 0 else 0.0

        return {
            "degradation_index": round(clamp01(degradation_index), 4),
            "components": {
                key: round(clamp01(value), 4)
                for key, value in components.items()
            },
        }

    def _select_profile(self, row: pd.Series) -> Dict[str, Dict[str, float]]:
        """
        Sélectionne le meilleur profil disponible :
        1. profil usine + machine ;
        2. profil type machine ;
        3. profil global.
        """
        plant_code = str(row.get("plant_code", ""))
        machine_code = str(row.get("machine_code", ""))
        machine_type = str(row.get("machine_type", ""))

        machine_key = self._machine_key(plant_code, machine_code)

        if machine_key in self.machine_profiles:
            return self.machine_profiles[machine_key]

        if machine_type in self.machine_type_profiles:
            return self.machine_type_profiles[machine_type]

        return self.global_profile

    def _robust_positive_deviation(
        self,
        row: pd.Series,
        profile: Dict[str, Dict[str, float]],
        column: str,
    ) -> float:
        """
        Calcule un écart positif robuste.

        Si la valeur actuelle est au-dessus du profil normal, le score augmente.
        Si elle est inférieure ou proche du profil normal, le score reste faible.
        """
        value = safe_float(row.get(column), 0.0)
        stats = profile.get(column) or self.global_profile.get(column)

        if not stats:
            return 0.0

        median = safe_float(stats.get("median"), 0.0)
        q25 = safe_float(stats.get("q25"), median)
        q75 = safe_float(stats.get("q75"), median)

        iqr = max(q75 - q25, abs(median) * 0.05, 1e-6)

        # 3 IQR au-dessus de la médiane correspond à un score proche de 1.
        score = (value - median) / (3.0 * iqr)

        return clamp01(score)

    def _maintenance_score(
        self,
        row: pd.Series,
        profile: Dict[str, Dict[str, float]],
    ) -> float:
        """Score lié à l'âge de maintenance."""
        value = safe_float(row.get("days_since_maintenance"), 0.0)

        deviation_score = self._robust_positive_deviation(
            row=row,
            profile=profile,
            column="days_since_maintenance",
        )

        absolute_score = clamp01(value / 120.0)

        return max(deviation_score, absolute_score)

    def _downtime_score(self, row: pd.Series) -> float:
        """Score lié au downtime récent."""
        value = safe_float(row.get("downtime_last_24h_min"), 0.0)

        # 90 minutes d'arrêt sur 24h est considéré comme très élevé pour le prototype.
        return clamp01(value / 90.0)

    def _sensor_flag_score(self, row: pd.Series) -> float:
        """Score basé sur le nombre de flags capteurs."""
        value = safe_float(row.get("sensor_anomaly_count"), 0.0)

        # 5 flags possibles dans le dataset actuel.
        return clamp01(value / 5.0)

    def _trend_score(self, row: pd.Series) -> float:
        """
        Calcule un score de tendance récente.

        Une moyenne 1h supérieure à la moyenne 6h indique une dérive récente.
        """
        scores: List[float] = []

        for short_col, long_col, _ in TREND_PAIRS:
            short_value = safe_float(row.get(short_col), 0.0)
            long_value = safe_float(row.get(long_col), 0.0)

            if long_value <= 0:
                continue

            increase_ratio = (short_value - long_value) / abs(long_value)

            # +12% sur 1h vs 6h donne un score proche de 1.
            scores.append(clamp01(increase_ratio / 0.12))

        if not scores:
            return 0.0

        return float(np.mean(scores))

    def _build_prediction_frame(
        self,
        original_df: pd.DataFrame,
        failure_probability: np.ndarray,
        anomaly_score: np.ndarray,
        degradation_index: np.ndarray,
        final_risk_score: np.ndarray,
        component_rows: List[Dict[str, float]],
    ) -> pd.DataFrame:
        """Construit le DataFrame final de prédiction."""
        available_metadata = [
            col for col in METADATA_COLUMNS
            if col in original_df.columns
        ]

        result = original_df[available_metadata].copy()

        result["model_name"] = ENGINE_NAME
        result["model_version"] = ENGINE_VERSION

        result["failure_probability"] = np.round(failure_probability, 4)
        result["anomaly_score"] = np.round(anomaly_score, 4)
        result["degradation_index"] = np.round(degradation_index, 4)
        result["final_risk_score"] = np.round(final_risk_score, 4)

        result["risk_level"] = [
            self._risk_level_from_score(score)
            for score in final_risk_score
        ]

        result["failure_next_24h"] = [
            bool(score >= self.thresholds.warning_threshold)
            for score in final_risk_score
        ]

        result["recommendation"] = [
            recommendation_from_level(level)
            for level in result["risk_level"]
        ]

        result["main_factors"] = [
            self._main_factors_from_components(components)
            for components in component_rows
        ]

        for component_name in COMPONENT_WEIGHTS:
            result[f"component_{component_name}"] = [
                components.get(component_name, 0.0)
                for components in component_rows
            ]

        return result

    def _risk_level_from_score(self, score: float) -> str:
        """Transforme le score final en niveau métier."""
        if score >= self.thresholds.critical_threshold:
            return "critical"

        if score >= self.thresholds.warning_threshold:
            return "warning"

        return "normal"

    def _main_factors_from_components(
        self,
        components: Dict[str, float],
        max_factors: int = 5,
    ) -> List[str]:
        """Retourne les principaux facteurs explicatifs."""
        sorted_components = sorted(
            components.items(),
            key=lambda item: item[1],
            reverse=True,
        )

        factors: List[str] = []

        for name, score in sorted_components:
            if score < 0.15:
                continue

            label = FACTOR_LABELS.get(name, name)
            factors.append(f"{label} (score={score:.2f})")

            if len(factors) >= max_factors:
                break

        if not factors:
            factors.append("No major abnormal factor detected")

        return factors

    # ---------------------------------------------------------------------
    # Reporting helpers
    # ---------------------------------------------------------------------

    def get_feature_importance_dataframe(self) -> pd.DataFrame:
        """Retourne l'importance des variables du modèle supervisé."""
        if self.supervised_model is None:
            return pd.DataFrame(columns=["feature", "importance"])

        if not hasattr(self.supervised_model, "feature_importances_"):
            return pd.DataFrame(columns=["feature", "importance"])

        importance_df = pd.DataFrame(
            {
                "feature": self.feature_columns,
                "importance": self.supervised_model.feature_importances_,
            }
        ).sort_values("importance", ascending=False)

        return importance_df.reset_index(drop=True)

    def get_metadata(self) -> Dict[str, Any]:
        """Retourne les métadonnées du moteur."""
        return {
            "engine_name": ENGINE_NAME,
            "engine_version": ENGINE_VERSION,
            "target_column": self.target_column,
            "feature_count": len(self.feature_columns),
            "weights": asdict(self.weights),
            "thresholds": asdict(self.thresholds),
            "is_fitted": self.is_fitted,
            "training_metadata": self.training_metadata,
            "anomaly_calibration": {
                "low": self.anomaly_low_,
                "high": self.anomaly_high_,
            },
        }

    # ---------------------------------------------------------------------
    # Utilities
    # ---------------------------------------------------------------------

    def _check_fitted(self) -> None:
        """Vérifie que le moteur a été entraîné."""
        if not self.is_fitted:
            raise ValueError("The MECHA Hybrid Risk Engine is not fitted yet.")

    @staticmethod
    def _machine_key(plant_code: str, machine_code: str) -> str:
        """Construit une clé unique usine + machine."""
        return f"{plant_code}::{machine_code}"


def save_risk_engine(engine: MechaHybridRiskEngine, path: Path) -> None:
    """Sauvegarde le moteur hybride."""
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(engine, path)


def load_risk_engine(path: Path) -> MechaHybridRiskEngine:
    """Charge le moteur hybride."""
    if not path.exists():
        raise FileNotFoundError(f"Risk engine not found: {path}")

    engine = joblib.load(path)

    if not isinstance(engine, MechaHybridRiskEngine):
        raise TypeError("Loaded object is not a MechaHybridRiskEngine.")

    return engine