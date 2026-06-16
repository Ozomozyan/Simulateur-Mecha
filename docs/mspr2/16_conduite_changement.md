# MSPR 2 MECHA - Plan de conduite du changement

## 1. Objectif

Ce document présente le plan de conduite du changement associé au prototype **MECHA Predict AI**.

Le projet introduit une solution IA de maintenance prédictive dans le cockpit industriel MECHA.

La conduite du changement vise à accompagner les utilisateurs métier dans l'adoption de cette nouvelle brique :

```text
Données machine
   ↓
Moteur IA
   ↓
Score de risque
   ↓
Dashboard Grafana
   ↓
Décision maintenance
```

L'objectif n'est pas de remplacer les équipes, mais de leur fournir un outil d'aide à la décision.

---

## 2. Pourquoi une conduite du changement est nécessaire ?

L'introduction d'une IA dans un environnement industriel peut créer plusieurs réactions :

- intérêt pour l'anticipation des pannes ;
- crainte d'une décision automatique ;
- doute sur la fiabilité du score ;
- difficulté à interpréter les résultats ;
- risque de surcharge d'alertes ;
- besoin de formation sur le dashboard.

La conduite du changement permet donc de :

- expliquer le rôle exact de l'IA ;
- rassurer les utilisateurs ;
- former les équipes ;
- organiser le pilote ;
- recueillir les retours terrain ;
- ajuster les seuils et les usages.

---

## 3. Principe clé

Le message principal à communiquer est :

```text
L'IA ne remplace pas la décision humaine.
Elle aide à prioriser les machines à surveiller.
```

MECHA Predict AI doit être présenté comme :

```text
un outil d'aide à la décision maintenance
```

et non comme :

```text
un système automatique de pilotage industriel
```

---

## 4. Parties prenantes concernées

| Partie prenante | Impact du projet | Besoin d'accompagnement |
|---|---|---|
| Responsable maintenance | utilise les alertes IA pour prioriser les inspections | formation dashboard et interprétation des risques |
| Technicien maintenance | reçoit potentiellement des contrôles à réaliser | explication des facteurs et procédure d'action |
| Responsable production | adapte le planning si une machine est critique | compréhension des niveaux de risque |
| Responsable qualité | suit les dérives pouvant impacter les rebuts | lecture des signaux liés à la qualité |
| Direction industrielle | suit les risques multi-sites | lecture synthétique des KPI IA |
| DSI | maintient API, PostgreSQL, Docker, Grafana | documentation technique et supervision |
| Équipe data / IA | maintient le modèle et les seuils | suivi performance, feedback, réentraînement |
| Opérateurs de ligne | peuvent être sollicités pour confirmer une alerte | communication simple sur le rôle de l'IA |

---

## 5. Changements introduits

### 5.1 Avant MECHA Predict AI

Les équipes se basaient principalement sur :

- les alertes classiques ;
- les arrêts déjà constatés ;
- l'expérience terrain ;
- les KPI de production ;
- les interventions de maintenance planifiées.

### 5.2 Après MECHA Predict AI

Les équipes disposent aussi de :

- un score de risque par machine ;
- un niveau `normal`, `warning` ou `critical` ;
- une prédiction `failure_next_24h` ;
- des facteurs explicatifs ;
- une recommandation d'action ;
- un historique des prédictions dans PostgreSQL ;
- un dashboard Grafana dédié.

---

## 6. Impacts métier

| Métier | Impact principal | Exemple |
|---|---|---|
| Maintenance | priorisation des inspections | CNC-02 Zaragoza en critical |
| Production | anticipation des perturbations | ajuster planning si une machine devient critique |
| Qualité | détection des dérives machine | vibration ou cycle time anormal |
| Direction | vision multi-site des risques | comparer Toulouse, Zaragoza, Lyon |
| DSI | exploitation d'un service IA Dockerisé | supervision API et base PostgreSQL |

---

## 7. Risques d'adoption

