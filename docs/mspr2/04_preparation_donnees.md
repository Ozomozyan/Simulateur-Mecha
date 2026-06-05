# MSPR 2 MECHA - Préparation des données pour l'apprentissage automatique

## 1. Objectif de cette étape

Après la génération du dataset IA, une étape de préparation est nécessaire avant l'entraînement des modèles de machine learning.

Le but de cette étape est de transformer le fichier préparé métier :

```text
ai/data/processed/mecha_ai_dataset.csv
```

en fichiers directement utilisables par les modèles :

```text
ai/data/processed/mecha_ai_modeling.csv
ai/data/processed/mecha_ai_train.csv
ai/data/processed/mecha_ai_test.csv
ai/data/processed/feature_columns.json
ai/data/processed/preparation_report.json
```

Cette étape est importante car un modèle IA ne doit pas être entraîné directement sur toutes les colonnes disponibles.

Certaines colonnes sont utiles pour la traçabilité ou l'affichage métier, mais ne doivent pas être utilisées comme variables d'entrée du modèle.

---

## 2. Script utilisé

La préparation est réalisée par le script :

```text
ai/src/prepare_dataset.py
```

Commande d'exécution depuis la racine du projet :

```bash
python ai/src/prepare_dataset.py
```

Le script prend en entrée le fichier :

```text
ai/data/processed/mecha_ai_dataset.csv
```

et produit les fichiers de modélisation.

---

## 3. Pourquoi préparer les données ?

Dans un projet de maintenance prédictive, la qualité de la préparation des données est aussi importante que le choix du modèle.

Sans préparation, le modèle pourrait :

- apprendre à partir de colonnes interdites ;
- utiliser une information future ;
- obtenir un score artificiellement élevé ;
- devenir impossible à expliquer ;
- produire des alertes non fiables ;
- être inutilisable dans une vraie application.

La préparation permet donc de construire un dataset propre, cohérent et défendable devant le jury.

---

## 4. Logique générale de préparation

Le pipeline de préparation suit les étapes suivantes :

```text
Dataset généré
      ↓
Vérification des colonnes obligatoires
      ↓
Nettoyage final des valeurs
      ↓
Sélection des features
      ↓
Exclusion des colonnes à risque de fuite
      ↓
Encodage des variables catégorielles
      ↓
Split temporel train/test
      ↓
Sauvegarde des fichiers de modélisation
      ↓
Création d'un rapport de préparation
```

---

## 5. Vérification des colonnes obligatoires

Le script vérifie que les colonnes nécessaires sont bien présentes.

Exemples de colonnes obligatoires :

| Colonne | Utilité |
|---|---|
| timestamp | nécessaire pour le split temporel |
| failure_next_24h | cible à prédire |
| temperature_c | feature capteur |
| vibration_rms | feature capteur |
| power_kw | feature capteur |
| cycle_time_s | feature production |
| days_since_maintenance | feature maintenance |
| plant_code | variable catégorielle |
| machine_code | variable catégorielle |
| state | état machine |
| shift | période de production |

Si une colonne attendue est absente, le script s'arrête avec un message clair.

---

## 6. Nettoyage final des valeurs

Le dataset généré est déjà nettoyé une première fois.

Cependant, avant l'entraînement, le script applique une sécurisation supplémentaire.

| Type de contrôle | Règle appliquée |
|---|---|
| valeurs numériques manquantes | remplacement par la médiane de la colonne |
| variables catégorielles manquantes | remplacement par UNKNOWN |
| température | bornée entre 0 et 120°C |
| vibration | bornée entre 0 et 2 |
| puissance | bornée entre 0 et 50 kW |
| temps de cycle | borné entre 0 et 300 secondes |
| taux de rebut | borné entre 0 et 1 |
| jours depuis maintenance | minimum 0 |

Cette étape donne au modèle des valeurs plus stables et évite des erreurs d'entraînement.

---

## 7. Sélection des variables explicatives

