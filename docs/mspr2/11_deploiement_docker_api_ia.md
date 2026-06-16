# MSPR 2 MECHA - Déploiement Docker de l'API IA

## 1. Objectif

Cette étape dockerise l'API IA du projet MECHA Predict AI.

Avant cette étape, l'API était lancée manuellement avec la commande :

```bash
python -m uvicorn ai.src.api_db:app --host 0.0.0.0 --port 8001 --reload
```

Après cette étape, l'API IA devient un service Docker intégré à la stack MECHA.

La stack complète peut donc contenir :

```text
Mosquitto
InfluxDB
PostgreSQL
Telegraf
Grafana
AI API
```

---

## 2. Pourquoi dockeriser l'API IA ?

Docker permet de rendre le déploiement plus reproductible.

Cela répond à plusieurs attentes MSPR :

| Attente | Réponse |
|---|---|
| solution applicative déployable | service Docker `ai-api` |
| environnement maîtrisé | dépendances Python fixées dans l'image |
| intégration SI | connexion à PostgreSQL via réseau Docker |
| exploitation | healthcheck et redémarrage automatique |
| démonstration jury | lancement simple avec Docker Compose |

---

## 3. Fichiers créés

Cette étape ajoute :

```text
ai/Dockerfile
ai/.dockerignore
stack/docker-compose.ai.yml
docs/mspr2/11_deploiement_docker_api_ia.md
```

---

## 4. Architecture Docker

```text
docker compose
     │
     ├── postgres
     │      └── table ai_predictions
     │
     ├── grafana
     │      └── dashboard MECHA - Cockpit Maintenance IA
     │
     └── ai-api
            ├── FastAPI
            ├── MECHA Hybrid Risk Engine
            ├── /predict
            ├── /predict-and-store
            └── /predictions/latest
```

---

## 5. Service `ai-api`

Le service `ai-api` est défini dans :

```text
stack/docker-compose.ai.yml
```

Il expose le port :

```text
8001
```

L'API est accessible depuis le poste local :

```text
http://localhost:8001/docs
```

---

## 6. Connexion à PostgreSQL

En local, l'API utilise :

```text
postgresql://mecha:mecha@localhost:5432/mecha
```

Dans Docker, l'API utilise :

```text
postgresql://mecha:mecha@postgres:5432/mecha
```

Pourquoi ?

Dans Docker Compose, les services communiquent par leur nom de service.

Le service PostgreSQL s'appelle :

```text
postgres
```

Donc l'URL Docker utilise :

```text
postgres:5432
```

---

## 7. Volumes montés

Le service `ai-api` monte plusieurs dossiers en lecture seule :

```yaml
- ../ai/models:/app/ai/models:ro
- ../ai/data/processed:/app/ai/data/processed:ro
- ../stack/postgres/ai:/app/stack/postgres/ai:ro
```

Cela permet à l'API Docker d'utiliser les derniers fichiers générés localement :

```text
ai/models/mecha_risk_engine.joblib
ai/models/risk_engine_report.json
ai/data/processed/feature_columns.json
stack/postgres/ai/05_ai_predictions.sql
```

Avantage :

```text
On peut réentraîner le modèle localement puis redémarrer le conteneur sans reconstruire toute l'image.
```

---

## 8. Healthchecks

Le service PostgreSQL possède un healthcheck :

```text
pg_isready -U mecha -d mecha
```

Le service `ai-api` possède aussi un healthcheck :

```text
GET /health
```

Cela permet de vérifier que les services sont réellement prêts.

---

## 9. Commandes d'exécution

### 9.1 Préparer les artefacts IA

Depuis la racine du projet :

```bash
python ai/src/generate_ai_dataset.py
python ai/src/prepare_dataset.py
python ai/src/train_models.py
python -m ai.src.train_risk_engine
```

Ces commandes créent les fichiers nécessaires dans :

```text
ai/data/processed
ai/models
```

