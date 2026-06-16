# MSPR 2 MECHA - Plan de communication et formation

## 1. Objectif

Ce document détaille les actions de communication et de formation prévues pour accompagner le déploiement du prototype **MECHA Predict AI**.

L'objectif est de garantir que les utilisateurs comprennent :

- pourquoi le projet existe ;
- ce que l'IA fait ;
- ce que l'IA ne fait pas ;
- comment lire le dashboard ;
- comment réagir à une alerte ;
- comment transmettre un retour.

---

## 2. Publics concernés

| Public | Objectif de communication |
|---|---|
| Direction industrielle | comprendre la valeur stratégique |
| Responsable maintenance | utiliser les alertes pour prioriser |
| Techniciens maintenance | comprendre les actions à réaliser |
| Responsable production | anticiper les impacts planning |
| Responsable qualité | suivre les dérives liées aux rebuts |
| DSI | exploiter et maintenir la solution |
| Data / IA | maintenir les modèles et seuils |
| Opérateurs | comprendre que l'IA analyse les machines |

---

## 3. Messages par public

### Direction industrielle

Message :

```text
MECHA Predict AI apporte une vision multi-site des risques machine et permet d'anticiper les arrêts non planifiés.
```

Bénéfice :

- pilotage industriel ;
- anticipation ;
- réduction potentielle des arrêts ;
- meilleure priorisation.

### Maintenance

Message :

```text
Le dashboard IA aide à identifier les machines à contrôler en priorité.
```

Bénéfice :

- moins de réaction tardive ;
- meilleure priorisation ;
- facteurs explicatifs ;
- support à la décision.

### Production

Message :

```text
Les alertes IA permettent d'anticiper un risque machine avant qu'il ne perturbe la ligne.
```

Bénéfice :

- meilleure anticipation planning ;
- réduction des imprévus ;
- dialogue maintenance-production.

### Qualité

Message :

```text
Certaines dérives machine peuvent précéder une hausse des rebuts ou des non-conformités.
```

Bénéfice :

- suivi des signaux faibles ;
- meilleure traçabilité ;
- lien production-qualité.

### DSI

Message :

```text
L'API IA est dockerisée, testée et intégrée à PostgreSQL et Grafana.
```

Bénéfice :

- service supervisable ;
- déploiement reproductible ;
- healthchecks ;
- tests automatisés.

---

## 4. Supports de communication

| Support | Public | Objectif |
|---|---|---|
| Présentation courte | direction, responsables | expliquer le projet |
| Démo Grafana | métiers | montrer l'usage concret |
| Guide utilisateur | maintenance, production, qualité | accompagner l'utilisation |
| Fiche réflexe | utilisateurs terrain | décider rapidement |
| README | équipe technique | lancer le projet |
| Plan de tests | DSI, équipe projet | prouver la qualité |
| Plan de conduite du changement | management | organiser l'adoption |

---

## 5. Planning de communication

| Moment | Action | Public | Canal |
|---|---|---|---|
| Avant pilote | annonce du prototype | responsables métiers | réunion courte |
| Début pilote | démonstration dashboard | maintenance, production | atelier |
| Pendant pilote | point hebdomadaire | utilisateurs pilotes | réunion 15 min |
| Milieu pilote | collecte retours | utilisateurs pilotes | questionnaire |
| Fin pilote | restitution résultats | direction, métiers | présentation |
| Avant extension | communication multi-site | responsables sites | réunion |
| Après extension | suivi adoption | tous utilisateurs | tableau de bord / point mensuel |

---

## 6. Contenu de la formation métier

### Module 1 - Comprendre la solution

Durée :

```text
30 minutes
```

Contenu :

- contexte MECHA ;
- objectif maintenance prédictive ;
- rôle de l'IA ;
- limites du prototype ;
- place de l'humain dans la décision.

### Module 2 - Lire le dashboard

Durée :

```text
45 minutes
```

Contenu :

