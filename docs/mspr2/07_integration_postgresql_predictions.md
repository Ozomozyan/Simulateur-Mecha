# MSPR 2 MECHA - Intégration PostgreSQL des prédictions IA

## 1. Objectif de cette étape

L'objectif de cette étape est d'intégrer les résultats du modèle IA dans le système applicatif MECHA.

Jusqu'à présent, l'API IA pouvait retourner une prédiction sous forme de JSON.

Cette étape ajoute le stockage des prédictions dans PostgreSQL afin de rendre les résultats exploitables par :

- un dashboard Grafana ;
- un historique de prédictions ;
- des alertes métiers ;
- une analyse par machine, ligne ou usine ;
- une future intégration maintenance.

---

## 2. Pourquoi stocker les prédictions ?

Une prédiction IA n'a de valeur métier que si elle peut être consultée, historisée et utilisée.

Le stockage PostgreSQL permet de :

| Besoin | Réponse apportée |
|---|---|
| Historiser les prédictions | table `ai_predictions` |
| Afficher les dernières machines à risque | vue `v_ai_latest_predictions` |
| Filtrer les alertes IA | vue `v_ai_risky_predictions` |
| Analyser par usine | vue `v_ai_risk_summary_by_plant` |
| Préparer un dashboard Grafana | requêtes SQL sur PostgreSQL |
| Tracer la version du modèle | colonnes `model_name` et `model_version` |

---

## 3. Architecture de l'intégration

La logique devient :

```text
Données machine
      ↓
API FastAPI
      ↓
Modèle IA
      ↓
Prédiction risk_score / risk_level
      ↓
Insertion PostgreSQL
      ↓
Table ai_predictions
      ↓
Vues SQL
      ↓
Dashboard Grafana / alertes IA
```

Cette architecture est cohérente avec le cockpit MSPR 1, car PostgreSQL est déjà utilisé pour les événements métier, les référentiels et les KPI.

---

## 4. Fichiers ajoutés

Cette étape ajoute les fichiers suivants :

```text
stack/postgres/ai/05_ai_predictions.sql
ai/src/prediction_db.py
ai/src/api_db.py
docs/mspr2/07_integration_postgresql_predictions.md
```

Le fichier `ai/requirements.txt` est aussi mis à jour pour ajouter le connecteur PostgreSQL :

```text
psycopg[binary]==3.2.3
```

---

## 5. Table `ai_predictions`

La table principale est :

```text
ai_predictions
```

Elle stocke chaque prédiction IA.

### Colonnes principales

| Colonne | Rôle |
|---|---|
| prediction_id | identifiant unique de la prédiction |
| prediction_ts | date et heure de prédiction |
| plant_code | usine concernée |
| line_code | ligne concernée |
| machine_code | machine concernée |
| model_name | modèle utilisé |
| model_version | version du modèle |
| risk_score | score de risque entre 0 et 1 |
| risk_level | niveau de risque : normal, warning, critical |
| failure_next_24h | prédiction binaire |
| main_factors | facteurs principaux au format JSON |
| recommendation | recommandation métier |
| source_request | données d'entrée envoyées à l'API |
| created_at | date d'insertion en base |

---

## 6. Vues SQL créées

Le fichier SQL crée plusieurs vues pour faciliter l'exploitation.

### 6.1 `v_ai_latest_predictions`

Cette vue retourne la dernière prédiction connue pour chaque machine.

Elle sera utile pour un dashboard affichant l'état actuel du risque machine.

### 6.2 `v_ai_risky_predictions`

Cette vue retourne uniquement les prédictions à risque :

- warning ;
- critical ;
- failure_next_24h = true.

Elle sera utile pour un écran d'alertes IA.

### 6.3 `v_ai_risk_summary_by_plant`

Cette vue agrège les prédictions par usine et niveau de risque.

Elle permet de visualiser rapidement quelle usine concentre le plus de risques.

### 6.4 `v_ai_top_critical_machines`

Cette vue identifie les machines qui apparaissent le plus souvent en risque critique.

Elle sera utile pour prioriser les actions maintenance.

---

## 7. Initialisation de la base

Le schéma SQL est dans :

```text
stack/postgres/ai/05_ai_predictions.sql
```

Il peut être appliqué de deux manières.

### Option 1 : via l'API

Lancer l'API avec intégration PostgreSQL :

```bash
python -m uvicorn ai.src.api_db:app --host 0.0.0.0 --port 8001 --reload
```

Puis appeler :

```text
POST /db/init
```

### Option 2 : via PostgreSQL dans Docker

Depuis le dossier `stack`, exécuter le fichier SQL dans le conteneur PostgreSQL.

Exemple PowerShell :

```powershell
Get-Content .\postgres\ai\05_ai_predictions.sql -Raw | docker compose exec -T postgres psql -U mecha -d mecha
```

---

## 8. Configuration de connexion

Par défaut, l'API utilise :

```text
postgresql://mecha:mecha@localhost:5432/mecha
```

Cette valeur fonctionne si l'API est lancée localement sur le PC et que PostgreSQL est exposé sur le port 5432.

Si l'API est plus tard lancée dans Docker, il faudra utiliser :

```text
postgresql://mecha:mecha@postgres:5432/mecha
```

