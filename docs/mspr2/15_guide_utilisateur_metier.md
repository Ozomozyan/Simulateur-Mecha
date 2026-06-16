# MSPR 2 MECHA - Guide utilisateur métier

## 1. Objectif du guide

Ce guide explique comment utiliser le prototype **MECHA Predict AI** du point de vue métier.

Il s'adresse principalement aux utilisateurs suivants :

- responsable maintenance ;
- responsable production ;
- responsable qualité ;
- direction industrielle ;
- DSI ou référent technique.

L'objectif est de comprendre comment lire les prédictions IA, comment utiliser le dashboard Grafana et quelles actions métier réaliser selon le niveau de risque détecté.

---

## 2. Rôle de MECHA Predict AI

MECHA Predict AI est un prototype de maintenance prédictive.

Il analyse les données machine et retourne un niveau de risque pour chaque équipement suivi.

La question principale est :

```text
Cette machine présente-t-elle un risque de panne ou de comportement anormal dans les prochaines 24 heures ?
```

Le système fournit :

- un score de risque ;
- un niveau de risque ;
- une prédiction `failure_next_24h` ;
- des facteurs explicatifs ;
- une recommandation métier.

---

## 3. Accès au dashboard

Le dashboard est disponible dans Grafana.

### Adresse

```text
http://localhost:3000
```

### Identifiants de démonstration

```text
Utilisateur : admin
Mot de passe : admin
```

### Chemin dans Grafana

```text
Dashboards → MECHA → MECHA - Cockpit Maintenance IA
```

---

## 4. Vue générale du dashboard

Le dashboard **MECHA - Cockpit Maintenance IA** contient plusieurs blocs.

| Bloc | Utilité |
|---|---|
| Machines critiques | Nombre de machines nécessitant une action rapide |
| Machines en warning | Nombre de machines à surveiller |
| Risque moyen actuel | Niveau moyen de risque sur les machines suivies |
| Risque maximum actuel | Score de risque le plus élevé |
| Évolution du score de risque IA | Historique du risque dans le temps |
| Dernière prédiction par machine | Dernier état IA connu pour chaque machine |
| Alertes IA maintenance | Liste des alertes à traiter |
| Répartition des risques par usine | Comparaison multi-site |
| Top machines critiques | Machines les plus souvent critiques |

---

## 5. Comprendre le score de risque

Le score de risque est compris entre 0 et 1.

Dans Grafana, il est souvent affiché en pourcentage.

Exemples :

| Score | Affichage | Interprétation |
|---:|---:|---|
| 0.12 | 12% | risque faible |
| 0.55 | 55% | machine à surveiller |
| 0.86 | 86% | machine critique |

Le score est calculé par le moteur hybride MECHA.

Il combine :

```text
probabilité de panne
+ score d'anomalie
+ index de dégradation métier
```

---

## 6. Comprendre les niveaux de risque

Le prototype utilise trois niveaux.

| Niveau | Score approximatif | Signification |
|---|---:|---|
| normal | inférieur à 50% | fonctionnement considéré comme nominal |
| warning | entre 50% et 79% | machine à surveiller |
| critical | 80% ou plus | inspection recommandée rapidement |

---

## 7. Niveau `normal`

### Signification

Le niveau `normal` signifie que la machine ne présente pas de signal fort de dégradation ou d'anomalie.

### Action recommandée

```text
Continuer le suivi normal.
```

### Exemple

```text
Lyon / CNC-01
risk_level = normal
recommendation = Continue normal monitoring
```

### Ce que l'utilisateur doit faire

- Ne pas déclencher d'intervention spécifique.
- Continuer la surveillance classique.
- Vérifier que la machine reste stable dans les prochains relevés.

---

## 8. Niveau `warning`

### Signification

Le niveau `warning` signifie que la machine montre des signaux de dégradation ou d'anomalie, mais pas encore au niveau critique.

### Action recommandée

```text
Surveiller la machine et prévoir une inspection au prochain arrêt planifié.
```

### Exemple

```text
Toulouse / CNC-01
risk_level = warning
```

### Ce que l'utilisateur doit faire

1. Vérifier les facteurs principaux affichés.
2. Comparer avec les événements récents de production.
3. Prévenir le responsable maintenance.
4. Planifier un contrôle au prochain arrêt.
5. Continuer à surveiller l'évolution du score.

### Décision métier possible

| Situation | Décision |
|---|---|
| Warning isolé | surveillance renforcée |
| Warning répété | inspection planifiée |
| Warning + hausse rapide du score | intervention préventive prioritaire |

---

## 9. Niveau `critical`

### Signification

Le niveau `critical` signifie que la machine présente un risque élevé.

Le prototype recommande une inspection sous 24 heures.

### Action recommandée