- accès Grafana ;
- lecture des panels ;
- machines critiques ;
- machines en warning ;
- historique du score ;
- alertes IA ;
- top machines critiques.

### Module 3 - Réagir à une alerte

Durée :

```text
45 minutes
```

Contenu :

- différence normal, warning, critical ;
- lecture des facteurs principaux ;
- décision selon le niveau ;
- documentation d'une action ;
- remontée d'un feedback.

### Module 4 - Support technique

Durée :

```text
1 heure
```

Public :

- DSI ;
- data / IA.

Contenu :

- Docker Compose ;
- `/health` ;
- logs `ai-api` ;
- PostgreSQL ;
- Grafana ;
- tests pytest ;
- CI locale.

---

## 7. Exemple de déroulé d'atelier

### Atelier métier de 1h30

| Temps | Sujet |
|---:|---|
| 10 min | rappel du contexte MECHA |
| 15 min | explication du moteur IA |
| 20 min | démonstration Grafana |
| 15 min | lecture d'une alerte critical |
| 10 min | lecture d'un cas normal |
| 10 min | questions/réponses |
| 10 min | questionnaire de retour |

---

## 8. Script de démonstration métier

1. Ouvrir Grafana.
2. Ouvrir `MECHA - Cockpit Maintenance IA`.
3. Montrer les machines critiques.
4. Montrer Zaragoza / CNC-02.
5. Lire le score de risque.
6. Lire les facteurs principaux.
7. Lire la recommandation.
8. Expliquer l'action attendue.
9. Montrer une machine normale.
10. Rappeler que l'IA aide mais ne décide pas seule.

Phrase de démonstration :

```text
Ici, la machine CNC-02 de Zaragoza ressort en critical. Le dashboard indique le score, les facteurs principaux et la recommandation. L'équipe maintenance peut donc prioriser une inspection.
```

---

## 9. Questions fréquentes

### Est-ce que l'IA décide automatiquement d'arrêter une machine ?

Non.

L'IA fournit une alerte et une recommandation.

La décision reste humaine.

### Est-ce que le score garantit une panne ?

Non.

Le score indique un risque, pas une certitude.

### Pourquoi une machine normale peut-elle devenir warning ?

Parce que ses données peuvent montrer une dérive progressive.

### Que faire si une alerte semble fausse ?

Il faut la documenter et la remonter à l'équipe projet.

### Est-ce que l'IA surveille les employés ?

Non.

Le système analyse des machines et des données industrielles.

### Les données sont-elles réelles ?

Dans ce prototype, les données sont simulées.

Une validation terrain serait nécessaire avant production.

---

## 10. Supports à remettre aux utilisateurs

| Support | Moment de remise |
|---|---|
| Fiche réflexe maintenance IA | pendant la formation dashboard |
| Guide utilisateur métier | avant le pilote |
| Questionnaire utilisateur | pendant et après le pilote |
| Synthèse des limites | avant la démonstration |
| Contact support | dès le début du pilote |

---

## 11. Critères de réussite de la formation

La formation est réussie si les utilisateurs savent :

- ouvrir le dashboard ;
- trouver les machines critiques ;
- lire un score de risque ;
- expliquer warning et critical ;
- lire les facteurs principaux ;
- appliquer l'action recommandée ;
- signaler une alerte incorrecte ;
- expliquer que l'IA ne décide pas seule.

---

## 12. Communication de clôture du pilote

À la fin du pilote, une communication doit présenter :

- nombre d'alertes générées ;
- nombre d'alertes consultées ;
- retours utilisateurs ;
- problèmes rencontrés ;
- améliorations proposées ;
- décision de poursuivre ou non ;
- conditions de généralisation.

---

## 13. Synthèse

Le plan de communication et de formation sert à rendre MECHA Predict AI compréhensible et acceptable.

La logique est :

```text
annoncer
expliquer
démontrer
former
accompagner
recueillir
améliorer
```