# MSPR 2 MECHA - Plan de tests

## 1. Objectif

Cette étape ajoute une stratégie de tests pour le projet MECHA Predict AI.

L'objectif est de vérifier que la solution ne fonctionne pas uniquement en démonstration manuelle, mais qu'elle possède des contrôles techniques automatisés.

La chaîne testée est :

```text
dataset
   ↓
préparation
   ↓
moteur hybride
   ↓
API
   ↓
PostgreSQL
   ↓
Docker
```

---

## 2. Pourquoi les tests sont importants pour la MSPR ?

Le cahier des charges MSPR demande de développer une solution applicative cohérente avec l'environnement technique.

Une solution applicative doit être testable.

Les tests permettent de prouver :

- que le dataset est généré correctement ;
- que les données sont préparées sans fuite de données ;
- que le moteur IA produit des scores valides ;
- que l'API répond correctement ;
- que PostgreSQL peut stocker les prédictions ;
- que les fichiers Docker nécessaires existent.

---

## 3. Fichiers ajoutés

Cette étape ajoute :

```text
pytest.ini
ai/tests/conftest.py
ai/tests/test_generate_dataset.py
ai/tests/test_prepare_dataset.py
ai/tests/test_risk_engine.py
ai/tests/test_api.py
ai/tests/test_prediction_db.py
ai/tests/test_docker_files.py
docs/mspr2/12_plan_tests.md
```

Elle met aussi à jour :

```text
ai/requirements.txt
```

avec :

```text
pytest
httpx
```

---

## 4. Types de tests

| Type | Fichier | Objectif |
|---|---|---|
| Test dataset | `test_generate_dataset.py` | Vérifier la génération et le nettoyage des données |
| Test préparation | `test_prepare_dataset.py` | Vérifier le split temporel, les features et l'absence de leakage |
| Test moteur IA | `test_risk_engine.py` | Vérifier l'entraînement, la prédiction, la sauvegarde et les scores |
| Test API | `test_api.py` | Vérifier `/health`, `/model-info`, `/predict` et les endpoints demo |
| Test PostgreSQL | `test_prediction_db.py` | Vérifier la connexion, l'init SQL et l'insertion de prédiction |
| Test Docker | `test_docker_files.py` | Vérifier la présence et le contenu des fichiers Docker |

---

## 5. Tests du dataset

Les tests du dataset vérifient que :

- les colonnes brutes attendues existent ;
- les 5 usines MECHA sont présentes ;
- les machines CNC-01, CNC-02 et QC-01 sont présentes ;
- les valeurs invalides sont corrigées ;
- la cible `failure_next_24h` est créée ;
- les colonnes de risque sont présentes.

Exemple de contrôle :

```text
failure_next_24h doit contenir seulement 0 ou 1
```

---

## 6. Tests de préparation des données

Les tests de préparation vérifient que :

- les features numériques sont conservées ;
- les variables catégorielles sont encodées ;
- les colonnes de fuite de données sont exclues ;
- le train/test split temporel produit deux ensembles non vides ;
- le rapport de préparation contient les informations attendues.

Colonnes exclues pour éviter le leakage :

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

## 7. Tests du moteur hybride

Les tests du moteur hybride vérifient que le moteur peut :

- s'entraîner sur un dataset préparé ;
- produire une prédiction ;
- retourner un score entre 0 et 1 ;
- retourner un niveau `normal`, `warning` ou `critical` ;
- être sauvegardé et rechargé ;
- produire une importance des variables.

Cela prouve que le moteur IA est utilisable de manière reproductible.

---

## 8. Tests API

Les tests API utilisent FastAPI `TestClient`.

Ils vérifient :

```text
GET /health
GET /model-info
GET /demo/normal-machine
GET /demo/zaz-cnc02
POST /predict
```

Si les artefacts IA ne sont pas encore générés, certains tests sont automatiquement ignorés.

Cela évite de bloquer un environnement neuf tout en gardant les tests utiles lorsque le modèle est disponible.

