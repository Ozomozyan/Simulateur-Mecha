# MSPR 2 MECHA - MECHA Hybrid Risk Engine

## 1. Objectif

Cette étape ajoute une couche avancée au prototype IA MECHA.

Jusqu'à présent, le projet entraînait plusieurs modèles séparés :

- baseline métier ;
- Isolation Forest ;
- Random Forest ;
- Gradient Boosting.

Cette approche est correcte pour comparer des modèles, mais elle reste limitée si l'on veut présenter une solution industrielle complète.

Nous ajoutons donc un moteur spécifique au contexte MECHA :

```text
MECHA Hybrid Risk Engine
```

Ce moteur combine plusieurs signaux pour produire un score final de risque machine.

---

## 2. Pourquoi ne pas utiliser uniquement Random Forest ?

Le modèle Random Forest donne de bons résultats sur le dataset simulé.

Cependant, dans un vrai contexte industriel, utiliser uniquement un modèle supervisé pose plusieurs limites :

| Limite | Explication |
|---|---|
| Labels rares | Les pannes réelles sont peu fréquentes |
| Labels incomplets | Certaines pannes ne sont pas correctement historisées |
| Données bruitées | Les capteurs peuvent produire des valeurs aberrantes |
| Changements machine | Une machine peut évoluer dans le temps |
| Besoin d'explication | Les métiers doivent comprendre pourquoi une alerte est déclenchée |

Pour cette raison, une solution plus solide consiste à combiner plusieurs approches.

---

## 3. Principe du moteur hybride

Le moteur hybride calcule trois scores principaux :

```text
failure_probability
anomaly_score
degradation_index
```

Puis il les fusionne dans un score final :

```text
final_risk_score
```

Architecture logique :

```text
Données machine préparées
        ↓
Modèle supervisé
        ↓
failure_probability
        ↓
Détection d'anomalie
        ↓
anomaly_score
        ↓
Profils machine + règles métier
        ↓
degradation_index
        ↓
Fusion pondérée
        ↓
final_risk_score
        ↓
risk_level + recommandation
```

---

## 4. Composant 1 - Probabilité de panne supervisée

Le premier composant est un modèle supervisé.

Il apprend à prédire la cible :

```text
failure_next_24h
```

Cette cible indique si une machine risque d'avoir un événement critique dans les prochaines 24 heures.

Le modèle utilisé dans le moteur est un Random Forest Classifier.

### Pourquoi Random Forest ?

| Raison | Justification |
|---|---|
| Adapté aux données tabulaires | Les données MECHA sont structurées en colonnes |
| Robuste | Il gère bien le bruit et les relations non linéaires |
| Interprétable | Il fournit une importance des variables |
| Compréhensible | Plus facile à expliquer qu'un réseau de neurones |
| Cohérent prototype | Bon compromis entre performance et simplicité |

La sortie de ce composant est :

```text
failure_probability
```

Exemple :

```text
failure_probability = 0.78
```

Cela signifie que le modèle supervisé estime un risque élevé d'événement critique.

---

## 5. Composant 2 - Score d'anomalie

Le deuxième composant est un modèle non supervisé :

```text
Isolation Forest
```

Il apprend le comportement normal des machines, principalement à partir des observations non critiques.

Son rôle est de détecter si une ligne de données ressemble à un comportement atypique.

La sortie est :

```text
anomaly_score
```

Ce score est normalisé entre 0 et 1.

| Score | Interprétation |
|---|---|
| proche de 0 | comportement normal |
| proche de 1 | comportement anormal |

### Pourquoi ce composant est important ?

Dans l'industrie, toutes les pannes ne sont pas bien labellisées.

Un modèle non supervisé permet donc de détecter des comportements suspects même si aucun label de panne précis n'existe.

---

## 6. Composant 3 - Index de dégradation métier

Le troisième composant est spécifique à MECHA.

Il ne s'agit pas seulement d'un modèle statistique.

C'est un score métier qui compare une machine à son comportement normal.

Le moteur calcule d'abord des profils de référence :

```text
profil normal par usine + machine
profil normal par type de machine
profil global
```

Exemple :

```text
PLANT_ES_ZAZ / CNC-02
température normale
vibration normale
puissance normale
temps de cycle normal
```

Ensuite, il calcule des écarts.

---

## 7. Variables utilisées dans l'index de dégradation

L'index de dégradation utilise plusieurs composants :

| Composant | Sens métier |
|---|---|
| vibration_deviation | vibration supérieure au profil normal |
| temperature_deviation | température supérieure au profil normal |
| power_deviation | consommation électrique supérieure au profil normal |
| cycle_deviation | temps de cycle supérieur au profil normal |
| maintenance_age | maintenance ancienne |
| downtime_history | arrêts récents sur 24h |
| sensor_flags | nombre de flags capteurs anormaux |
| trend | tendance récente à la hausse |

Chaque composant est ramené entre 0 et 1.

---

## 8. Exemple simple

Une machine CNC-02 a habituellement :

```text
vibration normale = 0.16
```

Aujourd'hui, elle a :

```text
vibration actuelle = 0.34
```

Le moteur détecte donc un écart important par rapport à son propre profil.

Cet écart augmente :

```text
vibration_deviation
```

Si en plus la température, la puissance et l'âge de maintenance augmentent, l'index de dégradation devient élevé.

---

## 9. Fusion finale

Le score final est calculé par fusion pondérée :

```text
final_risk_score =
    55% failure_probability
  + 25% anomaly_score
  + 20% degradation_index
```

