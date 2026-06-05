# MSPR 2 MECHA - Modèles IA et évaluation

## 1. Objectif de cette étape

Cette étape consiste à entraîner et évaluer plusieurs modèles d'intelligence artificielle pour le cas d'usage de maintenance prédictive MECHA.

Le but est de prédire si une machine présente un risque d'événement critique dans les prochaines 24 heures.

La cible du modèle est :

```text
failure_next_24h
```

Valeurs possibles :

| Valeur | Signification |
|---|---|
| 0 | Aucun événement critique attendu dans les prochaines 24 heures |
| 1 | Événement critique attendu dans les prochaines 24 heures |

---

## 2. Script utilisé

L'entraînement et l'évaluation des modèles sont réalisés par le script :

```text
ai/src/train_models.py
```

Commande d'exécution depuis la racine du projet :

```bash
python ai/src/train_models.py
```

---

## 3. Fichiers d'entrée

Le script utilise les fichiers produits lors de la préparation des données :

```text
ai/data/processed/mecha_ai_train.csv
ai/data/processed/mecha_ai_test.csv
ai/data/processed/feature_columns.json
```

Le fichier `feature_columns.json` permet de garantir que les mêmes variables sont utilisées entre l'entraînement, l'évaluation et plus tard l'API de prédiction.

---

## 4. Fichiers de sortie

Après exécution, le script génère les fichiers suivants :

```text
ai/models/baseline_metrics.json
ai/models/isolation_forest_model.joblib
ai/models/random_forest_model.joblib
ai/models/gradient_boosting_model.joblib
ai/models/best_model.joblib
ai/models/model_report.json
ai/models/model_comparison.csv
ai/models/confusion_matrix_best_model.png
ai/models/feature_importance_random_forest.png
ai/models/feature_importance_random_forest.csv
ai/models/feature_importance_best_model.csv
```

Ces fichiers servent à documenter et démontrer le fonctionnement du module IA.

---

## 5. Pourquoi comparer plusieurs approches ?

Le cahier des charges demande de mettre en œuvre une démarche complète de solution IA, depuis les données jusqu'à l'évaluation des résultats.

Dans un projet professionnel, on ne choisit pas un modèle au hasard.

On compare plusieurs approches afin de justifier le modèle retenu.

Dans ce projet, nous comparons :

1. une baseline métier ;
2. un modèle non supervisé ;
3. un modèle supervisé interprétable ;
4. un modèle supervisé plus performant sur données tabulaires.

Cette comparaison montre que le choix du modèle est argumenté.

---

## 6. Modèle 1 : baseline métier

### Principe

La baseline métier est une règle simple.

Elle classe une machine comme à risque si plusieurs signaux faibles sont présents :

- température élevée ;
- vibration élevée ;
- puissance élevée ;
- maintenance ancienne ;
- dérive du temps de cycle ;
- arrêts récents.

### Pourquoi l'utiliser ?

Cette baseline sert de point de comparaison.

Elle répond à une question simple :

> Le machine learning fait-il mieux qu'une règle métier basique ?

Si le modèle IA n'apporte pas de valeur par rapport à une règle simple, son intérêt doit être remis en question.

### Avantages

| Avantage | Explication |
|---|---|
| Très explicable | Les règles sont lisibles par les métiers |
| Facile à maintenir | Les seuils peuvent être ajustés |
| Très rapide | Aucun entraînement nécessaire |

### Limites

| Limite | Explication |
|---|---|
| Peu adaptatif | Ne découvre pas de relations complexes |
| Seuils manuels | Dépend de valeurs choisies à l'avance |
| Risque de faux positifs | Peut déclencher trop d'alertes |

---

## 7. Modèle 2 : Isolation Forest

### Principe

Isolation Forest est un modèle de détection d'anomalies.

Il cherche les observations qui semblent différentes du comportement normal.

Dans notre cas, il analyse les données machines et signale les comportements atypiques.

### Pourquoi l'utiliser ?

Dans un vrai contexte industriel, les labels de panne sont souvent rares ou incomplets.

Il est donc utile d'avoir une approche qui ne dépend pas entièrement de données labellisées.

Ce modèle est cohérent avec la maintenance prédictive, car il peut détecter des signaux faibles avant un événement critique.

### Avantages

| Avantage | Explication |
|---|---|
| Fonctionne sans labels complets | Utile si les historiques de panne sont incomplets |
| Adapté aux anomalies | Repère des comportements atypiques |
| Facile à intégrer | Disponible dans scikit-learn |

