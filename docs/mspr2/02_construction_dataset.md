# MSPR 2 MECHA - Construction du jeu de données IA

## 1. Objectif du dataset

Le projet MSPR 2 MECHA vise à ajouter un module d'intelligence artificielle au cockpit Industrie 4.0 construit lors de la MSPR 1.

Pour entraîner et évaluer ce module IA, nous devons disposer d'un jeu de données adapté à un cas d'usage de maintenance prédictive.

Le dataset construit dans cette partie sert à prédire si une machine CNC présente un risque de panne ou de comportement anormal dans les prochaines 24 heures.

Le résultat attendu du modèle est donc une aide à la décision pour les équipes maintenance et production.

---

## 2. Choix retenu : données simulées MECHA

Le cahier des charges autorise l'utilisation de données publiques, de données simulées ou d'un mélange des deux.

Dans notre projet, nous retenons un dataset simulé pour trois raisons :

1. aucune donnée industrielle réelle de MECHA n'est disponible ;
2. l'utilisation de données réelles pourrait poser des problèmes de confidentialité ;
3. le simulateur MSPR 1 fournit déjà un contexte industriel cohérent avec les usines, lignes, machines, capteurs, événements et alertes MECHA.

Le dataset IA est donc généré par un script Python spécifique :

```text
ai/src/generate_ai_dataset.py
```

Ce script produit deux fichiers :

```text
ai/data/raw/mecha_ai_raw.csv
ai/data/processed/mecha_ai_dataset.csv
```

---

## 3. Lien avec la MSPR 1

La MSPR 1 a permis de construire le socle data et BI de MECHA :

- simulation de données industrielles ;
- télémétrie machine ;
- événements de production ;
- événements d'arrêt ;
- données qualité ;
- données maintenance ;
- stockage PostgreSQL et InfluxDB ;
- dashboards Grafana ;
- alertes opérationnelles.

La MSPR 2 réutilise cette logique et ajoute une couche IA.

Le dataset généré reprend donc les mêmes concepts :

- 5 usines MECHA ;
- 1 ligne de production par usine ;
- 3 machines par ligne ;
- machines CNC-01, CNC-02 et QC-01 ;
- capteurs de température, vibration, puissance ;
- temps de cycle ;
- événements d'arrêt ;
- événements de maintenance ;
- scénarios de dégradation.

---

## 4. Périmètre simulé

### Usines simulées

| Code usine | Nom usine | Pays |
|---|---|---|
| PLANT_FR_TLS | MECHA_FR_Toulouse | France |
| PLANT_ES_ZAZ | MECHA_ES_Zaragoza | Espagne |
| PLANT_FR_LYO | MECHA_FR_Lyon | France |
| PLANT_FR_LIL | MECHA_FR_Lille | France |
| PLANT_ES_VLC | MECHA_ES_Valencia | Espagne |

### Machines simulées

| Machine | Type | Rôle |
|---|---|---|
| CNC-01 | CNC | Usinage ébauche |
| CNC-02 | CNC | Usinage finition, tolérances critiques |
| QC-01 | QC | Contrôle qualité |

### Fenêtre temporelle simulée

Par défaut, le script génère :

- 14 jours de données ;
- une mesure toutes les 10 minutes ;
- 5 usines ;
- 3 machines par usine.

Cela produit environ 30 000 lignes de données, ce qui est suffisant pour un prototype pédagogique sans rendre le dépôt trop lourd.

---

## 5. Variables simulées

Les principales variables simulées sont :

| Variable | Description |
|---|---|
| timestamp | date et heure de la mesure |
| plant_code | identifiant de l'usine |
| line_code | identifiant de la ligne |
| machine_code | identifiant de la machine |
| state | état de la machine : RUN, IDLE ou STOP |
| temperature_c | température machine |
| vibration_rms | indicateur de vibration |
| power_kw | puissance électrique consommée |
| cycle_time_s | temps de cycle |
| good_count | nombre de pièces bonnes |
| scrap_count | nombre de pièces rebutées |
| scrap_rate | taux de rebut |
| downtime_event | présence d'un événement d'arrêt |
| downtime_reason | raison de l'arrêt |
| maintenance_event | présence d'une intervention maintenance |
| maintenance_type | type de maintenance |
| days_since_maintenance | nombre de jours depuis la dernière intervention |
| failure_event | événement de panne simulé |

---

## 6. Scénarios métiers intégrés

Le dataset ne contient pas seulement du bruit aléatoire. Il intègre des scénarios métiers cohérents avec le contexte MECHA.

### 6.1 Scénario principal : Zaragoza / CNC-02

La machine CNC-02 du site de Zaragoza présente une dégradation progressive.

Les signaux simulés sont :

- augmentation de la vibration ;
- augmentation de la puissance électrique ;
- augmentation de la température ;
- apparition d'arrêts non planifiés ;
- raisons d'arrêt de type OVERTEMP, LUBE_ALARM, MECH_FAULT ou UNPLANNED_STOP.

