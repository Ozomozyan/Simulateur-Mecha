# MSPR 2 MECHA - README et guide de démarrage technique

## 1. Objectif

Cette étape met à jour le README principal du repository.

Le README doit permettre à un évaluateur, un formateur ou un membre de l'équipe de comprendre rapidement :

- le contexte du projet ;
- l'objectif métier ;
- l'architecture ;
- les commandes d'exécution ;
- les tests ;
- Docker ;
- Grafana ;
- la CI/CD ;
- les limites du prototype.

---

## 2. Pourquoi cette étape est importante ?

Un projet applicatif ne se juge pas seulement sur son code.

Il doit aussi être compréhensible, reproductible et démontrable.

Le README sert de porte d'entrée du projet.

Il répond aux questions :

```text
Qu'est-ce que le projet fait ?
Comment le lancer ?
Comment le tester ?
Comment montrer la valeur métier ?
```

---

## 3. Fichier modifié

Le fichier principal modifié est :

```text
README.md
```

Cette documentation d'étape est ajoutée dans :

```text
docs/mspr2/14_readme_et_demarrage.md
```

---

## 4. Contenu ajouté au README

Le README contient maintenant :

| Section | Objectif |
|---|---|
| Présentation | expliquer le projet MECHA Predict AI |
| Objectif métier | expliquer la maintenance prédictive |
| Architecture | montrer la chaîne complète |
| Stack technique | lister les outils |
| Structure repo | aider à naviguer dans les fichiers |
| Prérequis | préparer l'environnement |
| Exécution locale | lancer la solution sans Docker |
| Exécution Docker | lancer la stack conteneurisée |
| Dashboard Grafana | accéder au cockpit IA |
| Tests | lancer pytest |
| CI locale | lancer le script de contrôle |
| GitHub Actions | expliquer la CI |
| Hybrid Risk Engine | expliquer la brique IA principale |
| Démo jury | donner un scénario clair |
| Problèmes fréquents | aider au dépannage |
| Limites | rester honnête |
| Roadmap | montrer les évolutions possibles |

---

## 5. Commandes principales documentées

### Génération et entraînement

```powershell
python ai/src/generate_ai_dataset.py
python ai/src/prepare_dataset.py
python ai/src/train_models.py
python -m ai.src.train_risk_engine
```

### API locale

```powershell
python -m uvicorn ai.src.api_db:app --host 0.0.0.0 --port 8001 --reload
```

### Docker

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d --build postgres grafana ai-api
```

### Tests

```powershell
pytest
```

### CI locale

```powershell
.\scripts\run_ci_local.ps1
```

---

## 6. Scénario de démonstration documenté

Le README contient un scénario de soutenance :

```text
1. lancer Docker
2. ouvrir Swagger
3. vérifier /health
4. tester /demo/zaz-cnc02
5. stocker une prédiction
6. générer des données dashboard
7. ouvrir Grafana
8. présenter les machines à risque
```

Ce scénario aide à éviter une démonstration improvisée.

---

## 7. Lien avec les critères MSPR

| Critère MSPR | Réponse dans le README |
|---|---|
| architecture | schéma global |
| développement applicatif | API + PostgreSQL + Grafana |
| IA | modèles + moteur hybride |
| tests | commandes pytest |
| CI/CD | GitHub Actions + script local |
| déploiement | Docker Compose |
| documentation utilisateur/technique | guide de lancement |
| limites et amélioration continue | section limites + roadmap |

---

## 8. Limites

Le README reste une documentation de démarrage.

Il ne remplace pas :

- le rapport final ;
- la documentation utilisateur métier ;
- le plan de conduite du changement ;
- la documentation de validation et déploiement ;
- les slides de soutenance.

Ces documents sont prévus dans les étapes suivantes.

---

## 9. Phrase pour la soutenance

> Nous avons mis à jour le README pour que le projet soit reproductible : un évaluateur peut comprendre l'architecture, générer les données, entraîner l'IA, lancer l'API, démarrer Docker, ouvrir Grafana et exécuter les tests à partir d'un point d'entrée unique.

---

## 10. Synthèse

Cette étape rend le repository plus professionnel.

Le projet possède maintenant :

```text
un README clair
des commandes de lancement
un scénario de démonstration
des commandes de test
des commandes Docker
des explications sur l'IA
```

Cela prépare la suite :

```text
guide utilisateur métier
conduite du changement
plan de validation et déploiement
rapport final
```