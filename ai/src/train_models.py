"""
MSPR 2 MECHA - Entraînement et évaluation des modèles IA

Objectif
--------
Ce script entraîne plusieurs approches pour le cas d'usage de maintenance prédictive MECHA.

Le modèle doit prédire la cible :

    failure_next_24h

Cette cible indique si une machine présente un risque d'événement critique dans les prochaines
24 heures.

Modèles entraînés / évalués
---------------------------
1. Baseline métier basée sur des règles simples.
2. Isolation Forest pour la détection d'anomalies sans labels.
3. Random Forest Classifier.
4. Gradient Boosting Classifier.

Entrées
-------
ai/data/processed/mecha_ai_train.csv
ai/data/processed/mecha_ai_test.csv
ai/data/processed/feature_columns.json

Sorties
-------
ai/models/baseline_metrics.json
ai/models/isolation_forest_model.joblib
ai/models/random_forest_model.joblib
ai/models/gradient_boosting_model.joblib
ai/models/best_model.joblib
ai/models/model_report.json
ai/models/model_comparison.csv
ai/models/confusion_matrix_best_model.png
ai/models/feature_importance_random_forest.png
ai/models/feature_importance_best_model.csv

Exécution
---------
Depuis la racine du projet :

python ai/src/train_models.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, IsolationForest, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.utils.class_weight import compute_sample_weight


TARGET_COLUMN = "failure_next_24h"

MODEL_METADATA = {
    "project": "MSPR 2 MECHA",
    "use_case": "Predictive maintenance",
    "target": TARGET_COLUMN,
    "main_business_goal": "Predict machine risk in the next 24 hours",
    "model_version": "v1",
}


BASELINE_FEATURES = [
    "high_temperature_flag",
    "high_vibration_flag",
    "high_power_flag",
    "old_maintenance_flag",
    "cycle_drift_flag",
    "sensor_anomaly_count",
    "downtime_last_24h_min",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def ensure_parent_dir(path: Path) -> None:
    """Crée le dossier parent si nécessaire."""
    path.parent.mkdir(parents=True, exist_ok=True)


def load_json(path: Path):
    """Charge un fichier JSON."""
    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {path}")

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(data: Dict[str, object], path: Path) -> None:
    """Sauvegarde un dictionnaire JSON."""
    ensure_parent_dir(path)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def save_dataframe(df: pd.DataFrame, path: Path) -> None:
    """Sauvegarde un DataFrame CSV."""
    ensure_parent_dir(path)
    df.to_csv(path, index=False, encoding="utf-8")


def load_train_test(
    train_path: Path,
    test_path: Path,
    features_path: Path,
) -> Tuple[pd.DataFrame, pd.DataFrame, List[str]]:
    """Charge les datasets train/test et la liste des features."""
    if not train_path.exists():
        raise FileNotFoundError(
            f"Fichier train introuvable : {train_path}. "
            "Exécute d'abord : python ai/src/prepare_dataset.py"
        )

    if not test_path.exists():
        raise FileNotFoundError(
            f"Fichier test introuvable : {test_path}. "
            "Exécute d'abord : python ai/src/prepare_dataset.py"
        )

    train_df = pd.read_csv(train_path)
    test_df = pd.read_csv(test_path)
    feature_columns = load_json(features_path)

    missing_train = sorted(set(feature_columns + [TARGET_COLUMN]) - set(train_df.columns))
    missing_test = sorted(set(feature_columns + [TARGET_COLUMN]) - set(test_df.columns))

    if missing_train:
        raise ValueError(f"Colonnes manquantes dans train : {missing_train}")

    if missing_test:
        raise ValueError(f"Colonnes manquantes dans test : {missing_test}")

    train_df[TARGET_COLUMN] = train_df[TARGET_COLUMN].astype(int)
    test_df[TARGET_COLUMN] = test_df[TARGET_COLUMN].astype(int)

    return train_df, test_df, feature_columns


def split_xy(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    feature_columns: List[str],
) -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame, pd.Series]:
    """Sépare X/y pour train et test."""
    x_train = train_df[feature_columns].copy()
    y_train = train_df[TARGET_COLUMN].copy()

    x_test = test_df[feature_columns].copy()
    y_test = test_df[TARGET_COLUMN].copy()

    # Sécurité supplémentaire : aucun NaN dans les features.
    x_train = x_train.replace([np.inf, -np.inf], np.nan).fillna(0)
    x_test = x_test.replace([np.inf, -np.inf], np.nan).fillna(0)

    return x_train, y_train, x_test, y_test


def safe_auc(y_true: pd.Series, y_score: Optional[np.ndarray]) -> Optional[float]:
    """Calcule l'AUC seulement si les deux classes existent."""
    if y_score is None:
        return None

    if len(set(y_true.tolist())) < 2:
        return None

    try:
        return round(float(roc_auc_score(y_true, y_score)), 4)
    except ValueError:
        return None