Ce scénario sert à entraîner et démontrer la maintenance prédictive.

### 6.2 Scénario secondaire : Toulouse / CNC-01

La machine CNC-01 du site de Toulouse présente une dérive progressive.

Les signaux simulés sont :

- légère augmentation de la température ;
- augmentation progressive de la vibration ;
- hausse du taux de rebut ;
- comportement proche d'une dérive qualité.

Ce scénario permet de faire le lien entre comportement machine et impact qualité.

### 6.3 Sites nominaux

Les sites Lyon, Lille et Valencia sont simulés avec un fonctionnement globalement nominal.

Ils servent de base de comparaison pour que le modèle distingue un comportement normal d'un comportement à risque.

---

## 7. Données brutes et données préparées

### 7.1 Fichier brut

```text
ai/data/raw/mecha_ai_raw.csv
```

Ce fichier correspond à une donnée de niveau "bronze".

Il contient volontairement quelques imperfections :

- valeurs manquantes sur certaines températures ;
- vibrations aberrantes ;
- puissances négatives ;
- bruit capteur.

Ces imperfections permettent de montrer qu'une étape de préparation est nécessaire avant l'entraînement.

### 7.2 Fichier préparé

```text
ai/data/processed/mecha_ai_dataset.csv
```

Ce fichier correspond à une donnée de niveau "silver".

Il contient :

- des valeurs nettoyées ;
- des features calculées ;
- des moyennes glissantes ;
- des indicateurs de downtime ;
- des flags d'anomalie ;
- les labels IA ;
- un niveau de risque métier ;
- une recommandation simple.

---

## 8. Construction du label IA

Le modèle doit prédire si une machine présente un risque dans les prochaines 24 heures.

Le label principal est :

```text
failure_next_24h
```

Valeurs possibles :

| Valeur | Signification |
|---|---|
| 0 | Aucun événement critique prévu dans les prochaines 24 heures |
| 1 | Événement critique simulé dans les prochaines 24 heures |

Ce label est construit à partir de la colonne `failure_event`, qui représente une panne ou un arrêt critique simulé.

Important :

- `failure_event` sert uniquement à construire la vérité terrain ;
- `failure_event` ne doit pas être utilisé comme variable d'entrée du modèle ;
- le modèle doit apprendre à prédire le risque à partir des capteurs et variables métier disponibles avant l'événement.

---

## 9. Score de risque simulé

Le dataset contient aussi une colonne :

```text
risk_score_simulated
```

Ce score est une règle métier utilisée pour interpréter le niveau de risque.

Il est calculé à partir de signaux simples :

- température élevée ;
- vibration élevée ;
- puissance élevée ;
- maintenance ancienne ;
- dérive de cycle ;
- downtime récent.

Ce score n'est pas le score final du modèle IA.

Il sert à :

- créer un niveau métier `risk_level` ;
- rendre le dataset plus lisible ;
- faciliter la démonstration auprès du jury ;
- préparer les règles d'affichage dans le dashboard.

---

## 10. Niveaux de risque

Le dataset contient trois niveaux de risque :

| Niveau | Signification | Action métier |
|---|---|---|
| normal | comportement normal | continuer la surveillance |
| warning | signaux faibles de dégradation | surveiller et inspecter au prochain arrêt planifié |
| critical | risque élevé ou panne probable | planifier une inspection maintenance sous 24 heures |

---

## 11. Hypothèses de simulation

Les hypothèses suivantes ont été retenues :

1. une hausse de vibration peut indiquer une usure mécanique ;
2. une hausse de température peut indiquer une surchauffe ou une contrainte machine ;
3. une hausse de puissance peut indiquer un effort anormal ;
4. une maintenance ancienne augmente la probabilité de panne ;
5. des arrêts récents augmentent le niveau de risque ;
6. une dérive de temps de cycle peut signaler une perte de performance ;
7. les machines CNC sont prioritaires pour la maintenance prédictive ;
8. le poste QC-01 est conservé dans le dataset pour garder la cohérence de ligne, mais les machines CNC restent la cible principale.

---

## 12. Contrôles de qualité intégrés

Le fichier brut contient volontairement quelques anomalies pour démontrer une vraie démarche de préparation de données.

Les contrôles appliqués dans le script sont :

| Problème détecté | Correction appliquée |
|---|---|
| température manquante | remplacement par la médiane du groupe usine/machine |
| puissance négative | correction à 0 |
| vibration trop élevée | plafonnement à une valeur maximale |
| temps de cycle impossible | limitation dans une plage réaliste |
| dates et identifiants | normalisation des formats |

Cette étape permet de montrer que le modèle IA n'est pas entraîné directement sur une donnée brute non contrôlée.

---

## 13. Features calculées

Le fichier préparé contient plusieurs variables calculées pour aider le modèle.

