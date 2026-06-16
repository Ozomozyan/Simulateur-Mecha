# MSPR 2 MECHA - Plan de validation et de déploiement

## 1. Objectif

Ce document définit le plan de validation et de déploiement du prototype **MECHA Predict AI**.

L'objectif est de vérifier que la solution est :

- techniquement fonctionnelle ;
- cohérente avec le besoin métier ;
- testée ;
- déployable ;
- observable ;
- compréhensible par les utilisateurs ;
- prête pour une démonstration ou un pilote contrôlé.

La solution concernée est :

```text
MECHA Predict AI
```

Elle couvre :

```text
génération dataset
préparation données
entraînement IA
moteur hybride
API FastAPI
PostgreSQL
Grafana
Docker
tests
CI/CD
documentation
```

---

## 2. Périmètre de validation

Le périmètre validé comprend :

| Élément | Inclus |
|---|---|
| Dataset simulé | oui |
| Préparation des données | oui |
| Modèles IA classiques | oui |
| MECHA Hybrid Risk Engine | oui |
| API de prédiction | oui |
| Stockage PostgreSQL | oui |
| Dashboard Grafana | oui |
| Docker Compose | oui |
| Tests automatisés | oui |
| CI locale | oui |
| Documentation utilisateur | oui |
| Conduite du changement | oui |

Hors périmètre du prototype :

- données réelles machine ;
- authentification complète ;
- HTTPS ;
- déploiement cloud ;
- intégration GMAO ;
- arrêt automatique machine ;
- alerting automatique en production.

---

## 3. Environnements

### 3.1 Environnement local développeur

Objectif :

```text
développer, tester et démontrer le prototype
```

Composants :

- Python 3.11 ;
- Docker Desktop ;
- PostgreSQL Docker ;
- Grafana Docker ;
- FastAPI Docker ou local ;
- fichiers IA locaux.

### 3.2 Environnement de démonstration

Objectif :

```text
présenter la solution au jury ou aux parties prenantes
```

Composants :

- stack Docker lancée ;
- API disponible sur `localhost:8001` ;
- Grafana disponible sur `localhost:3000` ;
- prédictions de démonstration insérées ;
- dashboard chargé.

### 3.3 Environnement pilote cible

Objectif :

```text
tester progressivement la solution sur un périmètre métier limité
```

Périmètre recommandé :

```text
Zaragoza / CNC-02
Toulouse / CNC-01
```

---

## 4. Architecture validée

```text
Simulated MECHA dataset
        ↓
Data preparation
        ↓
Model training
        ↓
MECHA Hybrid Risk Engine
        ↓
FastAPI service
        ↓
PostgreSQL ai_predictions
        ↓
Grafana dashboard
        ↓
Maintenance decision support
```

---

## 5. Stratégie de validation

La validation se fait par couches.

| Couche | Objectif |
|---|---|
| Données | vérifier la génération, le nettoyage et la cible |
| Préparation | vérifier les features et l'absence de fuite de données |
| IA | vérifier les modèles, les métriques et le moteur hybride |
| API | vérifier les endpoints et les réponses |
| Base de données | vérifier stockage et lecture |
| Dashboard | vérifier la visualisation métier |
| Docker | vérifier le déploiement reproductible |
| Tests | vérifier automatiquement les composants |
| Documentation | vérifier que la solution est utilisable |
| Métier | vérifier que les résultats sont compréhensibles |

---

## 6. Validation des données

### Objectif

Vérifier que le dataset simulé contient les scénarios MECHA nécessaires.

### Commande

```powershell
python ai/src/generate_ai_dataset.py
```

### Critères de réussite

| Critère | Attendu |
|---|---|
| fichier raw généré | `ai/data/raw/mecha_ai_raw.csv` |
| fichier processed généré | `ai/data/processed/mecha_ai_dataset.csv` |
| usines présentes | Toulouse, Lyon, Lille, Zaragoza, Valencia |
| machines présentes | CNC-01, CNC-02, QC-01 |
| cible créée | `failure_next_24h` |
| scénarios risqués | Zaragoza / CNC-02 et Toulouse / CNC-01 |

---

## 7. Validation de la préparation des données

### Objectif

Vérifier que le dataset IA est exploitable pour l'entraînement.

### Commande

```powershell
python ai/src/prepare_dataset.py
```

### Critères de réussite

| Critère | Attendu |
|---|---|
| dataset modeling généré | oui |
| train/test générés | oui |
| split temporel | oui |
| feature list générée | oui |
| colonnes leakage exclues | oui |
| rapport généré | `preparation_report.json` |

Colonnes exclues pour éviter la fuite de données :

```text
failure_event
failure_next_24h
risk_score_simulated
risk_level
recommendation
downtime_reason
maintenance_event
maintenance_type
```

---

## 8. Validation des modèles IA

### Objectif

Vérifier que plusieurs approches IA sont entraînées et comparées.

### Commande