---

## 9. Tests PostgreSQL

Les tests PostgreSQL sont marqués :

```text
integration
```

Ils nécessitent une base PostgreSQL disponible.

Ils vérifient :

- la connexion ;
- l'initialisation du schéma ;
- l'insertion d'une prédiction ;
- la lecture des dernières prédictions.

Si PostgreSQL n'est pas lancé, les tests sont ignorés proprement.

---

## 10. Tests Docker

Les tests Docker vérifient que :

- `ai/Dockerfile` existe ;
- le Dockerfile lance `uvicorn`;
- le service utilise `ai.src.api_db:app`;
- le healthcheck est présent ;
- `stack/docker-compose.ai.yml` contient le service `ai-api`;
- l'URL PostgreSQL Docker utilise bien `postgres:5432`.

Ces tests ne lancent pas Docker.

Ils vérifient les fichiers de configuration.

---

## 11. Commandes d'exécution

### 11.1 Installer les dépendances

Depuis la racine du projet :

```bash
pip install -r ai/requirements.txt
```

### 11.2 Préparer les artefacts IA

```bash
python ai/src/generate_ai_dataset.py
python ai/src/prepare_dataset.py
python ai/src/train_models.py
python -m ai.src.train_risk_engine
```

### 11.3 Lancer tous les tests

```bash
pytest
```

### 11.4 Lancer les tests sauf intégration PostgreSQL

```bash
pytest -m "not integration"
```

### 11.5 Lancer seulement les tests PostgreSQL

D'abord démarrer PostgreSQL :

```bash
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d postgres
cd ..
```

Puis :

```bash
pytest ai/tests/test_prediction_db.py -m integration
```

---

## 12. Résultat attendu

Un résultat attendu ressemble à :

```text
collected XX items

ai/tests/test_generate_dataset.py .....
ai/tests/test_prepare_dataset.py ....
ai/tests/test_risk_engine.py ....
ai/tests/test_api.py .....
ai/tests/test_prediction_db.py ssss
ai/tests/test_docker_files.py ...

XX passed
```

Si PostgreSQL n'est pas lancé, les tests PostgreSQL peuvent être `skipped`.

Ce n'est pas un échec.

---

## 13. Critères d'acceptation

| Critère | Attendu |
|---|---|
| Dataset générable | tests dataset OK |
| Préparation sans leakage | tests préparation OK |
| Moteur hybride fonctionnel | tests risk engine OK |
| API utilisable | tests API OK |
| PostgreSQL intégrable | tests intégration OK si DB active |
| Docker présent | tests Docker OK |

---

## 14. Limites

Les tests restent adaptés à un prototype.

Limites :

- les tests utilisent un dataset simulé réduit ;
- les tests ne valident pas une performance industrielle réelle ;
- les tests PostgreSQL sont dépendants d'un service externe ;
- les tests Docker vérifient les fichiers mais ne font pas encore un build complet ;
- la CI/CD sera ajoutée dans l'étape suivante.

---

## 15. Lien avec la MSPR

Cette étape répond à la partie test de l'application.

Elle montre que le projet ne repose pas uniquement sur une démonstration manuelle.

La solution possède maintenant :

```text
tests unitaires
tests API
tests intégration
tests configuration Docker
```

---

## 16. Phrase pour la soutenance

> Nous avons ajouté une suite de tests automatisés avec pytest afin de vérifier la génération des données, la préparation, le moteur hybride, l'API, l'intégration PostgreSQL et la configuration Docker. Cela permet de sécuriser le prototype et de préparer l'intégration continue.

---

## 17. Synthèse

La chaîne testée devient :

```text
MECHA simulated data
   ↓
data preparation
   ↓
hybrid risk engine
   ↓
FastAPI
   ↓
PostgreSQL
   ↓
Docker configuration
```

Cette étape prépare directement l'étape suivante :

```text
CI/CD avec GitHub Actions
```