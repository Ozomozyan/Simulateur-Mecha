# MECHA Predict AI - MSPR 2.2

## 1. Présentation du projet

Ce repository contient le prototype **MECHA Predict AI**, réalisé dans le cadre de la MSPR 2.2 :

```text
Conception d'une solution applicative en adéquation avec l'environnement technique étudié
```

Le projet s'inscrit dans la continuité de la MSPR 1 MECHA, où un cockpit Industrie 4.0 avait été mis en place pour collecter, stocker et visualiser des données industrielles simulées.

La MSPR 2 ajoute une brique IA complète :

```text
Maintenance prédictive des machines CNC
```

L'objectif est de détecter les machines à risque, de produire un score explicable, de stocker les prédictions et de les visualiser dans Grafana.

---

## 2. Objectif métier

MECHA est une entreprise industrielle fictive spécialisée dans la fabrication de pièces mécaniques de précision.

Les usines disposent de machines CNC et de stations qualité.

Le problème métier retenu est :

```text
Anticiper les risques de panne ou de comportement anormal sur les machines CNC.
```

Le prototype permet de répondre à la question :

```text
Cette machine présente-t-elle un risque dans les prochaines 24 heures ?
```

Le système retourne :

- un score de risque ;
- un niveau de risque : `normal`, `warning`, `critical` ;
- une prédiction `failure_next_24h` ;
- une probabilité de panne ;
- un score d'anomalie ;
- un index de dégradation ;
- les facteurs principaux ;
- une recommandation métier.

---

## 3. Architecture globale

```text
Simulated industrial data
        ↓
Raw dataset
        ↓
Data quality cleaning
        ↓
Feature engineering
        ↓
Train/test temporal split
        ↓
Baseline + Isolation Forest + Random Forest + Gradient Boosting
        ↓
MECHA Hybrid Risk Engine
        ↓
FastAPI prediction service
        ↓
PostgreSQL ai_predictions
        ↓
Grafana Maintenance IA dashboard
        ↓
Maintenance decision support
```

---

## 4. Stack technique

| Brique | Rôle |
|---|---|
| Python | génération des données, préparation, IA, API |
| pandas / numpy | manipulation des données |
| scikit-learn | modèles ML |
| FastAPI | API de prédiction IA |
| PostgreSQL | stockage des prédictions IA |
| Grafana | dashboard Maintenance IA |
| Docker Compose | déploiement local de la stack |
| pytest | tests automatisés |
| GitHub Actions | intégration continue |

---

## 5. Structure du repository

```text
.
├── ai/
│   ├── data/
│   │   ├── raw/
│   │   └── processed/
│   ├── models/
│   ├── src/
│   │   ├── generate_ai_dataset.py
│   │   ├── prepare_dataset.py
│   │   ├── train_models.py
│   │   ├── mecha_risk_engine.py
│   │   ├── train_risk_engine.py
│   │   ├── api.py
│   │   ├── api_db.py
│   │   ├── prediction_db.py
│   │   └── seed_ai_dashboard.py
│   ├── tests/
│   ├── Dockerfile
│   ├── .dockerignore
│   └── requirements.txt
│
├── stack/
│   ├── docker-compose.yml
│   ├── docker-compose.ai.yml
│   ├── postgres/
│   │   └── ai/
│   │       └── 05_ai_predictions.sql
│   └── grafana/
│       ├── provisioning/
│       └── dashboards/
│           └── mecha_ai_maintenance_dashboard.json
│
├── docs/
│   └── mspr2/
│
├── scripts/
│   └── run_ci_local.ps1
│
├── .github/
│   └── workflows/
│       └── ci-mspr2-ai.yml
│
├── pytest.ini
└── README.md
```

---

## 6. Prérequis

Installer :

- Python 3.11 ;
- Docker Desktop ;
- Git ;
- PowerShell ;
- pip.

Vérifier :

```powershell
python --version
pip --version
docker --version
docker compose version
```

---

## 7. Installation Python

Depuis la racine du projet :

```powershell
pip install -r ai/requirements.txt
```

---

## 8. Exécution complète locale sans Docker

Cette méthode lance l'API directement avec Python.

### 8.1 Générer le dataset IA

```powershell
python ai/src/generate_ai_dataset.py
```

Sorties principales :

```text
ai/data/raw/mecha_ai_raw.csv
ai/data/processed/mecha_ai_dataset.csv
```

### 8.2 Préparer le dataset

```powershell
python ai/src/prepare_dataset.py
```

Sorties principales :

```text
ai/data/processed/mecha_ai_modeling.csv
ai/data/processed/mecha_ai_train.csv
ai/data/processed/mecha_ai_test.csv
ai/data/processed/feature_columns.json
ai/data/processed/preparation_report.json
```

### 8.3 Entraîner les modèles classiques

```powershell
python ai/src/train_models.py
```

Modèles entraînés :

- business rules baseline ;
- Isolation Forest ;
- Random Forest ;
- Gradient Boosting.

Sorties principales :

```text
ai/models/model_report.json
ai/models/model_comparison.csv
ai/models/best_model.joblib
```

