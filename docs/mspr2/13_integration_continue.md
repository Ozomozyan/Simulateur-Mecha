# MSPR 2 MECHA - Intégration continue

## 1. Objectif

Cette étape ajoute une intégration continue avec GitHub Actions.

L'objectif est de vérifier automatiquement que le projet MECHA Predict AI reste fonctionnel après chaque évolution du code.

La CI vérifie :

```text
installation des dépendances
génération du dataset
préparation des données
entraînement des modèles
entraînement du moteur hybride
tests unitaires
tests API
tests PostgreSQL
build Docker
```

---

## 2. Pourquoi ajouter une CI ?

Dans un projet applicatif, il ne suffit pas que le prototype fonctionne une fois sur un poste local.

Il faut pouvoir vérifier automatiquement que les modifications futures ne cassent pas :

- la génération des données ;
- la préparation du dataset ;
- l'entraînement IA ;
- le moteur hybride ;
- l'API ;
- l'intégration PostgreSQL ;
- la dockerisation.

La CI permet de sécuriser le projet.

---

## 3. Fichiers ajoutés

Cette étape ajoute :

```text
.github/workflows/ci-mspr2-ai.yml
scripts/run_ci_local.ps1
docs/mspr2/13_integration_continue.md
```

---

## 4. Workflow GitHub Actions

Le fichier principal est :

```text
.github/workflows/ci-mspr2-ai.yml
```

Il se déclenche sur :

```text
push
pull_request
workflow_dispatch
```

Branches surveillées :

```text
main
mspr2-ai-predictive-maintenance
```

---

## 5. Étapes exécutées par la CI

| Étape | Rôle |
|---|---|
| Checkout repository | récupérer le code |
| Set up Python | installer Python 3.11 |
| Install dependencies | installer les librairies Python |
| Generate dataset | créer les données simulées MECHA |
| Prepare dataset | produire train/test et features |
| Train models | entraîner baseline, Isolation Forest, Random Forest, Gradient Boosting |
| Train hybrid engine | entraîner le MECHA Hybrid Risk Engine |
| Run tests | exécuter les tests pytest |
| Start PostgreSQL | lancer la base pour les tests d'intégration |
| Integration tests | vérifier stockage et lecture PostgreSQL |
| Build Docker image | vérifier que l'API IA est conteneurisable |
| Upload reports | conserver les rapports IA comme artefacts |

---

## 6. Dataset utilisé en CI

Pour accélérer l'intégration continue, le dataset généré en CI utilise une fréquence réduite :

```bash
python ai/src/generate_ai_dataset.py --days 14 --freq-min 60 --seed 42
```

Cela garde les scénarios principaux tout en réduisant le temps d'exécution.

Le dataset complet peut toujours être généré localement avec la fréquence par défaut :

```bash
python ai/src/generate_ai_dataset.py
```

---

## 7. Tests exécutés

La CI exécute d'abord les tests hors intégration :

```bash
pytest -m "not integration"
```

Puis elle lance PostgreSQL et exécute les tests d'intégration :

```bash
pytest ai/tests/test_prediction_db.py -m integration
```

Cela permet de séparer :

- les tests autonomes ;
- les tests nécessitant un service externe.

---

## 8. PostgreSQL dans la CI

PostgreSQL est lancé avec Docker Compose :

```bash
docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d postgres
```

Le workflow attend ensuite que PostgreSQL soit prêt avec :

```bash
pg_isready -U mecha -d mecha
```

Les tests d'intégration utilisent :

```text
postgresql://mecha:mecha@localhost:5432/mecha
```

---

## 9. Build Docker

La CI vérifie aussi que l'image Docker de l'API IA peut être construite :

```bash
docker compose -f docker-compose.yml -f docker-compose.ai.yml build ai-api
```

Cela permet de détecter rapidement :

- une dépendance manquante ;
- un problème de Dockerfile ;
- un fichier absent ;
- une erreur d'import Python dans l'image.

---

## 10. Artefacts CI

La CI sauvegarde plusieurs fichiers comme artefacts :

```text
ai/models/model_report.json
ai/models/model_comparison.csv
ai/models/risk_engine_report.json
ai/models/risk_engine_predictions_test.csv
ai/models/risk_engine_component_summary.csv
ai/models/risk_engine_feature_importance.csv
ai/data/processed/preparation_report.json
```

Ces fichiers peuvent être récupérés depuis GitHub Actions.

Ils servent de preuves techniques pour :

- la préparation des données ;
- l'évaluation des modèles ;
- le comportement du moteur hybride.

---

## 11. Script de CI locale

Un script local est ajouté :

```text
scripts/run_ci_local.ps1
```

Il permet de lancer les étapes principales avant de pousser le code.

Commande complète :

```powershell
.\scripts\run_ci_local.ps1
```

Sans tests PostgreSQL :

```powershell
.\scripts\run_ci_local.ps1 -SkipIntegration
```

Sans build Docker :

```powershell
.\scripts\run_ci_local.ps1 -SkipDockerBuild
```

Sans PostgreSQL ni Docker build :

```powershell
.\scripts\run_ci_local.ps1 -SkipIntegration -SkipDockerBuild
```

---

## 12. Commande GitHub Actions

La CI s'exécute automatiquement après un push.

Elle peut aussi être lancée manuellement depuis GitHub :

```text
Actions → MSPR2 MECHA AI CI → Run workflow
```

---

## 13. Commandes locales recommandées

Avant de pousser, il est recommandé d'exécuter :

```powershell
.\scripts\run_ci_local.ps1
```

Ou au minimum :

```powershell
pytest
```

Puis :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml build ai-api
cd ..
```

---

## 14. Résultat attendu

Le résultat attendu dans GitHub Actions est :

```text
AI pipeline, tests and Docker build: success
```

Localement, le résultat attendu est :

```text
Local CI completed successfully
```

---

## 15. Lien avec les critères MSPR

Cette étape répond au critère d'intégration continue.

Elle prouve que la solution est contrôlée automatiquement.

| Critère MSPR | Réponse |
|---|---|
| appliquer l'intégration continue | GitHub Actions |
| vérifier la conformité applicative | tests pytest |
| vérifier l'intégration | PostgreSQL integration tests |
| vérifier le déploiement | Docker build |
| produire des preuves | rapports sauvegardés en artefacts |

---

## 16. Limites

La CI reste adaptée à un prototype.

Limites actuelles :

- pas encore de déploiement automatique ;
- pas encore de registry Docker privée ;
- pas encore de scan de sécurité ;
- pas encore de tests end-to-end Grafana ;
- les secrets sont encore en clair dans Docker Compose pour le prototype.

---

## 17. Roadmap

Évolutions possibles :

| Évolution | Objectif |
|---|---|
| ajout d'un scan sécurité | détecter les vulnérabilités |
| push image vers registry | préparer un déploiement réel |
| tests API dans Docker | vérifier l'API conteneurisée |
| tests Grafana | vérifier que le dashboard se charge |
| déploiement staging | simuler une livraison complète |

---

## 18. Phrase pour la soutenance

> Nous avons mis en place une intégration continue GitHub Actions qui reconstruit le pipeline IA, entraîne le moteur hybride, exécute les tests, vérifie PostgreSQL et construit l'image Docker de l'API. Cela permet de sécuriser chaque évolution du prototype.

---

## 19. Synthèse

Avec cette étape, le projet possède maintenant :

```text
tests automatisés
intégration PostgreSQL vérifiée
build Docker vérifié
rapports IA sauvegardés
workflow GitHub Actions
```

La solution devient plus professionnelle et mieux alignée avec les attentes MSPR.