# MSPR 2 MECHA - API hybride avec MECHA Hybrid Risk Engine

## 1. Objectif

Cette étape met à jour l'API IA afin qu'elle utilise le nouveau moteur :

```text
MECHA Hybrid Risk Engine
```

Avant cette étape, l'API utilisait principalement le meilleur modèle sauvegardé :

```text
ai/models/best_model.joblib
```

Après cette étape, l'API utilise en priorité :

```text
ai/models/mecha_risk_engine.joblib
```

Cela permet de retourner une prédiction plus riche qu'un simple résultat binaire.

---

## 2. Pourquoi modifier l'API ?

Un modèle classique retourne généralement :

```text
0 ou 1
```

ou une probabilité simple.

Dans un contexte industriel, cela n'est pas suffisant.

Les équipes maintenance ont besoin de comprendre :

- pourquoi une machine est à risque ;
- si le risque vient d'une anomalie ;
- si le risque vient d'une dégradation progressive ;
- quelle action est recommandée ;
- si la machine est normale, en surveillance ou critique.

L'API hybride répond à ce besoin.

---

## 3. Nouvelle logique de chargement

Au démarrage, l'API charge les artefacts dans cet ordre :

```text
1. ai/models/mecha_risk_engine.joblib
2. ai/models/best_model.joblib
3. ai/models/gradient_boosting_model.joblib
4. ai/models/random_forest_model.joblib
5. ai/models/isolation_forest_model.joblib
6. baseline métier
```

Le moteur hybride est donc prioritaire.

Si le moteur hybride est absent, l'API continue de fonctionner avec les anciens modèles.

---

## 4. Fichiers modifiés

Cette étape remplace :

```text
ai/src/api.py
ai/src/api_db.py
```

et ajoute :

```text
docs/mspr2/09_api_hybrid_engine.md
```

---

## 5. Nouveaux champs retournés

L'API retourne maintenant :

| Champ | Rôle |
|---|---|
| risk_score | score final de risque |
| risk_level | niveau normal, warning ou critical |
| failure_next_24h | prédiction binaire |
| failure_probability | probabilité issue du modèle supervisé |
| anomaly_score | score d'anomalie |
| degradation_index | index de dégradation métier |
| main_factors | facteurs principaux |
| recommendation | action recommandée |
| engine_mode | moteur utilisé par l'API |

---

## 6. Exemple de réponse

```json
{
  "plant_code": "PLANT_ES_ZAZ",
  "line_code": "LINE_ES_B_PM",
  "machine_code": "CNC-02",
  "model_name": "mecha_hybrid_risk_engine",
  "model_version": "v1",
  "engine_mode": "hybrid_risk_engine",
  "risk_score": 0.86,
  "risk_level": "critical",
  "failure_next_24h": true,
  "failure_probability": 0.79,
  "anomaly_score": 0.72,
  "degradation_index": 0.91,
  "main_factors": [
    "Vibration above machine baseline (score=0.92)",
    "Maintenance age is high (score=0.88)",
    "Power consumption above machine baseline (score=0.76)"
  ],
  "recommendation": "Plan maintenance inspection within 24 hours"
}
```

---

## 7. Endpoint `/health`

L'endpoint `/health` indique maintenant si le moteur hybride est chargé.

Exemple :

```json
{
  "status": "ok",
  "model_loaded": true,
  "engine_mode": "hybrid_risk_engine",
  "model_name": "mecha_hybrid_risk_engine",
  "model_version": "v1",
  "hybrid_engine_loaded": true,
  "feature_count": 48,
  "load_error": null
}
```

Cet endpoint est utile pour la soutenance car il prouve rapidement que l'API utilise le moteur avancé.

---

## 8. Endpoint `/model-info`

Cet endpoint indique :

- le moteur utilisé ;
- le modèle chargé ;
- le nombre de features ;
- les seuils de risque ;
- les chemins des artefacts IA ;
- si le rapport du moteur hybride est disponible.

Il permet de vérifier la configuration de l'API.

---

## 9. Endpoint `/metrics`

Si le moteur hybride est disponible, `/metrics` lit :

```text
ai/models/risk_engine_report.json
```