### 8.4 Entraîner le moteur hybride

```powershell
python -m ai.src.train_risk_engine
```

Sorties principales :

```text
ai/models/mecha_risk_engine.joblib
ai/models/risk_engine_report.json
ai/models/risk_engine_predictions_test.csv
ai/models/risk_engine_component_summary.csv
ai/models/risk_engine_feature_importance.csv
```

### 8.5 Lancer l'API IA pure

```powershell
python -m uvicorn ai.src.api:app --host 0.0.0.0 --port 8001 --reload
```

Ouvrir :

```text
http://localhost:8001/docs
```

Endpoints utiles :

```text
GET /health
GET /model-info
GET /metrics
GET /demo/normal-machine
GET /demo/zaz-cnc02
POST /predict
```

### 8.6 Lancer l'API avec PostgreSQL

D'abord lancer PostgreSQL :

```powershell
cd stack
docker compose up -d postgres
cd ..
```

Puis lancer l'API avec stockage :

```powershell
python -m uvicorn ai.src.api_db:app --host 0.0.0.0 --port 8001 --reload
```

Endpoints utiles :

```text
POST /db/init
GET /db/health
POST /predict-and-store
GET /demo/store-normal-machine
GET /demo/store-zaz-cnc02
GET /predictions/latest
GET /predictions/risky
GET /predictions/summary-by-plant
```

---

## 9. Exécution avec Docker

L'API IA peut être lancée directement dans Docker grâce au service `ai-api`.

### 9.1 Préparer les artefacts IA

Avant de lancer Docker, générer les fichiers nécessaires :

```powershell
python ai/src/generate_ai_dataset.py
python ai/src/prepare_dataset.py
python ai/src/train_models.py
python -m ai.src.train_risk_engine
```

### 9.2 Lancer PostgreSQL, Grafana et l'API IA

Depuis le dossier `stack` :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d --build postgres grafana ai-api
```

### 9.3 Vérifier les conteneurs

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml ps
```

### 9.4 Voir les logs de l'API IA

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml logs -f ai-api
```

### 9.5 Ouvrir l'API

```text
http://localhost:8001/docs
```

### 9.6 Arrêter la stack

Depuis le dossier `stack` :

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml down
```

---

## 10. Dashboard Grafana Maintenance IA

Grafana est accessible ici :

```text
http://localhost:3000
```

Identifiants :

```text
admin / admin
```

Dashboard :

```text
MECHA → MECHA - Cockpit Maintenance IA
```

Le dashboard affiche :

- les machines critiques ;
- les machines en warning ;
- le risque moyen actuel ;
- le risque maximum actuel ;
- l'évolution du score de risque IA ;
- la dernière prédiction par machine ;
- les alertes IA maintenance ;
- la répartition des risques par usine ;
- les machines les plus souvent critiques.

---

## 11. Insérer des données de démonstration dans le dashboard

Quand l'API Docker ou locale avec PostgreSQL est lancée :

```powershell
python ai/src/seed_ai_dashboard.py --repeat 5
```

Cela appelle :

```text
POST /predict-and-store
```

et insère plusieurs prédictions IA dans PostgreSQL.

---

## 12. Tests automatisés

Le projet contient une suite de tests pytest.

### 12.1 Tous les tests

```powershell
pytest
```

### 12.2 Tests sans intégration PostgreSQL

```powershell
pytest -m "not integration"
```

### 12.3 Tests PostgreSQL uniquement

D'abord lancer PostgreSQL :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d postgres
cd ..
```

Puis :

```powershell
pytest ai/tests/test_prediction_db.py -m integration
```

---

## 13. CI locale

Un script permet d'exécuter localement les étapes principales de la CI :

```powershell
.\scripts\run_ci_local.ps1
```

Options :

```powershell
.\scripts\run_ci_local.ps1 -SkipIntegration
.\scripts\run_ci_local.ps1 -SkipDockerBuild
.\scripts\run_ci_local.ps1 -SkipIntegration -SkipDockerBuild
```

Le script exécute :

- installation des dépendances ;
- génération du dataset ;
- préparation des données ;
- entraînement des modèles ;
- entraînement du moteur hybride ;
- tests pytest ;
- tests PostgreSQL ;
- build Docker.

---

## 14. GitHub Actions

Le workflow CI est défini ici :

```text
.github/workflows/ci-mspr2-ai.yml
```

Il s'exécute sur :

- push ;
- pull request ;
- lancement manuel.

Il vérifie :

```text
dataset
préparation
modèles
moteur hybride
tests
PostgreSQL
Docker build
```

---

## 15. MECHA Hybrid Risk Engine

Le moteur hybride est la brique IA principale du projet.

Il combine :

```text
failure_probability
anomaly_score
degradation_index
```

Puis calcule :

```text
final_risk_score
```

Formule de prototype :

```text
final_risk_score =
    55% failure_probability
  + 25% anomaly_score
  + 20% degradation_index