Ces poids sont des hypothèses de prototype.

Ils sont justifiés ainsi :

| Composant | Poids | Justification |
|---|---:|---|
| failure_probability | 55% | le modèle supervisé reste le signal principal |
| anomaly_score | 25% | utile pour détecter des comportements inconnus |
| degradation_index | 20% | apporte l'explication métier et la comparaison au profil machine |

Dans une version industrielle, ces poids seraient recalibrés avec des données réelles et les retours des équipes maintenance.

---

## 10. Niveaux de risque

Le score final est transformé en niveau métier.

| Score final | Niveau | Interprétation |
|---|---|---|
| inférieur à 0.50 | normal | machine suivie normalement |
| 0.50 à 0.79 | warning | machine à surveiller |
| 0.80 ou plus | critical | inspection recommandée sous 24h |

---

## 11. Sortie du moteur

Pour chaque machine, le moteur retourne :

```json
{
  "model_name": "mecha_hybrid_risk_engine",
  "model_version": "v1",
  "failure_probability": 0.78,
  "anomaly_score": 0.66,
  "degradation_index": 0.91,
  "final_risk_score": 0.80,
  "risk_level": "critical",
  "failure_next_24h": true,
  "main_factors": [
    "Vibration above machine baseline",
    "Maintenance age is high",
    "Power consumption above machine baseline"
  ],
  "recommendation": "Plan maintenance inspection within 24 hours"
}
```

Cette sortie est plus riche qu'une simple prédiction 0/1.

Elle donne une information exploitable par les métiers.

---

## 12. Fichiers créés

Cette étape ajoute :

```text
ai/src/mecha_risk_engine.py
ai/src/train_risk_engine.py
docs/mspr2/08_mecha_hybrid_risk_engine.md
```

Après entraînement, les fichiers générés sont :

```text
ai/models/mecha_risk_engine.joblib
ai/models/risk_engine_report.json
ai/models/risk_engine_predictions_test.csv
ai/models/risk_engine_component_summary.csv
ai/models/risk_engine_feature_importance.csv
```

---

## 13. Commande d'exécution

Depuis la racine du projet :

```bash
python ai/src/train_risk_engine.py
```

Prérequis :

```bash
python ai/src/generate_ai_dataset.py
python ai/src/prepare_dataset.py
python ai/src/train_models.py
```

---

## 14. Rapport généré

Le fichier principal de reporting est :

```text
ai/models/risk_engine_report.json
```

Il contient :

- le résumé du dataset ;
- la configuration du moteur ;
- les poids utilisés ;
- les seuils de risque ;
- les métriques d'évaluation ;
- la distribution des niveaux de risque ;
- des exemples de lignes utiles pour la soutenance ;
- les limites du prototype.

---

## 15. Pourquoi ce moteur répond mieux au besoin MSPR ?

Le sujet MSPR ne demande pas seulement d'entraîner un modèle.

Il demande de concevoir une solution applicative adaptée à un environnement technique et métier.

Le moteur hybride répond mieux à cette attente car il relie :

| Attente | Réponse du moteur |
|---|---|
| prédiction IA | modèle supervisé |
| détection d'anomalie | Isolation Forest |
| compréhension métier | index de dégradation |
| décision opérationnelle | risk_level + recommendation |
| intégration applicative | sortie structurée pour API/PostgreSQL/Grafana |
| traçabilité | rapport JSON et facteurs explicatifs |

---

## 16. Différence avec un modèle classique

### Modèle classique

```text
features → modèle → 0 ou 1
```

### MECHA Hybrid Risk Engine

```text
features
   ↓
probabilité de panne
   ↓
score d'anomalie
   ↓
score de dégradation
   ↓
score final
   ↓
niveau de risque
   ↓
facteurs explicatifs
   ↓
recommandation métier
```

Cette structure est plus proche d'un outil d'aide à la décision industriel.

---

## 17. Limites

Le moteur reste un prototype.

Limites principales :

- les données sont simulées ;
- les poids de fusion sont définis par hypothèse ;
- les profils machines sont calculés sur un historique limité ;
- les seuils doivent être validés avec les équipes terrain ;
- les résultats ne doivent pas être utilisés en production sans validation réelle ;
- le moteur ne remplace pas un responsable maintenance.

---

## 18. Roadmap industrielle

Pour aller plus loin, MECHA pourrait ajouter :

| Évolution | Objectif |
|---|---|
| recalibrage des poids | adapter le score aux données réelles |
| suivi du drift modèle | détecter quand le modèle devient moins fiable |
| seuils par type de machine | adapter normal/warning/critical selon les machines |
| intégration GMAO | créer une demande d'intervention maintenance |
| apprentissage continu | réentraîner avec les nouveaux événements |
| validation terrain | comparer les alertes avec les interventions réelles |

---

## 19. Phrase pour la soutenance

Phrase simple à utiliser :

> Nous ne nous sommes pas limités à un modèle Random Forest. Nous avons conçu un moteur hybride spécifique à MECHA, qui combine la probabilité de panne, la détection d'anomalie et un index de dégradation métier. Cela permet d'obtenir un score de risque plus explicable et plus exploitable par les équipes maintenance.

---

## 20. Synthèse

Le MECHA Hybrid Risk Engine est la brique IA avancée du projet.

Il transforme une simple prédiction en véritable aide à la décision :

```text
probabilité + anomalie + dégradation
        ↓
score de risque final
        ↓
niveau de risque
        ↓
explication
        ↓
recommandation
```

Cette étape renforce fortement la valeur du projet pour la soutenance.