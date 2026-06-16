# MSPR 2 MECHA - Checklist de validation

## 1. Objectif

Cette checklist permet de vérifier rapidement que le prototype **MECHA Predict AI** est prêt pour une démonstration ou une recette.

Chaque point doit être validé avant la présentation.

---

## 2. Checklist générale

| Statut | Élément | Validation |
|---|---|---|
| ☐ | Dépendances Python installées | `pip install -r ai/requirements.txt` |
| ☐ | Dataset généré | `mecha_ai_dataset.csv` présent |
| ☐ | Dataset préparé | `feature_columns.json` présent |
| ☐ | Modèles classiques entraînés | `best_model.joblib` présent |
| ☐ | Moteur hybride entraîné | `mecha_risk_engine.joblib` présent |
| ☐ | Tests unitaires OK | `pytest -m "not integration"` |
| ☐ | Tests PostgreSQL OK | `pytest ai/tests/test_prediction_db.py -m integration` |
| ☐ | Docker build OK | image `mecha-ai-api:local` créée |
| ☐ | API Docker lancée | `ai-api` up |
| ☐ | PostgreSQL lancé | `postgres` up |
| ☐ | Grafana lancé | `grafana` up |
| ☐ | API health OK | `GET /health` |
| ☐ | DB health OK | `GET /db/health` |
| ☐ | Dashboard visible | Grafana dashboard chargé |
| ☐ | Données dashboard présentes | alertes visibles |

---

## 3. Checklist données

| Statut | Contrôle | Attendu |
|---|---|---|
| ☐ | Génération dataset | pas d'erreur |
| ☐ | Fichier raw | `ai/data/raw/mecha_ai_raw.csv` |
| ☐ | Fichier processed | `ai/data/processed/mecha_ai_dataset.csv` |
| ☐ | Cible | `failure_next_24h` |
| ☐ | Scénario principal | PLANT_ES_ZAZ / CNC-02 |
| ☐ | Scénario secondaire | PLANT_FR_TLS / CNC-01 |
| ☐ | Niveaux risque | normal, warning, critical |

Commande :

```powershell
python ai/src/generate_ai_dataset.py
```

---

## 4. Checklist préparation

| Statut | Contrôle | Attendu |
|---|---|---|
| ☐ | Modeling dataset | généré |
| ☐ | Train dataset | généré |
| ☐ | Test dataset | généré |
| ☐ | Features | `feature_columns.json` |
| ☐ | Rapport | `preparation_report.json` |
| ☐ | Split temporel | présent |
| ☐ | Leakage évité | colonnes cible exclues |

Commande :

```powershell
python ai/src/prepare_dataset.py
```

---

## 5. Checklist IA

| Statut | Contrôle | Attendu |
|---|---|---|
| ☐ | Baseline | entraînée |
| ☐ | Isolation Forest | entraîné |
| ☐ | Random Forest | entraîné |
| ☐ | Gradient Boosting | entraîné |
| ☐ | Best model | sauvegardé |
| ☐ | Rapport modèles | généré |
| ☐ | Moteur hybride | entraîné |
| ☐ | Rapport moteur hybride | généré |
| ☐ | Scores entre 0 et 1 | oui |
| ☐ | Recommandations | générées |

Commandes :

```powershell
python ai/src/train_models.py
python -m ai.src.train_risk_engine
```

---

## 6. Checklist API

| Statut | Endpoint | Attendu |
|---|---|---|
| ☐ | `/docs` | Swagger visible |
| ☐ | `/health` | `status = ok` |
| ☐ | `/model-info` | moteur chargé |
| ☐ | `/metrics` | métriques disponibles |
| ☐ | `/demo/normal-machine` | 200 OK |
| ☐ | `/demo/zaz-cnc02` | 200 OK |
| ☐ | `/predict` | 200 OK |
| ☐ | `/db/init` | 200 OK |
| ☐ | `/db/health` | 200 OK |
| ☐ | `/demo/store-zaz-cnc02` | 200 OK |
| ☐ | `/predictions/latest` | 200 OK |

URL :

```text
http://localhost:8001/docs
```

---

## 7. Checklist Docker