```text
Planifier une inspection maintenance dans les 24 heures.
```

### Exemple

```text
Zaragoza / CNC-02
risk_level = critical
recommendation = Plan maintenance inspection within 24 hours
```

### Ce que l'utilisateur doit faire

1. Identifier la machine dans le dashboard.
2. Lire le score de risque.
3. Lire les facteurs principaux.
4. Vérifier les dernières données de production.
5. Contacter le responsable maintenance.
6. Prévoir une inspection sous 24 heures.
7. Documenter la décision prise.

### Décision métier possible

| Situation | Décision |
|---|---|
| Critical avec vibration élevée | inspection mécanique |
| Critical avec température élevée | contrôle refroidissement / lubrification |
| Critical avec puissance élevée | contrôle charge machine / moteur |
| Critical avec maintenance ancienne | prioriser intervention préventive |
| Critical répété | arrêt contrôlé ou maintenance urgente |

---

## 10. Comprendre les facteurs principaux

Le dashboard affiche des facteurs explicatifs dans la colonne `main_factors`.

Exemples :

| Facteur | Signification |
|---|---|
| Vibration above machine baseline | vibration supérieure au comportement normal |
| Temperature above machine baseline | température supérieure au profil habituel |
| Power consumption above machine baseline | puissance consommée anormalement élevée |
| Cycle time drift | temps de cycle qui se dégrade |
| Maintenance age is high | maintenance trop ancienne |
| Recent downtime detected | arrêts récents observés |
| Multiple abnormal sensor flags | plusieurs signaux capteurs anormaux |
| Recent upward trend detected | tendance récente à la hausse |

Ces facteurs aident l'utilisateur à comprendre pourquoi l'IA considère une machine comme à risque.

---

## 11. Comprendre les trois scores du moteur hybride

Le moteur hybride retourne trois scores complémentaires.

### 11.1 `failure_probability`

Probabilité estimée par le modèle supervisé.

Elle répond à la question :

```text
Cette machine ressemble-t-elle à des cas historiques à risque ?
```

### 11.2 `anomaly_score`

Score d'anomalie.

Il répond à la question :

```text
Cette machine a-t-elle un comportement inhabituel ?
```

### 11.3 `degradation_index`

Index métier de dégradation.

Il répond à la question :

```text
Cette machine se dégrade-t-elle par rapport à son propre comportement normal ?
```

---

## 12. Comment lire une ligne d'alerte

Exemple de ligne dans le dashboard :

| Champ | Exemple | Lecture |
|---|---|---|
| plant_code | PLANT_ES_ZAZ | usine Zaragoza |
| machine_code | CNC-02 | machine concernée |
| risk_score | 0.86 | risque élevé |
| risk_level | critical | action rapide |
| failure_probability | 0.91 | modèle supervisé très confiant |
| anomaly_score | 0.60 | comportement atypique |
| degradation_index | 0.78 | dégradation importante |
| recommendation | inspection under 24h | action recommandée |

Lecture métier :

```text
La machine CNC-02 de Zaragoza doit être contrôlée rapidement car elle présente un risque élevé, confirmé par plusieurs signaux.
```

---

## 13. Procédure utilisateur recommandée

### Étape 1 : consulter le dashboard

Ouvrir :

```text
Grafana → MECHA - Cockpit Maintenance IA
```

### Étape 2 : regarder les machines critiques

Regarder le bloc :

```text
Machines critiques
```

Si le nombre est supérieur à 0, passer aux alertes.

### Étape 3 : lire les alertes

Consulter :

```text
Alertes IA maintenance
```

Trier ou lire les machines avec le score le plus élevé.

### Étape 4 : analyser les facteurs

Lire :

```text
main_factors
```

Identifier si le risque vient plutôt :

- de la vibration ;
- de la température ;
- de la puissance ;
- de la maintenance ;
- du downtime ;
- du temps de cycle.

### Étape 5 : décider l'action

| Niveau | Action |
|---|---|
| normal | surveillance classique |
| warning | surveillance renforcée ou inspection planifiée |
| critical | inspection sous 24h |

### Étape 6 : suivre l'évolution

Regarder le graphique :

```text
Évolution du score de risque IA
```

Vérifier si le score augmente, diminue ou reste stable.

---

## 14. Cas d'usage principal : Zaragoza / CNC-02

Le scénario principal de démonstration concerne :

```text
Usine : Zaragoza
Machine : CNC-02
Problème : signaux précurseurs de panne
```

Signaux typiques :

- vibration élevée ;
- puissance élevée ;
- température élevée ;
- temps de cycle en hausse ;
- maintenance ancienne ;
- downtime récent.

Le dashboard doit faire ressortir cette machine comme prioritaire.

---

## 15. Cas d'usage secondaire : Toulouse / CNC-01