### 9.2 Lancer la stack avec l'API IA

Depuis le dossier `stack` :

```bash
docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d --build postgres grafana ai-api
```

### 9.3 Vérifier les conteneurs

```bash
docker compose -f docker-compose.yml -f docker-compose.ai.yml ps
```

### 9.4 Lire les logs de l'API IA

```bash
docker compose -f docker-compose.yml -f docker-compose.ai.yml logs -f ai-api
```

### 9.5 Arrêter la stack

```bash
docker compose -f docker-compose.yml -f docker-compose.ai.yml down
```

---

## 10. Vérification API

Une fois les conteneurs lancés :

```text
http://localhost:8001/docs
```

Endpoints à tester :

```text
GET /health
GET /model-info
GET /metrics
GET /demo/zaz-cnc02
GET /demo/normal-machine
POST /db/init
GET /db/health
GET /demo/store-zaz-cnc02
GET /predictions/latest
```

---

## 11. Vérification PowerShell

Depuis Windows PowerShell :

```powershell
Invoke-RestMethod http://localhost:8001/health | ConvertTo-Json -Depth 5
```

Initialiser la base :

```powershell
Invoke-RestMethod -Method Post http://localhost:8001/db/init | ConvertTo-Json -Depth 5
```

Créer une prédiction stockée :

```powershell
Invoke-RestMethod http://localhost:8001/demo/store-zaz-cnc02 | ConvertTo-Json -Depth 10
```

---

## 12. Vérification PostgreSQL

Depuis le dossier `stack` :

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml exec postgres psql -U mecha -d mecha -c "SELECT COUNT(*) FROM ai_predictions;"
```

Voir les dernières prédictions :

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml exec postgres psql -U mecha -d mecha -c "SELECT prediction_ts, plant_code, machine_code, risk_score, risk_level FROM ai_predictions ORDER BY prediction_ts DESC LIMIT 5;"
```

---

## 13. Vérification Grafana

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

---

## 14. Démonstration jury

Scénario recommandé :

1. lancer la stack Docker ;
2. ouvrir `/health` ;
3. montrer `engine_mode = hybrid_risk_engine` ;
4. ouvrir `/demo/store-zaz-cnc02` ;
5. montrer que la prédiction est stockée ;
6. ouvrir Grafana ;
7. montrer que la machine apparaît en critique.

Phrase simple :

> L'API IA est maintenant conteneurisée et intégrée à la stack MECHA. Elle se connecte à PostgreSQL via le réseau Docker et alimente le dashboard Grafana de maintenance prédictive.

---

## 15. Limites

Cette dockerisation reste adaptée au prototype.

Limites principales :

- pas encore d'authentification API ;
- pas encore de reverse proxy HTTPS ;
- les secrets sont encore dans Docker Compose ;
- le modèle est monté via volume local ;
- pas encore de registry privée ;
- pas encore de monitoring complet du conteneur IA.

---

## 16. Roadmap d'industrialisation

Pour une version production, il faudrait ajouter :

| Évolution | Objectif |
|---|---|
| registry privée | stocker l'image IA de manière sécurisée |
| secrets Docker/Kubernetes | ne pas exposer les mots de passe |
| HTTPS / reverse proxy | sécuriser les appels API |
| authentification API | contrôler l'accès aux prédictions |
| monitoring conteneur | suivre CPU/RAM/erreurs |
| scheduler | prédire automatiquement toutes les X minutes |
| déploiement multi-site | adapter l'infrastructure aux usines MECHA |

---

## 17. Synthèse

Cette étape transforme l'API IA en service déployable.

La chaîne devient :

```text
Docker Compose
    ↓
PostgreSQL + Grafana + AI API
    ↓
Prédiction IA stockée
    ↓
Dashboard Maintenance IA
```

Le projet gagne en professionnalisation et répond mieux aux critères MSPR liés au déploiement applicatif.