### Limites

| Limite | Explication |
|---|---|
| Pas une vraie prédiction de panne | Il détecte l'anormal, pas forcément une panne |
| Sensible au seuil | Le taux d'anomalies doit être calibré |
| Interprétation métier nécessaire | Une anomalie doit être analysée par la maintenance |

---

## 8. Modèle 3 : Random Forest Classifier

### Principe

Random Forest est un modèle supervisé composé de plusieurs arbres de décision.

Chaque arbre apprend une partie du problème et la forêt combine les résultats.

Dans ce projet, il apprend à prédire :

```text
failure_next_24h = 0 ou 1
```

### Pourquoi l'utiliser ?

Random Forest est adapté à ce prototype pour plusieurs raisons :

- il fonctionne bien sur données tabulaires ;
- il gère des relations non linéaires ;
- il est plus explicable qu'un réseau de neurones ;
- il permet d'obtenir une importance des variables ;
- il est robuste pour un premier prototype.

### Avantages

| Avantage | Explication |
|---|---|
| Bon modèle de référence supervisé | Convient aux données industrielles tabulaires |
| Interprétable | Feature importance disponible |
| Robuste | Moins sensible au bruit qu'un arbre unique |
| Facile à expliquer au jury | Logique proche d'un ensemble de règles |

### Limites

| Limite | Explication |
|---|---|
| Peut être moins performant qu'un boosting | Certains modèles boostés peuvent mieux optimiser |
| Pas naturellement séquentiel | Il ne modélise pas directement la temporalité comme un LSTM |
| Besoin de labels | Nécessite une cible fiable |

---

## 9. Modèle 4 : Gradient Boosting Classifier

### Principe

Gradient Boosting est un modèle supervisé basé sur une succession d'arbres.

Chaque arbre corrige les erreurs du précédent.

Cette famille de modèles est souvent performante sur les données tabulaires.

Dans ce projet, il sert de modèle supervisé plus avancé que Random Forest.

### Pourquoi ne pas utiliser directement XGBoost ou LightGBM ?

XGBoost et LightGBM sont de très bons modèles pour les données tabulaires.

Cependant, pour un prototype pédagogique, Gradient Boosting de scikit-learn présente plusieurs avantages :

- installation plus simple ;
- moins de risque de problème de dépendances ;
- intégration directe avec scikit-learn ;
- compréhension plus facile pour la soutenance ;
- logique proche des modèles de boosting demandés dans une démarche professionnelle.

XGBoost ou LightGBM sont donc positionnés comme amélioration possible dans la roadmap.

### Avantages

| Avantage | Explication |
|---|---|
| Souvent performant | Bon sur les données tabulaires |
| Apprentissage progressif | Corrige les erreurs successivement |
| Modèle sérieux pour comparaison | Plus avancé qu'une baseline simple |

### Limites

| Limite | Explication |
|---|---|
| Plus sensible au paramétrage | Peut nécessiter du tuning |
| Moins simple qu'une Random Forest | Explication un peu plus technique |
| Toujours dépendant des labels | Nécessite une cible fiable |

---

## 10. Pourquoi ne pas utiliser LSTM ou Transformer dans le prototype ?

Les modèles LSTM, GRU, Transformers ou Autoencoders peuvent être pertinents pour des séries temporelles industrielles.

Cependant, ils nécessitent généralement :

- beaucoup plus d'historique ;
- de nombreuses séquences de panne ;
- un découpage en fenêtres temporelles ;
- plus de temps d'entraînement ;
- plus d'efforts d'explicabilité ;
- plus de complexité de déploiement.

Dans notre contexte, le dataset est simulé et le prototype doit rester démontrable, compréhensible et maintenable.

Ces modèles avancés sont donc positionnés en roadmap industrielle, après validation sur données réelles.

---

## 11. Métriques utilisées

Les modèles sont évalués avec les métriques suivantes :

| Métrique | Signification |
|---|---|
| Accuracy | proportion globale de prédictions correctes |
| Precision | parmi les alertes prédites, proportion réellement à risque |
| Recall | capacité à détecter les vraies machines à risque |
| F1-score | équilibre entre precision et recall |
| ROC-AUC | capacité du modèle à séparer les classes |
| Matrice de confusion | détail des vrais/faux positifs et vrais/faux négatifs |

---

## 12. Pourquoi le recall est important ?