```powershell
python ai/src/train_models.py
```

### Modèles validés

| Modèle | Rôle |
|---|---|
| Business rules baseline | référence simple métier |
| Isolation Forest | détection d'anomalies |
| Random Forest | modèle supervisé |
| Gradient Boosting | modèle supervisé alternatif |

### Critères de réussite

| Critère | Attendu |
|---|---|
| modèles entraînés | oui |
| métriques générées | oui |
| meilleur modèle sélectionné | oui |
| rapport généré | `model_report.json` |
| matrice confusion générée | oui |
| importance features générée | oui |

---

## 9. Validation du MECHA Hybrid Risk Engine

### Objectif

Vérifier que le moteur hybride produit un score explicable.

### Commande

```powershell
python -m ai.src.train_risk_engine
```

### Critères de réussite

| Critère | Attendu |
|---|---|
| moteur entraîné | oui |
| fichier joblib généré | `mecha_risk_engine.joblib` |
| rapport généré | `risk_engine_report.json` |
| score final entre 0 et 1 | oui |
| risk_level généré | normal, warning, critical |
| facteurs principaux générés | oui |
| recommandations générées | oui |

---

## 10. Validation de l'API

### Objectif

Vérifier que l'API expose correctement le moteur IA.

### Lancement local

```powershell
python -m uvicorn ai.src.api_db:app --host 0.0.0.0 --port 8001 --reload
```

### Endpoints à valider

| Endpoint | Résultat attendu |
|---|---|
| `GET /health` | statut API OK |
| `GET /model-info` | moteur hybride chargé |
| `GET /metrics` | métriques disponibles |
| `GET /demo/normal-machine` | prédiction normale |
| `GET /demo/zaz-cnc02` | prédiction à risque |
| `POST /predict` | prédiction personnalisée |
| `POST /db/init` | schéma PostgreSQL initialisé |
| `GET /db/health` | base accessible |
| `GET /demo/store-zaz-cnc02` | prédiction stockée |
| `GET /predictions/latest` | lecture des prédictions |

---

## 11. Validation PostgreSQL

### Objectif

Vérifier que les prédictions IA sont historisées.

### Table principale

```text
ai_predictions
```

### Vues validées

```text
v_ai_latest_predictions
v_ai_risky_predictions
v_ai_risk_summary_by_plant
v_ai_top_critical_machines
```

### Critères de réussite

| Critère | Attendu |
|---|---|
| table créée | oui |
| prédiction insérée | oui |
| latest predictions lisibles | oui |
| risky predictions lisibles | oui |
| vues SQL opérationnelles | oui |
| détails moteur hybride stockés | oui |

---

## 12. Validation Grafana

### Objectif

Vérifier que les prédictions sont exploitables dans un cockpit métier.

### Accès

```text
http://localhost:3000
```

Identifiants de démonstration :

```text
admin / admin
```

Dashboard :

```text
MECHA → MECHA - Cockpit Maintenance IA
```

### Panels à vérifier

| Panel | Attendu |
|---|---|
| Machines critiques | nombre affiché |
| Machines en warning | nombre affiché |
| Risque moyen actuel | score affiché |
| Risque maximum actuel | score affiché |
| Évolution du score de risque IA | courbe visible |
| Dernière prédiction par machine | table remplie |
| Alertes IA maintenance | alertes visibles |
| Répartition des risques par usine | synthèse visible |
| Top machines critiques | machines triées |

---

## 13. Validation Docker

### Objectif

Vérifier que la solution peut être lancée de manière reproductible.

### Commande

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d --build postgres grafana ai-api
```

### Critères de réussite

| Service | Attendu |
|---|---|
| postgres | up / healthy |
| grafana | up |
| ai-api | up / healthy |
| API | accessible sur port 8001 |
| Grafana | accessible sur port 3000 |
| PostgreSQL | accessible depuis API |

---

## 14. Validation des tests automatisés

### Commande complète

```powershell
pytest
```

### Tests d'intégration PostgreSQL

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d postgres
cd ..
pytest ai/tests/test_prediction_db.py -m integration
```

### Critères de réussite

| Type de test | Attendu |
|---|---|
| tests dataset | pass |
| tests préparation | pass |
| tests moteur hybride | pass |
| tests API | pass |
| tests Docker files | pass |
| tests PostgreSQL | pass si base lancée |

---

## 15. Validation CI locale

### Commande

```powershell
.\scripts\run_ci_local.ps1
```

### Critère de réussite

Le script doit terminer par :

```text
Local CI completed successfully
```

---

## 16. Validation métier

### Objectif

Vérifier que le résultat est compréhensible et exploitable par les métiers.

### Scénarios à valider

| Scénario | Attendu |
|---|---|
| Machine normale | risk_level = normal |
| Zaragoza / CNC-02 | warning ou critical |
| Toulouse / CNC-01 | warning ou critical selon données |
| Prédiction stockée | visible dans PostgreSQL |
| Dashboard Grafana | alerte visible |