def evaluate_predictions(
    model_name: str,
    y_true: pd.Series,
    y_pred: np.ndarray,
    y_score: Optional[np.ndarray] = None,
) -> Dict[str, object]:
    """Calcule les métriques principales de classification."""
    metrics = {
        "model_name": model_name,
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": safe_auc(y_true, y_score),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
        "positive_predictions": int(np.sum(y_pred)),
        "total_predictions": int(len(y_pred)),
    }

    return metrics


def select_best_model(metrics_list: List[Dict[str, object]]) -> Dict[str, object]:
    """
    Sélectionne le meilleur modèle.

    Règle :
    - priorité au F1-score ;
    - en cas d'égalité, priorité au recall ;
    - ensuite précision.

    Pourquoi ?
    ----------
    En maintenance prédictive, rater une machine à risque peut être plus coûteux qu'une
    alerte supplémentaire. Le recall reste donc très important.
    """
    sorted_models = sorted(
        metrics_list,
        key=lambda item: (
            float(item.get("f1_score", 0)),
            float(item.get("recall", 0)),
            float(item.get("precision", 0)),
        ),
        reverse=True,
    )

    return sorted_models[0]


# ---------------------------------------------------------------------------
# Baseline métier
# ---------------------------------------------------------------------------

def baseline_rule_predict(x: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
    """
    Baseline métier simple.

    La machine est classée à risque si plusieurs signaux faibles sont présents :
    - vibration haute ;
    - température haute ;
    - puissance haute ;
    - maintenance ancienne ;
    - dérive cycle ;
    - downtime récent.

    Cette baseline sert de comparaison.
    Le modèle IA doit idéalement faire mieux que cette logique simple.
    """
    missing = [col for col in BASELINE_FEATURES if col not in x.columns]
    if missing:
        raise ValueError(f"Features baseline manquantes : {missing}")

    rule_score = (
        0.22 * x["high_temperature_flag"]
        + 0.25 * x["high_vibration_flag"]
        + 0.20 * x["high_power_flag"]
        + 0.15 * x["old_maintenance_flag"]
        + 0.10 * x["cycle_drift_flag"]
        + 0.05 * (x["sensor_anomaly_count"] >= 2).astype(int)
        + 0.03 * (x["downtime_last_24h_min"] >= 20).astype(int)
    )

    y_pred = (rule_score >= 0.45).astype(int).to_numpy()
    y_score = rule_score.clip(0, 1).to_numpy()

    return y_pred, y_score


# ---------------------------------------------------------------------------
# Isolation Forest
# ---------------------------------------------------------------------------

def train_isolation_forest(
    x_train: pd.DataFrame,
    y_train: pd.Series,
    random_state: int,
) -> IsolationForest:
    """
    Entraîne un Isolation Forest.

    Dans un vrai contexte industriel, les labels de panne sont souvent rares ou incomplets.
    L'Isolation Forest permet de détecter des comportements atypiques sans dépendre
    totalement de labels fiables.

    Si suffisamment de données normales existent, on entraîne sur les points normaux.
    Sinon, on entraîne sur tout le train.
    """
    normal_mask = y_train == 0

    if normal_mask.sum() >= 50:
        x_fit = x_train[normal_mask]
    else:
        x_fit = x_train

    model = IsolationForest(
        n_estimators=200,
        contamination=0.08,
        random_state=random_state,
        n_jobs=-1,
    )

    model.fit(x_fit)

    return model


def isolation_forest_predict(
    model: IsolationForest,
    x_test: pd.DataFrame,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Convertit la sortie Isolation Forest en prédiction binaire.

    sklearn retourne :
    - 1 pour normal ;
    - -1 pour anomalie.

    Nous transformons :
    - normal -> 0 ;
    - anomalie -> 1.
    """
    raw_pred = model.predict(x_test)
    y_pred = (raw_pred == -1).astype(int)

    # decision_function : plus c'est petit, plus c'est anomal.
    anomaly_score = -model.decision_function(x_test)

    # Normalisation simple 0-1 pour reporting.
    min_score = float(np.min(anomaly_score))
    max_score = float(np.max(anomaly_score))

    if max_score == min_score:
        y_score = np.zeros_like(anomaly_score)
    else:
        y_score = (anomaly_score - min_score) / (max_score - min_score)

    return y_pred, y_score


# ---------------------------------------------------------------------------
# Modèles supervisés
# ---------------------------------------------------------------------------

def train_random_forest(
    x_train: pd.DataFrame,
    y_train: pd.Series,
    random_state: int,
) -> RandomForestClassifier:
    """Entraîne un Random Forest supervisé."""
    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=12,
        min_samples_split=8,
        min_samples_leaf=4,
        class_weight="balanced",
        random_state=random_state,
        n_jobs=-1,
    )

    model.fit(x_train, y_train)

    return model


def train_gradient_boosting(
    x_train: pd.DataFrame,
    y_train: pd.Series,
    random_state: int,
) -> GradientBoostingClassifier:
    """
    Entraîne un Gradient Boosting supervisé.

    Ce modèle représente une famille de modèles souvent performante sur données tabulaires.
    Il reste plus simple à installer qu'un XGBoost ou LightGBM pour un prototype étudiant.
    """
    sample_weight = compute_sample_weight(class_weight="balanced", y=y_train)

    model = GradientBoostingClassifier(
        n_estimators=180,
        learning_rate=0.05,
        max_depth=3,
        random_state=random_state,
    )

    model.fit(x_train, y_train, sample_weight=sample_weight)

    return model


def predict_proba_positive(model, x_test: pd.DataFrame) -> Optional[np.ndarray]:
    """Retourne la probabilité de la classe positive si disponible."""
    if not hasattr(model, "predict_proba"):
        return None

    probabilities = model.predict_proba(x_test)

    if probabilities.shape[1] < 2:
        return None

    return probabilities[:, 1]


# ---------------------------------------------------------------------------
# Visualisations
# ---------------------------------------------------------------------------

def plot_confusion_matrix(
    matrix: List[List[int]],
    model_name: str,
    output_path: Path,
) -> None:
    """Crée une image simple de matrice de confusion."""
    ensure_parent_dir(output_path)

    cm = np.array(matrix)

    fig, ax = plt.subplots(figsize=(5, 4))
    image = ax.imshow(cm)

    ax.set_title(f"Confusion matrix - {model_name}")
    ax.set_xlabel("Predicted label")
    ax.set_ylabel("True label")

    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(["No risk", "Risk"])
    ax.set_yticklabels(["No risk", "Risk"])

    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center")

    fig.colorbar(image, ax=ax)
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def save_feature_importance(
    model,
    feature_columns: List[str],
    csv_output: Path,
    png_output: Optional[Path] = None,
    top_n: int = 20,
) -> pd.DataFrame:
    """Sauvegarde l'importance des variables si le modèle la fournit."""
    if not hasattr(model, "feature_importances_"):
        importance_df = pd.DataFrame(
            columns=["feature", "importance"]
        )
        save_dataframe(importance_df, csv_output)
        return importance_df

    importance_df = pd.DataFrame(
        {
            "feature": feature_columns,
            "importance": model.feature_importances_,
        }
    ).sort_values("importance", ascending=False)

    save_dataframe(importance_df, csv_output)

    if png_output is not None:
        ensure_parent_dir(png_output)

        top_df = importance_df.head(top_n).iloc[::-1]

        fig, ax = plt.subplots(figsize=(8, 6))
        ax.barh(top_df["feature"], top_df["importance"])
        ax.set_title("Top feature importance")
        ax.set_xlabel("Importance")
        ax.set_ylabel("Feature")
        fig.tight_layout()
        fig.savefig(png_output, dpi=150)
        plt.close(fig)

    return importance_df


# ---------------------------------------------------------------------------
# Rapport métier
# ---------------------------------------------------------------------------

def build_business_interpretation(
    best_model_name: str,
    best_metrics: Dict[str, object],
    comparison_df: pd.DataFrame,
) -> Dict[str, object]:
    """Construit une interprétation simple pour la documentation."""
    recall = float(best_metrics.get("recall", 0))
    precision = float(best_metrics.get("precision", 0))
    f1 = float(best_metrics.get("f1_score", 0))

    interpretation = {
        "selected_model": best_model_name,
        "why_this_model": (
            "Le modèle sélectionné présente le meilleur compromis entre F1-score, recall et précision. "
            "Dans un contexte de maintenance prédictive, le recall est particulièrement important car "
            "il mesure la capacité à détecter les machines réellement à risque."
        ),
        "business_reading": (
            f"Le modèle sélectionné obtient un recall de {recall:.2f}, une précision de {precision:.2f} "
            f"et un F1-score de {f1:.2f} sur la période de test simulée."
        ),
        "important_warning": (
            "Ces résultats sont obtenus sur des données simulées. Ils démontrent la faisabilité technique "
            "du prototype, mais ne remplacent pas une validation terrain sur données réelles."
        ),
        "model_comparison_summary": comparison_df.to_dict(orient="records"),
    }

    return interpretation


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Train and evaluate MECHA predictive maintenance models."
    )

    parser.add_argument(
        "--train",
        type=Path,
        default=Path("ai/data/processed/mecha_ai_train.csv"),
        help="Path to train dataset.",
    )

    parser.add_argument(
        "--test",
        type=Path,
        default=Path("ai/data/processed/mecha_ai_test.csv"),
        help="Path to test dataset.",
    )

    parser.add_argument(
        "--features",
        type=Path,
        default=Path("ai/data/processed/feature_columns.json"),
        help="Path to feature columns JSON.",
    )

    parser.add_argument(
        "--models-dir",
        type=Path,
        default=Path("ai/models"),
        help="Directory where models and reports are saved.",
    )

    parser.add_argument(
        "--random-state",
        type=int,
        default=42,
        help="Random seed.",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    train_df, test_df, feature_columns = load_train_test(
        train_path=args.train,
        test_path=args.test,
        features_path=args.features,
    )

    x_train, y_train, x_test, y_test = split_xy(
        train_df=train_df,
        test_df=test_df,
        feature_columns=feature_columns,
    )

    if y_train.nunique() < 2:
        raise ValueError(
            "Le dataset train contient une seule classe. "
            "Regénère plus de données ou ajuste la simulation pour avoir des exemples positifs et négatifs."
        )

    models_dir = args.models_dir
    models_dir.mkdir(parents=True, exist_ok=True)

    metrics_list: List[Dict[str, object]] = []
    trained_models: Dict[str, object] = {}

    # -----------------------------------------------------------------------
    # 1. Baseline métier
    # -----------------------------------------------------------------------
    baseline_pred, baseline_score = baseline_rule_predict(x_test)
    baseline_metrics = evaluate_predictions(
        model_name="business_rules_baseline",
        y_true=y_test,
        y_pred=baseline_pred,
        y_score=baseline_score,
    )
    metrics_list.append(baseline_metrics)

    save_json(
        data=baseline_metrics,
        path=models_dir / "baseline_metrics.json",
    )

    # -----------------------------------------------------------------------
    # 2. Isolation Forest
    # -----------------------------------------------------------------------
    isolation_model = train_isolation_forest(
        x_train=x_train,
        y_train=y_train,
        random_state=args.random_state,
    )

    isolation_pred, isolation_score = isolation_forest_predict(
        model=isolation_model,
        x_test=x_test,
    )

    isolation_metrics = evaluate_predictions(
        model_name="isolation_forest",
        y_true=y_test,
        y_pred=isolation_pred,
        y_score=isolation_score,
    )
    metrics_list.append(isolation_metrics)
    trained_models["isolation_forest"] = isolation_model

    joblib.dump(isolation_model, models_dir / "isolation_forest_model.joblib")

    # -----------------------------------------------------------------------
    # 3. Random Forest
    # -----------------------------------------------------------------------
    random_forest_model = train_random_forest(
        x_train=x_train,
        y_train=y_train,
        random_state=args.random_state,
    )

    rf_pred = random_forest_model.predict(x_test)
    rf_score = predict_proba_positive(random_forest_model, x_test)

    rf_metrics = evaluate_predictions(
        model_name="random_forest",
        y_true=y_test,
        y_pred=rf_pred,
        y_score=rf_score,
    )
    metrics_list.append(rf_metrics)
    trained_models["random_forest"] = random_forest_model

    joblib.dump(random_forest_model, models_dir / "random_forest_model.joblib")

    save_feature_importance(
        model=random_forest_model,
        feature_columns=feature_columns,
        csv_output=models_dir / "feature_importance_random_forest.csv",
        png_output=models_dir / "feature_importance_random_forest.png",
    )

    # -----------------------------------------------------------------------
    # 4. Gradient Boosting
    # -----------------------------------------------------------------------
    gradient_boosting_model = train_gradient_boosting(
        x_train=x_train,
        y_train=y_train,
        random_state=args.random_state,
    )

    gb_pred = gradient_boosting_model.predict(x_test)
    gb_score = predict_proba_positive(gradient_boosting_model, x_test)

    gb_metrics = evaluate_predictions(
        model_name="gradient_boosting",
        y_true=y_test,
        y_pred=gb_pred,
        y_score=gb_score,
    )
    metrics_list.append(gb_metrics)
    trained_models["gradient_boosting"] = gradient_boosting_model

    joblib.dump(gradient_boosting_model, models_dir / "gradient_boosting_model.joblib")

    # -----------------------------------------------------------------------
    # 5. Comparaison et sélection du meilleur modèle
    # -----------------------------------------------------------------------
    comparison_df = pd.DataFrame(metrics_list).sort_values(
        by=["f1_score", "recall", "precision"],
        ascending=False,
    )

    save_dataframe(
        comparison_df,
        models_dir / "model_comparison.csv",
    )

    best_metrics = select_best_model(metrics_list)
    best_model_name = str(best_metrics["model_name"])

    if best_model_name in trained_models:
        best_model = trained_models[best_model_name]
        joblib.dump(best_model, models_dir / "best_model.joblib")
    else:
        best_model = None

    plot_confusion_matrix(
        matrix=best_metrics["confusion_matrix"],
        model_name=best_model_name,
        output_path=models_dir / "confusion_matrix_best_model.png",
    )

    if best_model is not None:
        save_feature_importance(
            model=best_model,
            feature_columns=feature_columns,
            csv_output=models_dir / "feature_importance_best_model.csv",
            png_output=None,
        )
    else:
        save_dataframe(
            pd.DataFrame(columns=["feature", "importance"]),
            models_dir / "feature_importance_best_model.csv",
        )

    # -----------------------------------------------------------------------
    # 6. Rapport final
    # -----------------------------------------------------------------------
    report = {
        "metadata": MODEL_METADATA,
        "input_files": {
            "train": str(args.train),
            "test": str(args.test),
            "features": str(args.features),
        },
        "dataset_summary": {
            "train_rows": int(len(train_df)),
            "test_rows": int(len(test_df)),
            "feature_count": int(len(feature_columns)),
            "train_target_distribution": {
                str(k): int(v)
                for k, v in y_train.value_counts().sort_index().items()
            },
            "test_target_distribution": {
                str(k): int(v)
                for k, v in y_test.value_counts().sort_index().items()
            },
        },
        "metrics": metrics_list,
        "best_model": best_metrics,
        "business_interpretation": build_business_interpretation(
            best_model_name=best_model_name,
            best_metrics=best_metrics,
            comparison_df=comparison_df,
        ),
        "important_limitations": [
            "Les données sont simulées.",
            "Les résultats démontrent une faisabilité technique, pas une performance industrielle réelle.",
            "Une validation terrain sur données réelles serait nécessaire avant production.",
            "Les seuils d'alerte devraient être recalibrés avec les équipes maintenance.",
        ],
    }

    save_json(
        data=report,
        path=models_dir / "model_report.json",
    )

    # -----------------------------------------------------------------------
    # Terminal summary
    # -----------------------------------------------------------------------
    print("\nEntraînement et évaluation terminés avec succès.")

    print("\nComparaison des modèles :")
    print(
        comparison_df[
            ["model_name", "accuracy", "precision", "recall", "f1_score", "roc_auc"]
        ].to_string(index=False)
    )

    print("\nMeilleur modèle sélectionné :")
    print(f"- {best_model_name}")
    print(f"- F1-score : {best_metrics['f1_score']}")
    print(f"- Recall   : {best_metrics['recall']}")
    print(f"- Precision: {best_metrics['precision']}")

    print("\nFichiers générés dans ai/models :")
    generated_files = [
        "baseline_metrics.json",
        "isolation_forest_model.joblib",
        "random_forest_model.joblib",
        "gradient_boosting_model.joblib",
        "best_model.joblib",
        "model_report.json",
        "model_comparison.csv",
        "confusion_matrix_best_model.png",
        "feature_importance_random_forest.png",
        "feature_importance_random_forest.csv",
        "feature_importance_best_model.csv",
    ]

    for filename in generated_files:
        path = models_dir / filename
        status = "OK" if path.exists() else "not generated"
        print(f"- {path} [{status}]")


if __name__ == "__main__":
    main()