| Feature | Description |
|---|---|
| temperature_c_rolling_1h | moyenne glissante de température sur 1 heure |
| temperature_c_rolling_6h | moyenne glissante de température sur 6 heures |
| vibration_rms_rolling_1h | moyenne glissante de vibration sur 1 heure |
| vibration_rms_rolling_6h | moyenne glissante de vibration sur 6 heures |
| power_kw_rolling_1h | moyenne glissante de puissance sur 1 heure |
| power_kw_rolling_6h | moyenne glissante de puissance sur 6 heures |
| cycle_time_s_rolling_1h | moyenne glissante du temps de cycle sur 1 heure |
| cycle_time_s_rolling_6h | moyenne glissante du temps de cycle sur 6 heures |
| downtime_last_24h_min | nombre estimé de minutes d'arrêt sur les dernières 24 heures |
| sensor_anomaly_count | nombre de signaux métier anormaux détectés |
| high_temperature_flag | indique une température élevée |
| high_vibration_flag | indique une vibration élevée |
| high_power_flag | indique une puissance élevée |
| old_maintenance_flag | indique une maintenance ancienne |
| cycle_drift_flag | indique une dérive du temps de cycle |

---

## 14. Variables cibles

Le dataset contient deux types de cibles.

### 14.1 Cible principale pour le modèle

```text
failure_next_24h
```

Cette variable est utilisée pour entraîner un modèle de classification binaire.

Objectif :

```text
Prédire si une machine risque de présenter un événement critique dans les prochaines 24 heures.
```

### 14.2 Cible métier pour l'affichage

```text
risk_level
```

Cette variable transforme le risque en langage compréhensible par les utilisateurs métiers :

- normal ;
- warning ;
- critical.

---

## 15. Variables à ne pas utiliser comme entrées du modèle

Certaines colonnes ne doivent pas être utilisées comme features, car elles créeraient une fuite de données ou une prédiction artificiellement trop facile.

| Colonne | Raison |
|---|---|
| failure_event | information directe utilisée pour construire le label |
| failure_next_24h | cible à prédire |
| risk_level | niveau dérivé du label et du score simulé |
| recommendation | texte dérivé du niveau de risque |
| risk_score_simulated | règle de simulation, pas une observation brute |
| downtime_reason | peut être utilisé plus tard, mais demande un encodage propre |
| maintenance_event | peut être postérieur au problème, donc risque de fuite temporelle |

---

## 16. Limites du dataset

Ce dataset est adapté à un prototype pédagogique, mais il comporte des limites :

- les données sont simulées ;
- les règles de dégradation sont simplifiées ;
- les pannes sont créées artificiellement ;
- le volume d'historique reste limité ;
- les relations entre capteurs et pannes sont plus propres que dans une vraie usine ;
- les résultats du modèle devront être validés sur données réelles avant tout déploiement industriel.

---

## 17. Valeur pour la MSPR 2

Ce dataset permet de répondre aux attentes du cahier des charges :

- disposer d'un jeu de données exploitable ;
- documenter l'origine et les hypothèses de simulation ;
- préparer les données avant modélisation ;
- entraîner des modèles de classification ;
- prédire un état machine normal ou à risque ;
- intégrer les résultats dans une application métier ;
- préparer une démonstration claire pour le jury.

---

## 18. Commande d'exécution

Depuis la racine du projet :

```bash
python ai/src/generate_ai_dataset.py
```

Paramètres optionnels :

```bash
python ai/src/generate_ai_dataset.py --days 14 --freq-min 10 --seed 42
```

---

## 19. Résultat attendu

Après exécution, les fichiers suivants doivent être créés :

```text
ai/data/raw/mecha_ai_raw.csv
ai/data/processed/mecha_ai_dataset.csv
```

Le terminal affiche aussi :

- le nombre de lignes ;
- le nombre de colonnes ;
- la distribution de `failure_next_24h` ;
- la distribution de `risk_level`;
- les machines les plus à risque.

---

## 20. Utilisation dans la suite du projet

Ce dataset sera utilisé dans les étapes suivantes :

1. préparation finale des données ;
2. séparation train/test ;
3. entraînement des modèles IA ;
4. comparaison baseline, Isolation Forest et modèle supervisé ;
5. évaluation avec métriques ;
6. exposition des prédictions via API ;
7. stockage des prédictions dans PostgreSQL ;
8. restitution dans un dashboard métier.

---

## 21. Synthèse

Le dataset IA MECHA constitue le pont entre le cockpit MSPR 1 et le prototype IA MSPR 2.

La MSPR 1 a permis de construire le socle de collecte, stockage, KPI et visualisation.

La MSPR 2 utilise ce socle pour créer un dataset exploitable par un modèle de maintenance prédictive.

Cette approche permet de démontrer une continuité logique :

```text
Données industrielles simulées
        ↓
Préparation et enrichissement
        ↓
Dataset IA
        ↓
Modèle de prédiction
        ↓
API et dashboard métier
        ↓
Aide à la décision maintenance
```