Les variables explicatives sont les colonnes utilisées par le modèle pour apprendre.

Elles sont réparties en deux catégories :

1. variables numériques ;
2. variables catégorielles.

---

## 8. Variables numériques utilisées

Les variables numériques sélectionnées sont :

```text
temperature_c
vibration_rms
power_kw
cycle_time_s
good_count
scrap_count
scrap_rate
days_since_maintenance
temperature_c_rolling_1h
temperature_c_rolling_6h
vibration_rms_rolling_1h
vibration_rms_rolling_6h
power_kw_rolling_1h
power_kw_rolling_6h
cycle_time_s_rolling_1h
cycle_time_s_rolling_6h
downtime_last_24h_min
hour
day_of_week
is_cnc
is_running
high_temperature_flag
high_vibration_flag
high_power_flag
old_maintenance_flag
cycle_drift_flag
sensor_anomaly_count
```

Ces variables sont cohérentes avec le cas d'usage de maintenance prédictive.

Elles permettent au modèle d'utiliser :

- l'état instantané de la machine ;
- l'évolution récente des capteurs ;
- l'historique court d'arrêts ;
- l'ancienneté de la maintenance ;
- des indicateurs métier simples.

---

## 9. Variables catégorielles utilisées

Les variables catégorielles sélectionnées sont :

```text
plant_code
line_code
machine_code
machine_type
state
shift
```

Ces variables permettent au modèle de prendre en compte :

- l'usine concernée ;
- la ligne de production ;
- la machine ;
- le type de machine ;
- l'état de fonctionnement ;
- le shift de production.

---

## 10. Encodage des variables catégorielles

Les modèles classiques de machine learning ne comprennent pas directement les valeurs textuelles comme :

```text
PLANT_ES_ZAZ
CNC-02
RUN
morning
```

Le script transforme donc ces colonnes en variables numériques grâce au one-hot encoding.

Exemple :

```text
machine_code = CNC-02
```

devient :

```text
machine_code_CNC-01 = 0
machine_code_CNC-02 = 1
machine_code_QC-01 = 0
```

Cette méthode est simple, lisible et adaptée à un prototype.

---

## 11. Colonnes exclues pour éviter les fuites de données

Certaines colonnes sont exclues volontairement.

| Colonne | Raison |
|---|---|
| failure_event | information directe utilisée pour construire le label |
| failure_next_24h | cible à prédire |
| risk_score_simulated | score de génération, pas une observation terrain |
| risk_level | dérivé du score et du label |
| recommendation | dérivée du niveau de risque |
| downtime_reason | peut contenir une information trop proche de l'événement |
| maintenance_event | peut être postérieur à la panne |
| maintenance_type | peut être postérieur à la panne |

Cette exclusion est essentielle.

Si ces colonnes étaient utilisées, le modèle pourrait obtenir des scores très élevés, mais de manière artificielle.

Cela s'appelle une fuite de données.

---

## 12. Cible du modèle

La cible principale est :

```text
failure_next_24h
```

Cette variable vaut :

| Valeur | Signification |
|---|---|
| 0 | aucun événement critique dans les prochaines 24 heures |
| 1 | événement critique attendu dans les prochaines 24 heures |

Le modèle doit apprendre à prédire cette cible à partir des variables disponibles avant l'événement.

---

## 13. Pourquoi utiliser un split temporel ?

Un split aléatoire pourrait mélanger des données du futur avec des données du passé.

Dans un cas de maintenance prédictive, ce serait moins réaliste.

Le projet utilise donc un split temporel :

```text
premiers 80% de la période simulée → entraînement
derniers 20% de la période simulée → test
```

Cela simule mieux une situation réelle :

> On entraîne le modèle sur l'historique, puis on teste sa capacité à prédire les événements futurs.

---

## 14. Fichiers produits

### 14.1 Dataset de modélisation complet

```text
ai/data/processed/mecha_ai_modeling.csv
```