| Statut | Contrôle | Commande |
|---|---|---|
| ☐ | Docker lancé | `docker --version` |
| ☐ | Compose disponible | `docker compose version` |
| ☐ | Stack démarrée | `docker compose ps` |
| ☐ | Image construite | `docker images mecha-ai-api` |
| ☐ | Logs API propres | `docker compose logs ai-api` |
| ☐ | Healthcheck API | `GET /health` |
| ☐ | Healthcheck DB | `GET /db/health` |

Commande principale :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d --build postgres grafana ai-api
```

---

## 8. Checklist PostgreSQL

| Statut | Contrôle | Attendu |
|---|---|---|
| ☐ | Table `ai_predictions` | existe |
| ☐ | Vues SQL | existent |
| ☐ | Prédiction insérée | oui |
| ☐ | Dernières prédictions | lisibles |
| ☐ | Alertes risquées | lisibles |
| ☐ | Synthèse usine | lisible |

Commande utile :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml exec postgres psql -U mecha -d mecha -c "SELECT COUNT(*) FROM ai_predictions;"
```

---

## 9. Checklist Grafana

| Statut | Contrôle | Attendu |
|---|---|---|
| ☐ | Grafana accessible | `http://localhost:3000` |
| ☐ | Connexion admin | OK |
| ☐ | Dossier MECHA | visible |
| ☐ | Dashboard Maintenance IA | visible |
| ☐ | Machines critiques | affichées |
| ☐ | Machines warning | affichées |
| ☐ | Courbe risque | affichée |
| ☐ | Table alertes | remplie |
| ☐ | Top machines critiques | visible |

Si vide :

```powershell
python ai/src/seed_ai_dashboard.py --repeat 5
```

---

## 10. Checklist tests

| Statut | Test | Commande |
|---|---|---|
| ☐ | Tous les tests | `pytest` |
| ☐ | Sans intégration | `pytest -m "not integration"` |
| ☐ | PostgreSQL | `pytest ai/tests/test_prediction_db.py -m integration` |
| ☐ | CI locale | `.\scripts\run_ci_local.ps1` |

---

## 11. Checklist documentation

| Statut | Document | Fichier |
|---|---|---|
| ☐ | Expression besoins | `01_expression_besoins.md` |
| ☐ | Dataset | `02_construction_dataset.md` |
| ☐ | Dictionnaire données | `03_dictionnaire_donnees.md` |
| ☐ | Préparation | `04_preparation_donnees.md` |
| ☐ | Modèles IA | `05_modeles_ia.md` |
| ☐ | API | `06_api_prediction.md` |
| ☐ | PostgreSQL | `07_integration_postgresql_predictions.md` |
| ☐ | Moteur hybride | `08_mecha_hybrid_risk_engine.md` |
| ☐ | API hybride | `09_api_hybrid_engine.md` |
| ☐ | Grafana | `10_dashboard_grafana_ia.md` |
| ☐ | Docker | `11_deploiement_docker_api_ia.md` |
| ☐ | Tests | `12_plan_tests.md` |
| ☐ | CI | `13_integration_continue.md` |
| ☐ | README | `14_readme_et_demarrage.md` |
| ☐ | Guide utilisateur | `15_guide_utilisateur_metier.md` |
| ☐ | Conduite changement | `16_conduite_changement.md` |
| ☐ | Plan validation | `17_plan_validation_deploiement.md` |

---

## 12. Checklist démonstration jury

| Statut | Étape | Attendu |
|---|---|---|
| ☐ | Lancer Docker | services up |
| ☐ | Ouvrir Swagger | API visible |
| ☐ | Tester `/health` | OK |
| ☐ | Tester `/model-info` | moteur hybride |
| ☐ | Tester `/demo/zaz-cnc02` | prédiction risque |
| ☐ | Tester `/demo/store-zaz-cnc02` | stockage OK |
| ☐ | Lancer seed dashboard | prédictions ajoutées |
| ☐ | Ouvrir Grafana | dashboard visible |
| ☐ | Montrer alertes | critical / warning |
| ☐ | Expliquer facteurs | lisibles |
| ☐ | Expliquer recommandation | action métier |
| ☐ | Expliquer limites | données simulées |

---

## 13. Résultat attendu

Le prototype est prêt quand :

```text
API OK
PostgreSQL OK
Grafana OK
pytest OK
Docker OK
documentation OK
```

Phrase finale :

> La solution est validée techniquement et prête pour une démonstration métier contrôlée.