Cette valeur sera configurée avec la variable d'environnement :

```text
DATABASE_URL
```

---

## 9. API utilisée pour l'intégration PostgreSQL

L'API avec stockage est lancée avec :

```bash
python -m uvicorn ai.src.api_db:app --host 0.0.0.0 --port 8001 --reload
```

Elle garde les endpoints déjà créés dans `api.py`, puis ajoute de nouveaux endpoints.

---

## 10. Nouveaux endpoints

| Endpoint | Méthode | Rôle |
|---|---|---|
| `/db/init` | POST | créer la table et les vues IA |
| `/db/health` | GET | vérifier la connexion PostgreSQL |
| `/predict-and-store` | POST | prédire et stocker une prédiction |
| `/predict-batch-and-store` | POST | prédire et stocker plusieurs machines |
| `/predictions/latest` | GET | consulter les dernières prédictions |
| `/predictions/latest-by-machine` | GET | consulter la dernière prédiction par machine |
| `/predictions/risky` | GET | consulter les prédictions warning/critical |
| `/predictions/summary-by-plant` | GET | synthèse des risques par usine |
| `/demo/store-zaz-cnc02` | GET | démo : prédiction critique stockée |
| `/demo/store-normal-machine` | GET | démo : prédiction normale stockée |

---

## 11. Exemple de scénario de démonstration

### 11.1 Vérifier la base

```text
GET /db/health
```

Réponse attendue :

```json
{
  "status": "ok",
  "ai_predictions_table_exists": true,
  "prediction_count": 0
}
```

### 11.2 Stocker une machine critique

```text
GET /demo/store-zaz-cnc02
```

Cette route simule une prédiction critique pour :

```text
PLANT_ES_ZAZ / CNC-02
```

Le résultat est inséré dans la table `ai_predictions`.

### 11.3 Stocker une machine normale

```text
GET /demo/store-normal-machine
```

Cette route simule une prédiction normale pour :

```text
PLANT_FR_LYO / CNC-01
```

### 11.4 Lire les dernières prédictions

```text
GET /predictions/latest
```

### 11.5 Lire les prédictions à risque

```text
GET /predictions/risky
```

---

## 12. Exemple de requête SQL pour Grafana

### Dernières prédictions par machine

```sql
SELECT
    prediction_ts AS time,
    plant_code,
    line_code,
    machine_code,
    risk_score,
    risk_level,
    failure_next_24h,
    recommendation
FROM v_ai_latest_predictions
ORDER BY prediction_ts DESC;
```

### Machines critiques

```sql
SELECT
    prediction_ts AS time,
    plant_code,
    machine_code,
    risk_score,
    main_factors,
    recommendation
FROM v_ai_risky_predictions
WHERE risk_level = 'critical'
ORDER BY prediction_ts DESC;
```

### Nombre de risques par usine

```sql
SELECT
    plant_code,
    risk_level,
    prediction_count,
    avg_risk_score
FROM v_ai_risk_summary_by_plant
ORDER BY plant_code, risk_level;
```

---

## 13. Utilisation dans le dashboard

Cette intégration prépare le dashboard "Cockpit Maintenance IA".

Ce dashboard pourra afficher :

| Panel | Source SQL |
|---|---|
| Dernière prédiction par machine | `v_ai_latest_predictions` |
| Machines critiques | `v_ai_risky_predictions` |
| Répartition des risques par usine | `v_ai_risk_summary_by_plant` |
| Machines les plus souvent critiques | `v_ai_top_critical_machines` |
| Historique du score de risque | `ai_predictions` |

---

## 14. Valeur métier

Cette étape transforme le module IA en véritable brique applicative.

Avant :

```text
API IA → réponse JSON
```

Après :

```text
API IA → prédiction → PostgreSQL → dashboard → action maintenance
```

C'est important car les métiers n'exploitent pas directement un modèle IA.

Ils exploitent :

- une information visible ;
- une alerte ;
- un historique ;
- une recommandation ;
- une preuve traçable.

---

## 15. Limites

Cette intégration reste un prototype.

Limites actuelles :

- la base stocke les prédictions mais ne déclenche pas encore automatiquement de notification ;
- les prédictions sont créées par appel API, pas encore par un scheduler automatique ;
- les ordres de maintenance ne sont pas créés automatiquement ;
- le dashboard Grafana sera construit à l'étape suivante ;
- la sécurité devra être renforcée avant production.

---

## 16. Phrase pour la soutenance

Phrase simple :

> Après avoir entraîné le modèle IA, nous avons intégré ses résultats dans PostgreSQL. Chaque prédiction est historisée avec la machine, le score de risque, le niveau de risque, les facteurs explicatifs, la recommandation et la version du modèle. Cette intégration permet ensuite d'afficher les résultats dans Grafana et de préparer des alertes de maintenance prédictive.

---

## 17. Synthèse

Cette étape répond à l'objectif d'intégration applicative de la MSPR 2.

Elle relie :

```text
modèle IA
   ↓
API FastAPI
   ↓
PostgreSQL
   ↓
dashboard métier
```

La prochaine étape consistera à créer le dashboard IA dans Grafana afin que les équipes maintenance et production puissent consulter les résultats.