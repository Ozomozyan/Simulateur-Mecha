# Fiche réflexe - Maintenance IA MECHA

## 1. Objectif

Cette fiche aide un utilisateur métier à réagir rapidement face aux alertes du dashboard :

```text
MECHA - Cockpit Maintenance IA
```

---

## 2. Accès rapide

### Grafana

```text
http://localhost:3000
```

### Dashboard

```text
Dashboards → MECHA → MECHA - Cockpit Maintenance IA
```

### API santé

```text
http://localhost:8001/health
```

---

## 3. Lire le niveau de risque

| Niveau | Signification | Action |
|---|---|---|
| normal | machine stable | surveillance normale |
| warning | machine à surveiller | inspection au prochain arrêt |
| critical | risque élevé | inspection sous 24h |

---

## 4. Priorité d'action

| Priorité | Condition | Action |
|---|---|---|
| P1 | risk_level = critical | contacter maintenance immédiatement |
| P2 | risk_level = warning répété | planifier inspection |
| P3 | risk_score en hausse | surveiller évolution |
| P4 | normal | aucune action spécifique |

---

## 5. Que regarder dans le dashboard ?

1. **Machines critiques**
2. **Alertes IA maintenance**
3. **Dernière prédiction par machine**
4. **Évolution du score de risque IA**
5. **Top machines critiques**

---

## 6. Lire les facteurs principaux

| Facteur | Signification | Réflexe métier |
|---|---|---|
| Vibration above machine baseline | vibration anormale | contrôle mécanique |
| Temperature above machine baseline | température élevée | vérifier refroidissement/lubrification |
| Power consumption above machine baseline | consommation élevée | vérifier charge/moteur |
| Cycle time drift | cycle plus long | vérifier performance machine |
| Maintenance age is high | maintenance ancienne | planifier intervention |
| Recent downtime detected | arrêts récents | vérifier historique |
| Multiple abnormal sensor flags | plusieurs signaux anormaux | inspection prioritaire |

---

## 7. Exemple critique

```text
Machine : PLANT_ES_ZAZ / CNC-02
Risk score : 86%
Risk level : critical
Recommendation : Plan maintenance inspection within 24 hours
```

Action :

```text
Planifier une inspection maintenance sous 24 heures.
```

---

## 8. Exemple warning

```text
Machine : PLANT_FR_TLS / CNC-01
Risk score : 73%
Risk level : warning
```

Action :

```text
Surveiller la machine et prévoir un contrôle au prochain arrêt planifié.
```

---

## 9. Exemple normal

```text
Machine : PLANT_FR_LYO / CNC-01
Risk level : normal
```

Action :

```text
Continuer le suivi normal.
```

---

## 10. Règle importante

L'IA ne décide pas seule.

Elle aide à prioriser.

La décision finale reste humaine.

```text
IA = aide à la décision
Maintenance = décision opérationnelle
```

---

## 11. En cas de dashboard vide

Demander au référent technique de lancer :

```powershell
python ai/src/seed_ai_dashboard.py --repeat 5
```

---

## 12. En cas de problème technique

Vérifier :

```text
http://localhost:8001/health
```

Si l'API ne répond pas, contacter le référent DSI / technique.

---

## 13. Phrase à retenir

> Critical = j'agis rapidement. Warning = je surveille et je planifie. Normal = je continue le suivi habituel.