| Risque | Description | Impact | Mesure de réduction |
|---|---|---|---|
| Méfiance envers l'IA | les utilisateurs ne font pas confiance au score | faible adoption | expliquer les facteurs principaux |
| Peur du remplacement | les équipes pensent que l'IA décide à leur place | résistance | rappeler que la décision finale reste humaine |
| Trop d'alertes | les utilisateurs ignorent les alertes | perte de valeur | ajuster les seuils et prioriser critical |
| Mauvaise interprétation | confusion entre warning et critical | mauvaises décisions | formation et fiche réflexe |
| Données simulées | résultats non réels au stade prototype | surinterprétation | expliquer les limites clairement |
| Problème technique | API ou Grafana indisponible | interruption usage | prévoir support DSI et healthchecks |
| Absence de feedback | le modèle ne s'améliore pas | stagnation | organiser retours utilisateurs |

---

## 8. Messages clés à communiquer

| Message | Objectif |
|---|---|
| L'IA est un outil d'aide à la décision | éviter la peur d'automatisation |
| Le score n'est pas une vérité absolue | encourager la validation terrain |
| Les facteurs expliquent le risque | rendre l'IA compréhensible |
| Le pilote démarre sur un périmètre limité | rassurer sur le déploiement progressif |
| Les retours utilisateurs serviront à ajuster le système | impliquer les équipes |
| Les données du prototype sont simulées | rester transparent |

---

## 9. Stratégie de déploiement progressif

Le déploiement doit être progressif.

### Phase 1 - Démonstration interne

Objectif :

```text
montrer le fonctionnement du prototype
```

Périmètre :

- équipe projet ;
- DSI ;
- responsable maintenance ;
- responsable production.

Actions :

- démonstration API ;
- démonstration dashboard Grafana ;
- explication du moteur hybride ;
- rappel des limites.

### Phase 2 - Pilote Zaragoza / CNC-02

Objectif :

```text
tester l'usage métier sur le scénario principal
```

Périmètre :

- usine Zaragoza ;
- machine CNC-02 ;
- maintenance et production.

Actions :

- suivre les alertes critical ;
- comparer avec les signaux simulés ;
- recueillir les retours utilisateurs ;
- ajuster seuils et présentation.

### Phase 3 - Extension Toulouse / CNC-01

Objectif :

```text
tester un scénario de dérive progressive
```

Périmètre :

- usine Toulouse ;
- machine CNC-01 ;
- qualité et maintenance.

Actions :

- observer les warning ;
- analyser les dérives ;
- vérifier la compréhension des facteurs.

### Phase 4 - Généralisation multi-site

Objectif :

```text
étendre le cockpit IA à toutes les usines simulées
```

Périmètre :

- Zaragoza ;
- Toulouse ;
- Lyon ;
- Lille ;
- Valencia.

Actions :

- suivre les risques multi-sites ;
- former les responsables locaux ;
- standardiser la procédure de réaction.

---

## 10. Planning de conduite du changement

| Semaine | Action | Public concerné | Livrable |
|---|---|---|---|
| S1 | Présentation du besoin et du prototype | direction, maintenance, DSI | support de présentation |
| S2 | Démonstration API et dashboard | maintenance, production | scénario de démonstration |
| S3 | Formation lecture des risques | utilisateurs métier | guide utilisateur |
| S4 | Pilote Zaragoza / CNC-02 | maintenance Zaragoza | retours terrain |
| S5 | Ajustement seuils et affichages | équipe projet, métiers | version corrigée |
| S6 | Extension Toulouse / CNC-01 | qualité, maintenance | synthèse adoption |
| S7 | Préparation multi-site | direction, DSI | plan de déploiement |
| S8 | Bilan et décision de généralisation | direction industrielle | rapport de validation |

---

## 11. Plan de formation

### Formation 1 - Découverte de la solution

Public :

- direction industrielle ;
- responsables maintenance ;
- responsables production ;
- responsables qualité.

Objectifs :

- comprendre le rôle de l'IA ;
- comprendre le périmètre du prototype ;
- comprendre les limites.

Durée :

```text
30 minutes
```

### Formation 2 - Utilisation du dashboard

Public :

