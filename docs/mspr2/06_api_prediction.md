# MSPR 2 MECHA - API de prédiction IA

## 1. Objectif de l'API

L'objectif de cette étape est de rendre le modèle IA utilisable par une application métier.

Après l'entraînement, le modèle est sauvegardé dans un fichier `.joblib`.

Cependant, un fichier modèle seul ne suffit pas pour une solution applicative.

Il faut une interface permettant à une application, un dashboard ou un autre service d'envoyer des données machine et de recevoir une prédiction exploitable.

Cette interface est réalisée avec FastAPI.

---

## 2. Rôle dans l'architecture MSPR 2

Dans l'architecture globale, l'API se situe entre le modèle IA et l'application métier.

```text
Données machine
      ↓
Préparation des features
      ↓
Modèle IA
      ↓
API FastAPI
      ↓
Résultat de prédiction
      ↓
Dashboard / base de données / alerte
```

L'API permet donc de passer d'un modèle local à une solution intégrable.

---

## 3. Script utilisé

Le fichier principal de l'API est :

```text
ai/src/api.py
```

Lancement depuis la racine du projet :

```bash
python -m uvicorn ai.src.api:app --host 0.0.0.0 --port 8001 --reload
```

Une fois lancée, la documentation interactive est disponible ici :

```text
http://localhost:8001/docs
```

---

## 4. Prérequis

Avant de lancer l'API, les étapes précédentes doivent avoir été exécutées :

```bash
python ai/src/generate_ai_dataset.py
python ai/src/prepare_dataset.py
python ai/src/train_models.py
```

Ces commandes génèrent les fichiers nécessaires :

```text
ai/data/processed/feature_columns.json
ai/models/best_model.joblib
ai/models/model_report.json
ai/models/feature_importance_best_model.csv
```

Si `best_model.joblib` n'existe pas, l'API essaie de charger un autre modèle disponible :

1. `gradient_boosting_model.joblib`
2. `random_forest_model.joblib`
3. `isolation_forest_model.joblib`

Si aucun modèle n'est disponible, l'API utilise une baseline métier simple.

---

## 5. Endpoints disponibles

| Endpoint | Méthode | Rôle |
|---|---|---|
| `/` | GET | Vérifier que le service est lancé |
| `/health` | GET | Vérifier l'état de chargement du modèle |
| `/model-info` | GET | Obtenir les informations sur le modèle |
| `/metrics` | GET | Consulter les métriques d'entraînement |
| `/predict` | POST | Prédire le risque pour une machine |
| `/predict-batch` | POST | Prédire le risque pour plusieurs machines |
| `/demo/zaz-cnc02` | GET | Démonstration d'une machine à risque |
| `/demo/normal-machine` | GET | Démonstration d'une machine nominale |

---

## 6. Endpoint `/health`

### Objectif

Vérifier que l'API fonctionne et que le modèle est chargé.

### Exemple de réponse

```json
{
  "status": "ok",
  "model_loaded": true,
  "model_name": "best_model",
  "feature_count": 42,
  "load_error": null
}
```

### Utilisation en soutenance

Cet endpoint permet de montrer rapidement au jury que le service IA est bien opérationnel.

---

## 7. Endpoint `/model-info`

### Objectif

Afficher les informations principales du modèle utilisé.

### Informations retournées

- nom du modèle chargé ;
- version du modèle ;
- cible prédite ;
- nombre de features ;
- seuils de risque ;
- chemins des artefacts IA.

### Exemple de réponse

```json
{
  "model_name": "best_model",
  "model_version": "v1",
  "target": "failure_next_24h",
  "feature_count": 42,
  "thresholds": {
    "warning_threshold": 0.5,
    "critical_threshold": 0.8
  }
}
```

---

## 8. Endpoint `/metrics`

### Objectif

Rendre consultables les résultats d'évaluation du modèle.

Cet endpoint lit le fichier :

```text
ai/models/model_report.json
```

Il permet de montrer :

- les métriques des modèles comparés ;
- le meilleur modèle retenu ;
- l'interprétation métier ;
- les limites du prototype.

---

## 9. Endpoint `/predict`

### Objectif

Recevoir les données d'une machine et retourner une prédiction IA.

### Exemple de requête

```json
{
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
```

### Exemple de réponse

```json
{
  "plant_code": "PLANT_ES_ZAZ",
  "line_code": "LINE_ES_B_PM",
  "machine_code": "CNC-02",
  "model_name": "best_model",
  "model_version": "v1",
  "risk_score": 0.87,
  "risk_level": "critical",
  "failure_next_24h": true,
  "main_factors": [
    "High vibration (0.31)",
    "High power consumption (7.8 kW)",
    "Old maintenance age (75 days)",
    "Recent downtime (35.0 min over 24h)"
  ],
  "recommendation": "Plan maintenance inspection within 24 hours"
}
```

---

## 10. Endpoint `/predict-batch`

### Objectif

Faire plusieurs prédictions dans une seule requête.

Cela peut être utile si le dashboard veut évaluer toutes les machines d'une ligne ou d'une usine.

### Structure attendue