```

Le résultat final est transformé en niveau métier :

| Score | Niveau |
|---|---|
| inférieur à 0.50 | normal |
| 0.50 à 0.79 | warning |
| 0.80 ou plus | critical |

---

## 16. Exemple de réponse API

```json
{
  "plant_code": "PLANT_ES_ZAZ",
  "line_code": "LINE_ES_B_PM",
  "machine_code": "CNC-02",
  "model_name": "mecha_hybrid_risk_engine",
  "model_version": "v1",
  "engine_mode": "hybrid_risk_engine",
  "risk_score": 0.8673,
  "risk_level": "critical",
  "failure_next_24h": true,
  "failure_probability": 0.973,
  "anomaly_score": 0.62,
  "degradation_index": 0.74,
  "main_factors": [
    "Vibration above machine baseline",
    "Power consumption above machine baseline",
    "Maintenance age is high"
  ],
  "recommendation": "Plan maintenance inspection within 24 hours"
}
```

---

## 17. Documentation MSPR 2

Les documents MSPR 2 sont dans :

```text
docs/mspr2
```

Documents principaux :

```text
01_expression_besoins.md
02_construction_dataset.md
03_dictionnaire_donnees.md
04_preparation_donnees.md
05_modeles_ia.md
06_api_prediction.md
07_integration_postgresql_predictions.md
08_mecha_hybrid_risk_engine.md
09_api_hybrid_engine.md
10_dashboard_grafana_ia.md
11_deploiement_docker_api_ia.md
12_plan_tests.md
13_integration_continue.md
14_readme_et_demarrage.md
```

---

## 18. Scénario de démonstration jury

### Étape 1 : lancer la stack

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d --build postgres grafana ai-api
cd ..
```

### Étape 2 : vérifier l'API

Ouvrir :

```text
http://localhost:8001/docs
```

Tester :

```text
GET /health
GET /model-info
GET /demo/zaz-cnc02
GET /demo/normal-machine
```

### Étape 3 : initialiser PostgreSQL

```text
POST /db/init
```

### Étape 4 : stocker une prédiction critique

```text
GET /demo/store-zaz-cnc02
```

### Étape 5 : générer plusieurs prédictions

```powershell
python ai/src/seed_ai_dashboard.py --repeat 5
```

### Étape 6 : ouvrir Grafana

```text
http://localhost:3000
```

Puis :

```text
MECHA → MECHA - Cockpit Maintenance IA
```

### Étape 7 : présenter la valeur métier

Montrer :

- Zaragoza / CNC-02 en risque critique ;
- Toulouse / CNC-01 en warning ;
- les facteurs principaux ;
- la recommandation ;
- les prédictions stockées ;
- la visualisation Grafana.

---

## 19. Commandes utiles

### Relancer seulement l'API Docker

Depuis `stack` :

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml restart ai-api
```

### Relancer seulement Grafana

Depuis `stack` :

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml restart grafana
```

### Voir les dernières prédictions PostgreSQL

Depuis `stack` :

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml exec postgres psql -U mecha -d mecha -c "SELECT prediction_ts, plant_code, machine_code, risk_score, risk_level FROM ai_predictions ORDER BY prediction_ts DESC LIMIT 10;"
```

### Voir les logs API

Depuis `stack` :

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml logs -f ai-api
```

---

## 20. Problèmes fréquents

### L'API retourne 503

Vérifier que les artefacts IA existent :

```text
ai/models/mecha_risk_engine.joblib
ai/data/processed/feature_columns.json
```

Puis relancer :

```powershell
python -m ai.src.train_risk_engine
```

### Docker ne répond pas

Vérifier que Docker Desktop est lancé.

Puis :

```powershell
docker compose version
```

### PostgreSQL n'est pas accessible

Lancer :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d postgres
```

### Grafana est vide

Insérer des prédictions :

```powershell
python ai/src/seed_ai_dashboard.py --repeat 5
```

Puis rafraîchir Grafana.

### Le dashboard n'apparaît pas

Redémarrer Grafana :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml restart grafana
```

---

## 21. Limites du prototype

Le projet reste un prototype pédagogique.

Limites principales :

- les données sont simulées ;
- les seuils IA doivent être validés par les métiers ;
- les poids du moteur hybride sont des hypothèses ;
- il n'y a pas encore d'authentification API ;
- il n'y a pas encore de scheduler automatique ;
- aucune intervention GMAO n'est créée automatiquement ;
- une validation terrain serait nécessaire avant production.

---

## 22. Roadmap

Évolutions possibles :

| Évolution | Objectif |
|---|---|
| scheduler de prédiction | lancer automatiquement les prédictions |
| alerting Grafana | envoyer une alerte si risque critical |
| authentification API | sécuriser l'accès |
| registry Docker | publier l'image IA |
| monitoring du modèle | détecter le drift |
| intégration GMAO | créer des demandes de maintenance |
| validation terrain | comparer prédictions et incidents réels |

---

## 23. Phrase de synthèse

> MECHA Predict AI est un prototype complet de maintenance prédictive : il génère des données industrielles, prépare un dataset IA, entraîne plusieurs modèles, ajoute un moteur hybride explicable, expose les prédictions via FastAPI, les stocke dans PostgreSQL, les visualise dans Grafana, et sécurise le projet avec Docker, tests et CI.