- responsables maintenance ;
- techniciens maintenance ;
- production.

Objectifs :

- ouvrir Grafana ;
- lire les machines critiques ;
- lire les alertes ;
- comprendre le score de risque ;
- utiliser les recommandations.

Durée :

```text
45 minutes
```

### Formation 3 - Interprétation métier

Public :

- maintenance ;
- qualité ;
- production.

Objectifs :

- comprendre les facteurs principaux ;
- différencier normal, warning, critical ;
- décider d'une action adaptée ;
- documenter les retours.

Durée :

```text
45 minutes
```

### Formation 4 - Support technique

Public :

- DSI ;
- équipe data / IA.

Objectifs :

- lancer Docker Compose ;
- vérifier `/health` ;
- vérifier PostgreSQL ;
- consulter les logs API ;
- relancer Grafana ;
- exécuter les tests.

Durée :

```text
1 heure
```

---

## 12. Support utilisateur

Les supports prévus sont :

| Support | Public | Fichier |
|---|---|---|
| Guide utilisateur métier | maintenance, production, qualité | `15_guide_utilisateur_metier.md` |
| Fiche réflexe | techniciens, responsables | `15_fiche_reflexe_maintenance_ia.md` |
| Documentation Docker | DSI | `11_deploiement_docker_api_ia.md` |
| Plan de tests | équipe projet, DSI | `12_plan_tests.md` |
| README | tout public technique | `README.md` |
| Plan de conduite du changement | management | `16_conduite_changement.md` |

---

## 13. Gouvernance du changement

| Rôle | Responsabilité |
|---|---|
| Sponsor projet | valide l'intérêt industriel |
| Responsable maintenance | pilote l'usage opérationnel |
| Responsable production | analyse l'impact sur le planning |
| Responsable qualité | analyse le lien avec les rebuts |
| DSI | garantit la disponibilité technique |
| Équipe data / IA | maintient le modèle et les seuils |
| Référent site | collecte les retours terrain |
| Utilisateurs finaux | testent et remontent les problèmes |

---

## 14. Matrice RACI

| Activité | Direction | Maintenance | Production | Qualité | DSI | Data / IA |
|---|---|---|---|---|---|---|
| Valider le cas d'usage | A | R | C | C | C | R |
| Déployer API et dashboard | I | C | I | I | A/R | C |
| Lire les alertes | I | A/R | C | C | I | I |
| Décider une inspection | I | A/R | C | C | I | I |
| Ajuster les seuils | C | C | C | C | I | A/R |
| Former les utilisateurs | C | R | C | C | C | A/R |
| Suivre les indicateurs d'adoption | A | R | C | C | C | R |
| Maintenir l'infrastructure | I | I | I | I | A/R | C |

Légende :

| Lettre | Signification |
|---|---|
| R | réalise |
| A | responsable final |
| C | consulté |
| I | informé |

---

## 15. Gestion des retours utilisateurs

Les retours doivent être collectés pendant le pilote.

Types de retours attendus :

- alerte pertinente ;
- alerte inutile ;
- score trop élevé ;
- score trop faible ;
- facteur difficile à comprendre ;
- recommandation insuffisante ;
- problème d'interface ;
- besoin d'un filtre supplémentaire ;
- besoin d'un export ;
- besoin d'une alerte automatique.

Les retours peuvent être collectés via :

- questionnaire ;
- réunion courte hebdomadaire ;
- tableau de suivi ;
- issue GitHub ;
- fichier partagé.

---

## 16. Indicateurs d'adoption

| Indicateur | Objectif |
|---|---|
| Nombre d'utilisateurs formés | mesurer la diffusion |
| Nombre de connexions au dashboard | vérifier l'usage |
| Nombre d'alertes consultées | mesurer l'intérêt métier |
| Nombre de retours collectés | mesurer l'implication |
| Nombre d'alertes jugées utiles | évaluer la pertinence |
| Nombre d'alertes ignorées | détecter l'alert fatigue |
| Temps moyen de réaction à un critical | mesurer l'amélioration opérationnelle |
| Nombre d'interventions planifiées après alerte | relier IA et action métier |

