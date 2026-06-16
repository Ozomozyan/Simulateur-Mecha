# MSPR 2 MECHA - Dashboard Grafana Maintenance IA

## 1. Objectif

Cette étape ajoute un tableau de bord Grafana dédié à la maintenance prédictive IA.

Jusqu'à présent, le projet permettait :

```text
API IA → prédiction → stockage PostgreSQL
```

Cette étape ajoute la restitution métier :

```text
PostgreSQL → Grafana → Cockpit Maintenance IA
```

L'objectif est de permettre aux équipes maintenance, production et direction industrielle de visualiser les prédictions IA.

---

## 2. Rôle du dashboard dans la solution

Le dashboard permet de transformer des prédictions techniques en information métier.

Il affiche :

- les machines critiques ;
- les machines en warning ;
- le score de risque moyen ;
- le score de risque maximum ;
- l'évolution du score de risque dans le temps ;
- les dernières prédictions par machine ;
- les alertes IA ;
- la répartition des risques par usine ;
- les machines les plus souvent critiques.

---

## 3. Fichiers créés

Cette étape ajoute :

```text
stack/grafana/dashboards/mecha_ai_maintenance_dashboard.json
ai/src/seed_ai_dashboard.py
docs/mspr2/10_dashboard_grafana_ia.md
```

Elle met aussi à jour :

```text
stack/postgres/ai/05_ai_predictions.sql
```

La mise à jour SQL permet aux vues PostgreSQL d'exposer les détails du moteur hybride :

- failure_probability ;
- anomaly_score ;
- degradation_index ;
- engine_mode.

---

## 4. Architecture

```text
MECHA Hybrid Risk Engine
        ↓
FastAPI
        ↓
PostgreSQL table ai_predictions
        ↓
PostgreSQL views
        ↓
Grafana dashboard
        ↓
Maintenance decision support
```

---

## 5. Sources de données Grafana

Grafana utilise la datasource PostgreSQL nommée :

```text
Postgres
```

Cette datasource pointe vers :

```text
postgres:5432
database: mecha
user: mecha
```

Le dashboard est provisionné automatiquement par Grafana depuis :

```text
/var/lib/grafana/dashboards
```

Dans le projet, cela correspond au dossier :

```text
stack/grafana/dashboards
```

---

## 6. Table utilisée

La table principale est :

```text
ai_predictions
```

Elle contient chaque prédiction IA.

Colonnes principales :

| Colonne | Description |
|---|---|
| prediction_id | identifiant de prédiction |
| prediction_ts | date de prédiction |
| plant_code | usine |
| line_code | ligne |
| machine_code | machine |
| model_name | modèle utilisé |
| model_version | version du modèle |
| risk_score | score final de risque |
| risk_level | normal, warning ou critical |
| failure_next_24h | prédiction binaire |
| main_factors | facteurs principaux |
| recommendation | recommandation |
| source_request | requête d'origine et détails du moteur hybride |

---

## 7. Vues utilisées

### 7.1 `v_ai_latest_predictions`

Cette vue retourne la dernière prédiction connue pour chaque machine.

Elle est utilisée par les panels :

- machines critiques ;
- machines en warning ;
- risque moyen actuel ;
- risque maximum actuel ;
- dernière prédiction par machine.

### 7.2 `v_ai_risky_predictions`

Cette vue retourne les prédictions à risque :

- warning ;
- critical ;
- failure_next_24h = true.

Elle est utilisée par le panel :

```text
Alertes IA maintenance
```

### 7.3 `v_ai_risk_summary_by_plant`

Cette vue agrège les risques par usine et niveau de risque.

Elle est utilisée par le panel :

```text
Répartition des risques par usine
```

### 7.4 `v_ai_top_critical_machines`

Cette vue identifie les machines les plus souvent critiques.

Elle est utilisée par le panel :

```text
Top machines critiques
```

---

## 8. Panels du dashboard

| Panel | Objectif métier |
|---|---|
| Machines critiques | Voir les machines nécessitant une action rapide |
| Machines en warning | Voir les machines à surveiller |
| Risque moyen actuel | Mesurer le niveau de risque global |
| Risque maximum actuel | Identifier le niveau de risque le plus élevé |
| Évolution du score de risque IA | Suivre les dérives dans le temps |
| Dernière prédiction par machine | Voir l'état actuel de chaque machine |
| Alertes IA maintenance | Prioriser les actions maintenance |
| Répartition des risques par usine | Comparer les sites MECHA |
| Top machines critiques | Identifier les machines à surveiller durablement |

---

## 9. Requêtes SQL principales

### Machines critiques

```sql
SELECT COUNT(*) AS critical_machines
FROM v_ai_latest_predictions
WHERE risk_level = 'critical';
```

### Dernière prédiction par machine

```sql
SELECT
  prediction_ts,
  plant_code,
  line_code,
  machine_code,
  risk_score::DOUBLE PRECISION,
  risk_level,
  failure_probability,
  anomaly_score,
  degradation_index,
  recommendation
FROM v_ai_latest_predictions
ORDER BY risk_score DESC, prediction_ts DESC;
```