Sinon, il lit l'ancien :

```text
ai/models/model_report.json
```

Cela garde l'API compatible avec les étapes précédentes.

---

## 10. Endpoint `/predict`

L'endpoint `/predict` reçoit des données machine et retourne une prédiction hybride.

Exemple de requête :

```json
{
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
```

---

## 11. Endpoint `/predict-batch`

L'endpoint `/predict-batch` permet d'envoyer plusieurs machines dans une seule requête.

Il est utile pour un dashboard ou un scheduler qui veut prédire régulièrement l'état de plusieurs machines.

---

## 12. Endpoints de démonstration

Deux endpoints facilitent la soutenance :

```text
GET /demo/normal-machine
GET /demo/zaz-cnc02
```

### Machine normale

```text
/demo/normal-machine
```

Simule une machine nominale à Lyon.

### Machine critique

```text
/demo/zaz-cnc02
```

Simule une machine à risque sur Zaragoza / CNC-02.

Ces deux endpoints permettent de montrer visuellement la différence entre un état normal et un état critique.

---

## 13. Intégration PostgreSQL

L'API avec stockage est lancée via :

```bash
python -m uvicorn ai.src.api_db:app --host 0.0.0.0 --port 8001 --reload
```

Elle conserve tous les endpoints de prédiction et ajoute :

```text
POST /predict-and-store
POST /predict-batch-and-store
GET /predictions/latest
GET /predictions/risky
GET /predictions/summary-by-plant
```

Les nouveaux champs hybrides sont conservés dans `source_request`, sous la clé :

```text
_hybrid_engine_details
```

Cela permet de garder la table `ai_predictions` simple tout en conservant les détails avancés.

---

## 14. Démonstration prévue

Scénario recommandé pour le jury :

1. lancer l'API ;
2. ouvrir Swagger ;
3. appeler `/health` ;
4. vérifier `hybrid_engine_loaded = true` ;
5. appeler `/demo/normal-machine` ;
6. appeler `/demo/zaz-cnc02` ;
7. expliquer les différences :
   - score final ;
   - probabilité de panne ;
   - anomalie ;
   - dégradation ;
   - facteurs principaux ;
   - recommandation.

Phrase à dire :

> L'API ne retourne plus uniquement une prédiction binaire. Elle expose le moteur hybride MECHA, qui combine probabilité de panne, anomalie et dégradation pour produire un score de risque explicable.

---

## 15. Commandes d'exécution

Prérequis :

```bash
python ai/src/generate_ai_dataset.py
python ai/src/prepare_dataset.py
python ai/src/train_models.py
python ai/src/train_risk_engine.py
```

Lancer l'API pure :

```bash
python -m uvicorn ai.src.api:app --host 0.0.0.0 --port 8001 --reload
```

Lancer l'API avec PostgreSQL :

```bash
python -m uvicorn ai.src.api_db:app --host 0.0.0.0 --port 8001 --reload
```

---

## 16. Valeur ajoutée pour la MSPR

Cette étape renforce la réponse au cahier des charges car elle montre :

| Attente | Réponse |
|---|---|
| solution IA intégrée | API FastAPI |
| résultat exploitable | score, niveau, recommandation |
| explicabilité | main_factors |
| industrialisation | fallback si moteur hybride absent |
| traçabilité | stockage PostgreSQL |
| approche avancée | moteur hybride plutôt qu'un modèle isolé |

---

## 17. Limites

L'API reste un prototype.

Limites principales :

- les résultats sont issus de données simulées ;
- les seuils doivent être validés avec les métiers ;
- les poids du moteur hybride doivent être recalibrés avec des données réelles ;
- l'API ne déclenche pas encore automatiquement une intervention de maintenance ;
- la sécurité API devra être renforcée avant production.

---

## 18. Synthèse

Cette étape connecte le moteur hybride à l'application.

La chaîne devient :

```text
données machine
   ↓
MECHA Hybrid Risk Engine
   ↓
FastAPI
   ↓
score de risque explicable
   ↓
PostgreSQL / Grafana / maintenance
```

L'API devient donc une vraie interface applicative entre l'IA et les utilisateurs métier.