Le scénario secondaire concerne :

```text
Usine : Toulouse
Machine : CNC-01
Problème : dérive progressive
```

L'objectif est de montrer qu'une machine peut être en `warning` avant de devenir critique.

Ce cas illustre l'intérêt de la surveillance progressive.

---

## 16. Bonnes pratiques d'utilisation

| Bonne pratique | Pourquoi |
|---|---|
| Consulter le dashboard régulièrement | détecter les dérives tôt |
| Ne pas se limiter au score | lire aussi les facteurs |
| Comparer avec le terrain | valider l'alerte avec les opérateurs |
| Documenter les décisions | assurer la traçabilité |
| Surveiller les alertes répétées | repérer les problèmes récurrents |
| Ne pas ignorer un critical | éviter les arrêts non planifiés |

---

## 17. Ce que l'IA ne fait pas

Le prototype ne remplace pas les équipes maintenance.

L'IA ne fait pas :

- arrêt automatique de la machine ;
- création automatique d'ordre de maintenance ;
- diagnostic mécanique complet ;
- validation terrain ;
- remplacement de l'expertise humaine ;
- garantie de panne certaine.

L'IA est un outil d'aide à la décision.

---

## 18. Limites du prototype

Le prototype utilise des données simulées.

Les résultats doivent donc être interprétés comme une démonstration de faisabilité.

Limites principales :

- les données ne viennent pas de vraies machines ;
- les seuils doivent être validés avec les métiers ;
- les poids du moteur hybride sont des hypothèses ;
- les alertes doivent être confirmées par un humain ;
- l'intégration GMAO n'est pas encore réalisée ;
- l'authentification et la sécurité API ne sont pas encore finalisées.

---

## 19. Que faire en cas de dashboard vide ?

Si le dashboard est vide, cela signifie souvent qu'aucune prédiction n'a encore été stockée.

Action technique :

```powershell
python ai/src/seed_ai_dashboard.py --repeat 5
```

Puis rafraîchir Grafana.

---

## 20. Que faire si l'API ne répond pas ?

Vérifier que l'API est lancée.

Adresse :

```text
http://localhost:8001/health
```

Résultat attendu :

```json
{
  "status": "ok",
  "engine_mode": "hybrid_risk_engine",
  "hybrid_engine_loaded": true
}
```

Si l'API ne répond pas, prévenir le référent technique ou la DSI.

---

## 21. Que faire si PostgreSQL ne répond pas ?

Vérifier que la stack Docker est lancée.

Commande technique :

```powershell
cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml ps
```

Le service `postgres` doit être actif.

---

## 22. Rôles et responsabilités

| Rôle | Responsabilité |
|---|---|
| Responsable maintenance | analyser les alertes et décider des interventions |
| Responsable production | adapter le planning si une machine critique est détectée |
| Responsable qualité | surveiller les dérives pouvant impacter les rebuts |
| Direction industrielle | suivre la vision multi-site et les risques principaux |
| DSI | maintenir la disponibilité de l'API, PostgreSQL, Docker et Grafana |
| Data / IA | surveiller les performances du modèle et préparer les réentraînements |

---

## 23. Critères d'acceptation utilisateur

Le prototype est considéré utilisable par les métiers si :

| Critère | Attendu |
|---|---|
| Dashboard accessible | l'utilisateur peut ouvrir Grafana |
| Machines visibles | les dernières prédictions apparaissent |
| Risque compréhensible | normal, warning, critical sont lisibles |
| Facteurs visibles | les causes principales sont affichées |
| Recommandation visible | une action est proposée |
| Scénario critique visible | Zaragoza / CNC-02 ressort comme cas prioritaire |
| Scénario normal visible | une machine normale est visible pour comparaison |
| Historique visible | les prédictions sont stockées dans PostgreSQL |

---

## 24. Mini glossaire

| Terme | Définition simple |
|---|---|
| IA | système qui aide à détecter les risques à partir des données |
| Score de risque | valeur entre 0 et 1 indiquant le niveau de risque |
| Normal | aucune action spécifique |
| Warning | surveillance renforcée |
| Critical | inspection rapide recommandée |
| Failure next 24h | risque estimé dans les prochaines 24 heures |
| Anomaly score | mesure du comportement inhabituel |
| Degradation index | mesure de la dégradation par rapport au profil normal |
| Main factors | raisons principales de l'alerte |
| Dashboard | écran de visualisation Grafana |
| PostgreSQL | base qui stocke les prédictions |
| FastAPI | service qui expose les prédictions IA |

---

## 25. Phrase de synthèse utilisateur

> MECHA Predict AI aide les équipes maintenance à identifier les machines à risque, à comprendre les facteurs principaux et à prioriser les interventions avant qu'un arrêt non planifié ne se produise.