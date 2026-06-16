# MSPR 2 MECHA - Procédure de déploiement

## 1. Objectif

Cette procédure décrit les étapes pour déployer le prototype **MECHA Predict AI** sur un poste de démonstration ou un environnement local.

Elle permet de lancer :

- PostgreSQL ;
- Grafana ;
- l'API IA ;
- le dashboard Maintenance IA.

---

## 2. Prérequis

Installer :

- Python 3.11 ;
- Docker Desktop ;
- Git ;
- PowerShell.

Vérifier :

```powershell
python --version
pip --version
docker --version
docker compose version
```

---

## 3. Préparation du projet

Depuis la racine du projet :

```powershell
pip install -r ai/requirements.txt
```

---

## 4. Génération des artefacts IA

Les artefacts IA doivent exister avant le démarrage de l'API.

Exécuter :

```powershell
python ai/src/generate_ai_dataset.py
python ai/src/prepare_dataset.py
python ai/src/train_models.py
python -m ai.src.train_risk_engine
```

Fichiers attendus :

```text
ai/data/processed/feature_columns.json
ai/models/best_model.joblib
ai/models/mecha_risk_engine.joblib
ai/models/risk_engine_report.json
```

---

## 5. Lancement Docker

Depuis le dossier `stack` :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d --build postgres grafana ai-api
```

Vérifier :

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml ps
```

Services attendus :

```text
postgres
grafana
ai-api
```

---

## 6. Vérification de l'API

Ouvrir :

```text
http://localhost:8001/docs
```

Tester :

```text
GET /health
```

Résultat attendu :

```json
{
  "status": "ok",
  "model_loaded": true,
  "engine_mode": "hybrid_risk_engine",
  "hybrid_engine_loaded": true
}
```

Tester aussi :

```text
GET /model-info
GET /metrics
```

---

## 7. Initialisation PostgreSQL

Depuis Swagger :

```text
POST /db/init
```

Ou avec PowerShell :

```powershell
Invoke-RestMethod -Method Post http://localhost:8001/db/init | ConvertTo-Json -Depth 5
```

Vérifier :

```text
GET /db/health
```

---

## 8. Insertion de prédictions de démonstration

Depuis Swagger :

```text
GET /demo/store-normal-machine
GET /demo/store-zaz-cnc02
```

Ou lancer le seed :

```powershell
python ai/src/seed_ai_dashboard.py --repeat 5
```

---

## 9. Vérification PostgreSQL

Depuis le dossier `stack` :

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml exec postgres psql -U mecha -d mecha -c "SELECT COUNT(*) FROM ai_predictions;"
```

Voir les dernières prédictions :

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml exec postgres psql -U mecha -d mecha -c "SELECT prediction_ts, plant_code, machine_code, risk_score, risk_level FROM ai_predictions ORDER BY prediction_ts DESC LIMIT 10;"
```

---

## 10. Vérification Grafana

Ouvrir :

```text
http://localhost:3000
```

Connexion :

```text
admin / admin
```

Aller dans :

```text
Dashboards → MECHA → MECHA - Cockpit Maintenance IA
```

Vérifier que les panels sont remplis :

- machines critiques ;
- machines en warning ;
- risque moyen ;
- courbe de risque ;
- alertes IA maintenance ;
- top machines critiques.

---

## 11. Test complet après déploiement

Exécuter :

```powershell
pytest -m "not integration"
```

Puis :

```powershell
pytest ai/tests/test_prediction_db.py -m integration
```

---

## 12. Logs utiles

### Logs API IA

Depuis `stack` :

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml logs -f ai-api
```

### Logs PostgreSQL

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml logs -f postgres
```

### Logs Grafana

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml logs -f grafana
```

---

## 13. Redémarrage des services

### Redémarrer l'API

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml restart ai-api
```

### Redémarrer PostgreSQL

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml restart postgres
```

### Redémarrer Grafana

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml restart grafana
```

---

## 14. Arrêt de la stack

Depuis `stack` :

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml down
```

Attention :

```text
Cette commande arrête les conteneurs mais ne supprime pas forcément les volumes selon la configuration.
```

Pour supprimer aussi les volumes de démonstration :

```powershell
docker compose -f docker-compose.yml -f docker-compose.ai.yml down -v
```

---

## 15. Procédure de rollback

### Rollback simple

Redémarrer les services :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml restart
```

### Rollback modèle

Si le nouveau modèle pose problème :

1. restaurer l'ancien fichier :

```text
ai/models/mecha_risk_engine.joblib
```

2. redémarrer l'API :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml restart ai-api
```

### Rollback dashboard

Si le dashboard Grafana pose problème :

1. restaurer l'ancien JSON dashboard ;
2. redémarrer Grafana :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml restart grafana
```

---

## 16. Problèmes fréquents

### Port 8001 déjà utilisé

Arrêter l'ancien Uvicorn local :

```text
CTRL + C
```

Ou vérifier le processus qui utilise le port.

### Docker Desktop non lancé

Lancer Docker Desktop puis réessayer :

```powershell
docker compose version
```

### API en 503

Vérifier les artefacts :

```text
ai/models/mecha_risk_engine.joblib
ai/data/processed/feature_columns.json
```

Puis relancer :

```powershell
python -m ai.src.train_risk_engine
```

### Dashboard vide

Insérer des données :

```powershell
python ai/src/seed_ai_dashboard.py --repeat 5
```

### PostgreSQL non prêt

Attendre quelques secondes puis tester :

```text
GET /db/health
```

---

## 17. Déploiement recommandé pour démonstration jury

Commande principale :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d --build postgres grafana ai-api
cd ..
python ai/src/seed_ai_dashboard.py --repeat 5
```

Ouvrir ensuite :

```text
http://localhost:8001/docs
http://localhost:3000
```

---

## 18. Critères de fin de déploiement

Le déploiement est terminé si :

| Élément | Statut attendu |
|---|---|
| API Swagger | accessible |
| `/health` | OK |
| `/db/health` | OK |
| prédiction demo | OK |
| PostgreSQL | contient des prédictions |
| Grafana | dashboard rempli |
| tests | pass |
| logs | pas d'erreur bloquante |

---

## 19. Synthèse

Cette procédure permet de déployer localement la solution complète :

```text
Docker Compose
   ↓
PostgreSQL + Grafana + AI API
   ↓
Prédictions stockées
   ↓
Dashboard métier
```

La solution peut être lancée, vérifiée, démontrée et arrêtée de manière contrôlée.