### Critères métier

| Critère | Attendu |
|---|---|
| score compréhensible | oui |
| niveau de risque clair | oui |
| facteurs principaux utiles | oui |
| recommandation lisible | oui |
| action métier identifiable | oui |
| limites comprises | oui |

---

## 17. Critères d'acceptation globale

Le prototype est accepté si :

| Domaine | Critère |
|---|---|
| Données | dataset généré et préparé |
| IA | moteur hybride entraîné |
| API | endpoints principaux en 200 OK |
| DB | prédictions stockées |
| Grafana | dashboard lisible |
| Docker | stack lancée |
| Tests | pytest OK |
| CI locale | script OK |
| Documentation | README + guides présents |
| Métier | scénarios compréhensibles |

---

## 18. Plan de déploiement progressif

### Phase 1 - Déploiement local

Objectif :

```text
vérifier que la stack fonctionne sur poste développeur
```

Validation :

- API en local ;
- PostgreSQL Docker ;
- Grafana Docker ;
- tests pytest.

### Phase 2 - Déploiement Docker complet

Objectif :

```text
lancer la stack complète avec Docker Compose
```

Validation :

- postgres ;
- grafana ;
- ai-api ;
- dashboard.

### Phase 3 - Démonstration jury

Objectif :

```text
montrer la valeur métier de bout en bout
```

Validation :

- Swagger ;
- prédiction critical ;
- stockage DB ;
- Grafana.

### Phase 4 - Pilote métier

Objectif :

```text
tester l'usage sur un périmètre limité
```

Périmètre :

- Zaragoza / CNC-02 ;
- Toulouse / CNC-01.

### Phase 5 - Extension multi-site

Objectif :

```text
étendre progressivement la solution à toutes les usines MECHA
```

Périmètre :

- Zaragoza ;
- Toulouse ;
- Lyon ;
- Lille ;
- Valencia.

---

## 19. Plan de rollback

Si un problème apparaît pendant le déploiement, il faut pouvoir revenir à l'état précédent.

### Cas 1 - API indisponible

Action :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml restart ai-api
```

Si le problème continue :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml logs ai-api
```

### Cas 2 - PostgreSQL indisponible

Action :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml restart postgres
```

### Cas 3 - Grafana indisponible

Action :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml restart grafana
```

### Cas 4 - Nouveau modèle incorrect

Action :

- conserver l'ancien fichier `mecha_risk_engine.joblib` ;
- restaurer l'ancien modèle ;
- redémarrer `ai-api`.

### Cas 5 - Dashboard vide

Action :

```powershell
python ai/src/seed_ai_dashboard.py --repeat 5
```

---

## 20. Preuves de validation à conserver

| Preuve | Fichier ou commande |
|---|---|
| rapport préparation | `ai/data/processed/preparation_report.json` |
| rapport modèles | `ai/models/model_report.json` |
| rapport moteur hybride | `ai/models/risk_engine_report.json` |
| tests pytest | sortie terminal |
| CI locale | sortie `run_ci_local.ps1` |
| Docker ps | sortie `docker compose ps` |
| Swagger API | capture `/docs` |
| health API | capture `/health` |
| Grafana | capture dashboard |
| PostgreSQL | requête `SELECT COUNT(*) FROM ai_predictions` |

---

## 21. Risques de déploiement

| Risque | Impact | Mesure |
|---|---|---|
| Docker Desktop non lancé | stack indisponible | vérifier Docker avant lancement |
| artefacts IA absents | API en 503 | entraîner modèles avant Docker |
| PostgreSQL non prêt | stockage impossible | healthcheck et retry |
| dashboard vide | incompréhension jury | seed demo predictions |
| modèle peu performant | mauvaise interprétation | rappeler données simulées |
| ports occupés | API ou Grafana inaccessible | libérer 8001 et 3000 |
| seuils non validés | alerte incorrecte | validation métier progressive |
| utilisateurs non formés | faible adoption | guide + formation |

---

## 22. Gouvernance de validation

| Rôle | Responsabilité |
|---|---|
| Équipe data / IA | valider modèles et métriques |
| DSI | valider Docker, API, PostgreSQL, Grafana |
| Maintenance | valider l'utilité des alertes |
| Production | valider l'impact planning |
| Qualité | valider la lecture des dérives |
| Direction | valider la poursuite du pilote |

---

## 23. Synthèse pour la soutenance

Phrase simple :

> Le prototype est validé par couches : données, IA, API, base de données, dashboard, Docker, tests et documentation. Le déploiement est prévu de façon progressive avec un rollback possible et une validation métier avant toute généralisation.

---

## 24. Conclusion

Le plan de validation et de déploiement garantit que MECHA Predict AI ne reste pas une simple démonstration technique.

Il devient un prototype contrôlé, testable, déployable et prêt pour une démonstration ou un pilote métier limité.