### Alertes IA

```sql
SELECT
  prediction_ts,
  plant_code,
  line_code,
  machine_code,
  risk_score::DOUBLE PRECISION,
  risk_level,
  failure_probability,
  anomaly_score,
  degradation_index,
  main_factors::TEXT AS main_factors,
  recommendation
FROM v_ai_risky_predictions
ORDER BY prediction_ts DESC
LIMIT 50;
```

### Évolution du risque

```sql
SELECT
  prediction_ts AS "time",
  plant_code || ' / ' || machine_code AS metric,
  risk_score::DOUBLE PRECISION AS value
FROM ai_predictions
WHERE $__timeFilter(prediction_ts)
ORDER BY prediction_ts ASC;
```

---

## 10. Script de génération de données de démonstration

Le fichier :

```text
ai/src/seed_ai_dashboard.py
```

permet d'insérer plusieurs prédictions dans PostgreSQL.

Il appelle l'API :

```text
POST /predict-and-store
```

Il crée des exemples pour plusieurs usines :

- Zaragoza ;
- Toulouse ;
- Lyon ;
- Lille ;
- Valencia.

Cela permet d'avoir un dashboard non vide pendant la soutenance.

---

## 11. Commandes d'exécution

### 11.1 Lancer PostgreSQL et Grafana

Depuis le dossier `stack` :

```powershell
docker compose up -d postgres grafana
```

### 11.2 Lancer l'API avec PostgreSQL

Depuis la racine du projet :

```powershell
python -m uvicorn ai.src.api_db:app --host 0.0.0.0 --port 8001 --reload
```

### 11.3 Initialiser la base

Depuis Swagger :

```text
POST /db/init
```

Ou automatiquement via le script de seed.

### 11.4 Insérer des prédictions de démonstration

Dans un second terminal, depuis la racine du projet :

```powershell
python ai/src/seed_ai_dashboard.py
```

### 11.5 Redémarrer Grafana pour charger le dashboard

Depuis le dossier `stack` :

```powershell
docker compose restart grafana
```

### 11.6 Ouvrir Grafana

```text
http://localhost:3000
```

Identifiants :

```text
admin / admin
```

Le dashboard doit apparaître dans le dossier :

```text
MECHA
```

Nom du dashboard :

```text
MECHA - Cockpit Maintenance IA
```

---

## 12. Scénario de démonstration jury

Scénario recommandé :

1. ouvrir Grafana ;
2. ouvrir le dashboard `MECHA - Cockpit Maintenance IA` ;
3. montrer les machines critiques ;
4. montrer les alertes IA ;
5. ouvrir la ligne Zaragoza / CNC-02 ;
6. expliquer :
   - score de risque ;
   - probabilité de panne ;
   - anomalie ;
   - dégradation ;
   - facteurs principaux ;
   - recommandation ;
7. montrer une machine normale pour comparer.

Phrase simple :

> Le dashboard permet aux équipes maintenance de voir directement les machines à risque et les actions recommandées, sans lire le JSON de l'API.

---

## 13. Valeur métier

Le dashboard répond à plusieurs besoins métier :

| Besoin | Réponse |
|---|---|
| anticiper les pannes | alertes warning/critical |
| prioriser les interventions | tri par risk_score |
| comprendre le risque | main_factors et scores hybrides |
| piloter multi-site | synthèse par usine |
| historiser | table ai_predictions |
| intégrer au cockpit existant | Grafana + PostgreSQL |

---

## 14. Limites

Le dashboard reste un prototype.

Limites principales :

- les données sont simulées ;
- les prédictions sont générées par appel API ;
- il n'y a pas encore de scheduler automatique ;
- le dashboard ne crée pas d'ordre de maintenance ;
- la sécurité Grafana/API doit être renforcée avant production ;
- les seuils doivent être validés avec les métiers.

---

## 15. Roadmap

Évolutions possibles :

| Évolution | Objectif |
|---|---|
| scheduler de prédiction | générer automatiquement des prédictions toutes les 10 minutes |
| alerting Grafana | notifier les équipes en cas de risque critical |
| intégration GMAO | créer une demande d'intervention |
| dashboard par usine | filtrer par site |
| suivi du drift modèle | surveiller la stabilité de l'IA |
| validation terrain | comparer alertes IA et interventions réelles |

---

## 16. Phrase pour la soutenance

> Nous avons intégré les prédictions IA dans Grafana afin que les équipes maintenance puissent suivre les machines à risque, comprendre les facteurs principaux et prioriser leurs interventions. Le dashboard transforme le moteur IA en outil d'aide à la décision métier.

---

## 17. Synthèse

Cette étape complète la chaîne applicative :

```text
IA
 ↓
API
 ↓
PostgreSQL
 ↓
Grafana
 ↓
Décision maintenance
```

Le projet ne s'arrête plus à une prédiction technique.

Il fournit maintenant une restitution métier visible, compréhensible et exploitable.