---

## 17. Critères de réussite du changement

Le changement est considéré réussi si :

| Critère | Attendu |
|---|---|
| Compréhension | les utilisateurs comprennent normal, warning, critical |
| Acceptation | les utilisateurs ne considèrent pas l'IA comme une décision automatique |
| Utilisation | le dashboard est consulté régulièrement |
| Action | les alertes critical déclenchent une vérification |
| Feedback | les utilisateurs remontent les alertes pertinentes ou non |
| Amélioration | les seuils et l'affichage sont ajustés |
| Support | la DSI sait relancer et diagnostiquer la solution |

---

## 18. Gestion de l'alert fatigue

L'alert fatigue correspond à une situation où les utilisateurs reçoivent trop d'alertes et finissent par les ignorer.

Mesures prévues :

- prioriser les alertes `critical` ;
- limiter les alertes répétées identiques ;
- afficher les facteurs principaux ;
- suivre les alertes inutiles ;
- ajuster les seuils ;
- proposer une synthèse par machine plutôt qu'une liste trop longue ;
- recueillir l'avis des utilisateurs.

---

## 19. Positionnement éthique et humain

MECHA Predict AI doit respecter un principe clair :

```text
humain dans la boucle
```

Cela signifie :

- l'IA propose ;
- le métier vérifie ;
- la maintenance décide ;
- la décision est documentée.

Le prototype ne doit pas être présenté comme un outil de surveillance des personnes.

Il analyse des machines, pas des employés.

---

## 20. Limites communiquées aux utilisateurs

Les limites doivent être expliquées dès le départ :

- les données sont simulées ;
- le modèle n'est pas validé sur données réelles ;
- les seuils sont des hypothèses ;
- une alerte ne garantit pas une panne ;
- une absence d'alerte ne garantit pas une absence de problème ;
- le système ne remplace pas l'expertise maintenance.

---

## 21. Plan de support

| Niveau | Responsable | Exemples de demandes |
|---|---|---|
| Niveau 1 | référent métier | question sur le score ou le dashboard |
| Niveau 2 | DSI | problème Grafana, Docker, API |
| Niveau 3 | équipe data / IA | problème modèle, seuils, réentraînement |

---

## 22. Communication en cas d'incident

Si l'API IA est indisponible :

1. prévenir les utilisateurs que les prédictions ne sont pas mises à jour ;
2. vérifier `/health` ;
3. vérifier le conteneur `ai-api` ;
4. vérifier PostgreSQL ;
5. relancer le service si nécessaire ;
6. documenter l'incident.

Phrase type :

```text
Le service IA est temporairement indisponible. Les équipes doivent utiliser la supervision classique jusqu'au rétablissement du service.
```

---

## 23. Décision de généralisation

Après le pilote, la généralisation doit être décidée selon :

| Dimension | Question |
|---|---|
| Utilité métier | les alertes aident-elles réellement à prioriser ? |
| Fiabilité | les alertes sont-elles compréhensibles et cohérentes ? |
| Adoption | les utilisateurs consultent-ils le dashboard ? |
| Exploitabilité | la DSI peut-elle maintenir la solution ? |
| Évolutivité | la solution peut-elle couvrir plusieurs sites ? |
| Risque | les limites sont-elles maîtrisées ? |

---

## 24. Synthèse pour la soutenance

Phrase simple :

> La conduite du changement prévoit un déploiement progressif, d'abord en démonstration, puis en pilote sur Zaragoza / CNC-02, avant une extension multi-site. L'objectif est d'accompagner les utilisateurs, de limiter la méfiance envers l'IA, de former les équipes et de recueillir les retours terrain pour améliorer le prototype.

---

## 25. Conclusion

La réussite de MECHA Predict AI ne dépend pas seulement du modèle IA.

Elle dépend aussi de l'adoption par les utilisateurs.

Ce plan de conduite du changement permet de transformer le prototype en solution progressivement utilisable par les équipes métier.

La logique retenue est :

```text
expliquer
former
piloter
écouter
ajuster
déployer
```