Ce fichier contient :

- les colonnes de traçabilité ;
- la cible ;
- les features numériques ;
- les variables catégorielles encodées.

### 14.2 Dataset d'entraînement

```text
ai/data/processed/mecha_ai_train.csv
```

Ce fichier est utilisé pour entraîner les modèles.

### 14.3 Dataset de test

```text
ai/data/processed/mecha_ai_test.csv
```

Ce fichier est utilisé pour évaluer les modèles sur une période future simulée.

### 14.4 Liste des features

```text
ai/data/processed/feature_columns.json
```

Ce fichier contient la liste exacte des colonnes utilisées comme entrées du modèle.

Il sera réutilisé lors de l'entraînement et lors de l'API de prédiction.

### 14.5 Rapport de préparation

```text
ai/data/processed/preparation_report.json
```

Ce fichier contient :

- nombre de lignes en entrée ;
- nombre de lignes train ;
- nombre de lignes test ;
- distribution de la cible ;
- nombre de features ;
- date de séparation temporelle ;
- colonnes exclues.

---

## 15. Exemple de sortie attendue dans le terminal

Après exécution, le terminal affiche un résumé du type :

```text
Préparation du dataset terminée avec succès.

Fichiers générés :
- modeling: ai/data/processed/mecha_ai_modeling.csv
- train: ai/data/processed/mecha_ai_train.csv
- test: ai/data/processed/mecha_ai_test.csv
- features: ai/data/processed/feature_columns.json
- report: ai/data/processed/preparation_report.json

Résumé :
- Lignes input      : 30240
- Lignes modeling   : 30240
- Lignes train      : 24192
- Lignes test       : 6048
- Nombre de features: ...
```

Les nombres exacts peuvent varier selon les paramètres de génération.

---

## 16. Comment utiliser cette étape dans la soutenance

Pendant la soutenance, cette étape peut être expliquée simplement :

> Nous avons généré un dataset simulé cohérent avec MECHA, puis nous l'avons préparé pour l'apprentissage automatique. Nous avons sélectionné uniquement les variables disponibles avant l'événement, exclu les colonnes qui pouvaient créer une fuite de données, encodé les variables catégorielles et séparé les données de manière temporelle pour tester le modèle sur une période future simulée.

Cette phrase montre au jury que la démarche est professionnelle.

---

## 17. Points forts de cette préparation

| Point fort | Pourquoi c'est important |
|---|---|
| Exclusion des colonnes de fuite | évite des scores artificiels |
| Split temporel | plus réaliste pour la maintenance prédictive |
| Feature list sauvegardée | garantit cohérence entre entraînement et API |
| Rapport JSON | facilite documentation et preuve de testabilité |
| Encodage simple | compréhensible et maintenable |
| Colonnes metadata conservées | traçabilité des prédictions par usine et machine |

---

## 18. Limites

Cette préparation reste adaptée à un prototype.

Limites principales :

- le split temporel dépend de données simulées ;
- les catégories sont connues à l'avance ;
- le one-hot encoding est simple mais peut devenir volumineux avec beaucoup de machines ;
- les règles de nettoyage sont génériques ;
- une vraie usine nécessiterait des contrôles plus poussés, notamment sur la synchronisation temporelle et la qualité des capteurs.

---

## 19. Lien avec les prochaines étapes

Cette étape prépare directement :

1. l'entraînement du modèle baseline ;
2. l'entraînement du modèle Isolation Forest ;
3. l'entraînement du modèle supervisé principal ;
4. l'évaluation des modèles ;
5. l'API de prédiction ;
6. l'intégration dans PostgreSQL et Grafana.

---

## 20. Synthèse

Cette étape transforme un dataset métier simulé en dataset exploitable par des modèles IA.

Elle garantit que le modèle apprend à partir de données propres, cohérentes et utilisables en situation industrielle.

Elle constitue donc le pont entre la génération des données et l'entraînement des modèles.