```json
{
  "machines": [
    {
      "plant_code": "PLANT_ES_ZAZ",
      "line_code": "LINE_ES_B_PM",
      "machine_code": "CNC-02",
      "machine_type": "CNC",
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
      "day_of_week": 2
    },
    {
      "plant_code": "PLANT_FR_LYO",
      "line_code": "LINE_FR_C_PM",
      "machine_code": "CNC-01",
      "machine_type": "CNC",
      "state": "RUN",
      "shift": "morning",
      "temperature_c": 34.5,
      "vibration_rms": 0.13,
      "power_kw": 5.5,
      "cycle_time_s": 45.0,
      "good_count": 18,
      "scrap_count": 0,
      "days_since_maintenance": 18,
      "downtime_last_24h_min": 0.0,
      "hour": 9,
      "day_of_week": 1
    }
  ]
}
```

---

## 11. Endpoints de démonstration

Deux endpoints ont été ajoutés pour faciliter la soutenance.

### Machine à risque

```text
GET /demo/zaz-cnc02
```

Ce scénario simule une machine à risque sur Zaragoza / CNC-02 avec :

- vibration élevée ;
- température élevée ;
- puissance élevée ;
- maintenance ancienne ;
- downtime récent.

### Machine nominale

```text
GET /demo/normal-machine
```

Ce scénario simule une machine normale sur Lyon / CNC-01.

Ces deux endpoints permettent de montrer clairement la différence entre une situation normale et une situation critique.

---

## 12. Transformation des données dans l'API

Le modèle a été entraîné avec un dataset préparé contenant :

- variables numériques ;
- variables catégorielles encodées ;
- colonnes dans un ordre précis.

L'API doit donc transformer la requête utilisateur pour obtenir exactement les mêmes colonnes que pendant l'entraînement.

Cette liste est lue depuis :

```text
ai/data/processed/feature_columns.json
```

Cela évite les erreurs entre entraînement et prédiction.

---

## 13. Gestion des variables catégorielles

Les variables comme :

```text
plant_code
line_code
machine_code
machine_type
state
shift
```

sont transformées en colonnes one-hot.

Exemple :

```text
machine_code = CNC-02
```

devient :

```text
machine_code_CNC-01 = 0
machine_code_CNC-02 = 1
machine_code_QC-01 = 0
```

L'API reconstruit automatiquement ce format avant d'appeler le modèle.

---

## 14. Gestion des valeurs non fournies

Certaines valeurs comme les moyennes glissantes sont optionnelles.

Si elles ne sont pas fournies, l'API utilise une approximation :

| Feature absente | Valeur utilisée |
|---|---|
| temperature_c_rolling_1h | temperature_c |
| temperature_c_rolling_6h | temperature_c |
| vibration_rms_rolling_1h | vibration_rms |
| vibration_rms_rolling_6h | vibration_rms |
| power_kw_rolling_1h | power_kw |
| power_kw_rolling_6h | power_kw |
| cycle_time_s_rolling_1h | cycle_time_s |
| cycle_time_s_rolling_6h | cycle_time_s |

Cette approche rend l'API plus simple à tester en démonstration.

---

## 15. Interprétation du risque

L'API retourne un score numérique :

```text
risk_score
```

Ce score est transformé en niveau métier :

| Score | Niveau | Interprétation |
|---|---|---|
| inférieur à 0.50 | normal | pas de signal critique |
| 0.50 à 0.79 | warning | machine à surveiller |
| 0.80 ou plus | critical | intervention maintenance recommandée |

---

## 16. Recommandations métier

Chaque niveau de risque est associé à une recommandation :

| Niveau | Recommandation |
|---|---|
| normal | Continue normal monitoring |
| warning | Monitor machine and inspect during next planned stop |
| critical | Plan maintenance inspection within 24 hours |

L'objectif est de rendre la prédiction directement exploitable par les utilisateurs métier.

---

## 17. Explication de la prédiction

L'API retourne aussi :

```text
main_factors
```

Cette liste donne les principaux éléments ayant contribué au risque.

Exemples :

- High vibration ;
- High temperature ;
- High power consumption ;
- Old maintenance age ;
- Recent downtime ;
- Cycle time drift detected.

Cette explication est importante pour éviter une boîte noire.

---

## 18. Limites de l'API

L'API est adaptée à un prototype.

Limites principales :

- les données utilisées sont simulées ;
- le modèle n'a pas encore été validé sur données réelles ;
- l'API ne crée pas encore d'ordre de maintenance automatiquement ;
- l'API ne remplace pas la décision humaine ;
- les seuils de risque doivent être calibrés avec les équipes terrain ;
- l'intégration PostgreSQL et Grafana sera ajoutée dans l'étape suivante.

---

## 19. Démonstration prévue pour le jury

Scénario simple :

1. lancer l'API ;
2. ouvrir Swagger sur `http://localhost:8001/docs` ;
3. appeler `/health` pour montrer que le modèle est chargé ;
4. appeler `/demo/normal-machine` pour montrer une machine normale ;
5. appeler `/demo/zaz-cnc02` pour montrer une machine critique ;
6. expliquer les facteurs principaux et la recommandation.

Phrase de démonstration :

> Ici, la machine CNC-02 du site de Zaragoza présente une vibration élevée, une puissance élevée, une température élevée et une maintenance ancienne. Le modèle estime donc un risque critique et recommande une inspection maintenance sous 24 heures.

---

## 20. Lien avec l'étape suivante

L'étape suivante consistera à stocker les prédictions retournées par l'API dans PostgreSQL.

Cela permettra ensuite de créer un dashboard Grafana "Cockpit Maintenance IA" affichant :

- les dernières prédictions ;
- les machines critiques ;
- l'évolution des scores de risque ;
- les recommandations maintenance.