Dans la maintenance prédictive, rater une machine réellement à risque peut provoquer :

- un arrêt non planifié ;
- une perte de production ;
- une hausse des coûts ;
- une dégradation qualité ;
- une intervention corrective en urgence.

Le recall est donc une métrique importante car il mesure la capacité du modèle à détecter les cas à risque.

Cependant, il ne faut pas uniquement maximiser le recall.

Un modèle qui signale tout comme critique aurait un bon recall, mais créerait trop de fausses alertes.

C'est pourquoi nous utilisons aussi la precision et le F1-score.

---

## 13. Sélection du meilleur modèle

Le script sélectionne le meilleur modèle selon la logique suivante :

1. meilleur F1-score ;
2. en cas d'égalité, meilleur recall ;
3. en cas d'égalité, meilleure precision.

Cette méthode donne un compromis entre performance globale et utilité métier.

Le meilleur modèle est sauvegardé dans :

```text
ai/models/best_model.joblib
```

---

## 14. Interprétation attendue des résultats

Les résultats sont disponibles dans :

```text
ai/models/model_report.json
ai/models/model_comparison.csv
```

Le fichier `model_comparison.csv` permet de comparer rapidement les modèles.

Exemple de lecture :

| Modèle | Interprétation |
|---|---|
| Baseline métier | point de comparaison simple |
| Isolation Forest | utile pour détecter les comportements atypiques |
| Random Forest | modèle supervisé robuste et explicable |
| Gradient Boosting | modèle supervisé plus avancé |

Le modèle retenu n'est pas choisi parce qu'il est "le plus compliqué", mais parce qu'il donne le meilleur compromis entre performance, explicabilité et intégration.

---

## 15. Feature importance

La Random Forest permet d'obtenir une importance des variables.

Les fichiers générés sont :

```text
ai/models/feature_importance_random_forest.csv
ai/models/feature_importance_random_forest.png
```

Ces résultats permettent d'expliquer au jury quelles variables influencent le plus les prédictions.

Exemples de variables potentiellement importantes :

- vibration_rms ;
- power_kw ;
- temperature_c ;
- days_since_maintenance ;
- downtime_last_24h_min ;
- sensor_anomaly_count.

---

## 16. Matrice de confusion

La matrice de confusion du meilleur modèle est sauvegardée ici :

```text
ai/models/confusion_matrix_best_model.png
```

Elle permet d'expliquer :

| Élément | Signification |
|---|---|
| vrai négatif | machine normale correctement prédite normale |
| faux positif | machine normale prédite à risque |
| faux négatif | machine à risque non détectée |
| vrai positif | machine à risque correctement détectée |

Dans un projet de maintenance prédictive, les faux négatifs sont particulièrement critiques.

---

## 17. Limites des résultats

Les résultats obtenus doivent être interprétés avec prudence.

Limites principales :

- les données sont simulées ;
- les règles de panne sont simplifiées ;
- le volume d'historique reste limité ;
- les comportements réels des machines peuvent être plus complexes ;
- les performances devront être validées avec de vraies données industrielles.

Le prototype démontre une faisabilité technique, pas une garantie de performance en production.

---

## 18. Utilisation dans la soutenance

Phrase simple à utiliser :

> Nous avons comparé plusieurs approches : une baseline métier, un modèle non supervisé de détection d'anomalies, puis deux modèles supervisés basés sur des arbres. Cette comparaison nous permet de justifier le modèle retenu, non pas parce qu'il est le plus complexe, mais parce qu'il offre le meilleur compromis entre performance, explicabilité et intégration dans le cockpit MECHA.

---

## 19. Lien avec l'application

Le meilleur modèle sauvegardé dans :

```text
ai/models/best_model.joblib
```

sera utilisé dans l'étape suivante par l'API IA.

L'API recevra des données machine, calculera une prédiction et retournera :

- un score de risque ;
- un niveau de risque ;
- les facteurs principaux ;
- une recommandation métier.

Ces résultats seront ensuite stockés dans PostgreSQL et affichés dans le dashboard de maintenance IA.

---

## 20. Synthèse

Cette étape transforme le dataset préparé en véritable module IA.

Elle permet de démontrer :

- une démarche comparative ;
- une sélection argumentée du modèle ;
- une évaluation avec métriques ;
- une interprétation métier ;
- une préparation à l'intégration applicative.

La suite du projet consiste à exposer le modèle via une API et à intégrer les prédictions dans le cockpit MECHA.