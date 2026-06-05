# MSPR 2 MECHA - Expression des besoins métier et cadrage du cas d'usage IA

## 1. Contexte et continuité avec la MSPR 1

Ce projet s'inscrit dans la continuité directe de la MSPR 1 MECHA.

Lors de la MSPR 1, l'équipe a conçu un cockpit Industrie 4.0 permettant de centraliser les données industrielles simulées de MECHA, de calculer des KPI standardisés, de visualiser les performances multi-sites et de déclencher des alertes opérationnelles.

La solution existante repose sur une architecture open source avec les briques suivantes :

- simulateur de données industrielles ;
- MQTT / Mosquitto pour la publication des données machines ;
- Telegraf pour la collecte et la normalisation ;
- InfluxDB pour la télémétrie en séries temporelles ;
- PostgreSQL pour les événements métier, les référentiels et les KPI ;
- Grafana pour les tableaux de bord et les alertes.

La MSPR 2 vise à franchir une nouvelle étape : transformer la faisabilité IA étudiée dans la MSPR 1 en un prototype fonctionnel de solution IA intégré au cockpit MECHA.

L'objectif principal est donc d'ajouter un module d'intelligence artificielle capable d'analyser les données machines et d'aider les équipes métiers à anticiper les risques de panne ou de comportement anormal.

---

## 2. Objectif du projet MSPR 2

L'objectif du projet est de concevoir et développer un prototype de maintenance prédictive pour MECHA.

Le prototype doit permettre de :

- exploiter des données industrielles simulées mais réalistes ;
- préparer un jeu de données adapté à l'apprentissage automatique ;
- entraîner et évaluer des modèles de machine learning ;
- prédire le niveau de risque d'une machine ;
- restituer les résultats IA de manière compréhensible pour les métiers ;
- intégrer les résultats dans une solution applicative via une API, une base de données et un tableau de bord ;
- préparer le déploiement progressif dans l'environnement industriel de MECHA.

---

## 3. Méthode de collecte des besoins

Dans le cadre pédagogique de cette MSPR, l'équipe ne dispose pas d'un contact direct avec l'entreprise MECHA. Le cahier des charges constitue donc la première source officielle du besoin.

Pour formaliser les besoins métiers, l'équipe s'appuie sur :

1. l'analyse du cahier des charges MSPR 2 ;
2. les résultats et limites identifiés lors de la MSPR 1 ;
3. un guide d'entretien simulé avec les principaux profils métiers ;
4. une synthèse des besoins fonctionnels et contraintes techniques.

La retranscription des besoins est réalisée sous forme de tableaux :

- tableau des parties prenantes ;
- tableau des besoins métiers ;
- tableau des exigences fonctionnelles ;
- tableau des contraintes ;
- tableau des critères d'acceptation.

---

## 4. Parties prenantes identifiées

| Partie prenante | Rôle dans MECHA | Besoins principaux |
|---|---|---|
| Direction industrielle | Pilote la performance des usines | Réduire les arrêts non planifiés, améliorer la disponibilité des machines, suivre les risques industriels |
| Responsable maintenance | Organise les interventions de maintenance | Anticiper les pannes, prioriser les machines à contrôler, comprendre les signaux faibles |
| Responsable production | Suit la production quotidienne | Limiter les interruptions, maintenir le débit, éviter les pertes de performance |
| Responsable qualité | Suit les non-conformités et rebuts | Identifier les dérives pouvant impacter la qualité produit |
| DSI | Gère l'infrastructure et l'intégration SI | Assurer une architecture stable, sécurisée, maintenable et compatible avec l'existant |
| Direction générale | Définit la stratégie Industrie 4.0 | Disposer d'une solution démontrant la valeur opérationnelle de l'IA |

---

## 5. Guide d'entretien simulé

### Questions pour la Direction industrielle

1. Quels sont les indicateurs industriels prioritaires pour suivre la performance des usines ?
2. Quels impacts ont les arrêts non planifiés sur la production et les coûts ?
3. Quelles usines ou lignes doivent être prioritaires pour un pilote IA ?
4. Quel niveau de précision est attendu pour considérer le prototype utile ?
5. Quels résultats doivent être visibles dans un tableau de bord de pilotage ?

### Questions pour le Responsable maintenance

1. Quelles machines génèrent le plus d'interventions ou d'arrêts ?
2. Quels signaux sont généralement observés avant une panne ?
3. Quelles données sont utiles pour détecter une dégradation machine ?
4. Quel délai d'anticipation serait utile : 1 heure, 8 heures, 24 heures ?
5. Quelle action doit être déclenchée lorsqu'une machine est identifiée comme à risque ?

### Questions pour le Responsable production

1. Quels arrêts perturbent le plus l'organisation de la production ?
2. Quels indicateurs permettent de voir qu'une machine ralentit ou dérive ?
3. Comment les alertes doivent-elles être priorisées ?
4. Quels écrans seraient utiles pour suivre les machines critiques ?
5. Comment éviter une surcharge d'alertes inutiles ?

### Questions pour le Responsable qualité

1. Quels défauts qualité peuvent être liés à un comportement machine anormal ?
2. Les dérives de température, vibration ou cycle time peuvent-elles impacter la conformité produit ?
3. Quels seuils qualité doivent être surveillés ?
4. Comment relier une alerte machine à un risque qualité ?
5. Quels résultats doivent être conservés pour la traçabilité ?

### Questions pour la DSI

1. Comment intégrer une solution IA dans l'architecture existante ?
2. Quels systèmes doivent être connectés : SCADA, MES, bases de données, dashboards ?
3. Quelles contraintes de sécurité IT/OT doivent être respectées ?
4. La solution doit-elle être déployée on-premise, dans Docker ou dans le cloud ?
5. Comment superviser le fonctionnement de l'API IA et du modèle ?

---

## 6. Synthèse des besoins métiers collectés

| Besoin métier | Description | Réponse prévue dans le prototype |
|---|---|---|
| Anticiper les risques machines | Les équipes veulent identifier une machine à risque avant l'arrêt | Modèle IA de prédiction du risque machine |
| Réduire les arrêts non planifiés | Les pannes provoquent des pertes de disponibilité | Score de risque et alerte maintenance |
| Comprendre la cause du risque | Les utilisateurs ne veulent pas une boîte noire | Affichage des facteurs principaux : vibration, température, puissance |
| Prioriser les actions | Toutes les machines ne nécessitent pas la même urgence | Niveaux normal, warning, critical |
| Exploiter les résultats dans le cockpit existant | MECHA dispose déjà d'un cockpit Grafana | Stockage des prédictions dans PostgreSQL et restitution dashboard |
| Préparer un déploiement industriel | La solution doit être reproductible et maintenable | API FastAPI, Docker, tests et CI/CD |

---

## 7. Cas d'usage IA retenu

### Cas d'usage principal

Le cas d'usage retenu est la maintenance prédictive des machines CNC.

Le prototype doit prédire si une machine présente un risque de panne ou de comportement anormal dans les prochaines 24 heures.

### Formulation métier

"En tant que responsable maintenance, je veux identifier les machines CNC présentant un risque élevé afin de planifier une intervention avant qu'un arrêt non planifié ne se produise."

### Formulation technique

À partir de données de télémétrie et d'événements industriels simulés, le système doit prédire une variable cible :

- `failure_next_24h` : indique si la machine risque de tomber en panne ou de générer un comportement critique dans les prochaines 24 heures ;
- `risk_level` : niveau de risque métier, avec les valeurs `normal`, `warning`, `critical` ;
- `risk_score` : score numérique entre 0 et 1 permettant de prioriser les machines.

---

## 8. Périmètre retenu

### Périmètre fonctionnel

Le prototype couvre :

- les machines CNC de MECHA ;
- les données de température, vibration, puissance, temps de cycle et événements d'arrêt ;
- la prédiction du risque machine ;
- l'explication simple du résultat IA ;
- l'exposition du résultat via une API ;
- le stockage des prédictions dans PostgreSQL ;
- la restitution dans un tableau de bord métier.

### Périmètre prioritaire pour la démonstration

Le scénario principal de démonstration concerne :

- site : Zaragoza ;
- ligne : Precision Machining ;
- machine : CNC-02 ;
- problème : signaux précurseurs de panne avec hausse de vibration, température et puissance ;
- objectif : identifier la machine comme à risque avant un arrêt non planifié.

Le site de Toulouse et la machine CNC-01 pourront être utilisés comme scénario secondaire pour illustrer une dérive qualité ou une dérive progressive de comportement machine.

---

## 9. Données nécessaires

| Donnée | Source prévue | Utilité pour l'IA |
|---|---|---|
| Température machine | Télémétrie simulée | Détecter surchauffe ou dérive thermique |
| Vibration RMS | Télémétrie simulée | Détecter usure, déséquilibre ou comportement anormal |
| Puissance électrique | Télémétrie simulée | Identifier surcharge ou effort inhabituel |
| État machine | Télémétrie / événements | Savoir si la machine est en production, arrêt ou idle |
| Temps de cycle | Production events | Détecter ralentissement ou perte de performance |
| Historique d'arrêts | Downtime events | Créer des indicateurs de risque |
| Historique maintenance | Maintenance events | Mesurer le temps depuis la dernière intervention |
| Identifiants usine/ligne/machine | Référentiels | Relier les données au bon équipement |

---

## 10. Sorties attendues de la solution IA

Le module IA doit produire les informations suivantes :

| Sortie IA | Description | Exemple |
|---|---|---|
| `risk_score` | Score de risque entre 0 et 1 | 0.87 |
| `risk_level` | Niveau métier du risque | critical |
| `failure_next_24h` | Risque de défaillance ou comportement critique sous 24h | true |
| `main_factors` | Variables ayant le plus influencé la prédiction | vibration, power, temperature |
| `recommendation` | Action conseillée pour le métier | Inspecter la machine sous 24h |
| `model_version` | Version du modèle utilisé | xgboost_v1 |

---

## 11. Contraintes métier et techniques

| Contrainte | Impact sur le projet |
|---|---|
| Pas de données industrielles réelles | Utilisation de données simulées cohérentes avec MECHA |
| Données capteurs potentiellement bruitées | Prévoir nettoyage, contrôles et agrégations |
| Historique maintenance limité | Utiliser un prototype supervisé sur données simulées et garder une approche anomaly detection |
| Environnement industriel sensible | Prévoir un déploiement progressif et sécurisé |
| Besoin d'explicabilité | Choisir des modèles interprétables et afficher les facteurs principaux |
| Continuité de production | La solution doit être une aide à la décision, pas un blocage automatique de machine |
| Stack MSPR 1 déjà existante | Réutiliser PostgreSQL, InfluxDB, Docker et Grafana |
| Soutenance courte | Préparer une démonstration simple et lisible |

---

## 12. Exigences fonctionnelles

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| F-01 | Générer ou préparer un dataset IA à partir des données MECHA simulées | Haute |
| F-02 | Nettoyer et transformer les données avant entraînement | Haute |
| F-03 | Entraîner au moins un modèle de classification du risque machine | Haute |
| F-04 | Comparer le modèle IA à une règle métier simple ou un modèle de référence | Moyenne |
| F-05 | Évaluer le modèle avec des métriques adaptées | Haute |
| F-06 | Exposer une prédiction via une API | Haute |
| F-07 | Stocker les prédictions dans PostgreSQL | Haute |
| F-08 | Afficher les résultats IA dans un tableau de bord métier | Haute |
| F-09 | Fournir une recommandation simple à l'utilisateur | Moyenne |
| F-10 | Documenter les limites du modèle | Haute |

---

## 13. Exigences non fonctionnelles

| ID | Exigence non fonctionnelle | Description |
|---|---|---|
| NF-01 | Reproductibilité | La solution doit pouvoir être lancée avec Docker |
| NF-02 | Maintenabilité | Le code doit être structuré dans un module `ai/` séparé |
| NF-03 | Testabilité | Des tests unitaires et d'intégration doivent être fournis |
| NF-04 | Lisibilité | Les résultats doivent être compréhensibles pour un utilisateur métier |
| NF-05 | Sécurité | Les bases et services ne doivent pas exposer inutilement les données |
| NF-06 | Évolutivité | L'architecture doit pouvoir être étendue aux 5 usines |
| NF-07 | Traçabilité | Les prédictions doivent être conservées avec date, machine et version du modèle |

---

## 14. Critères d'acceptation

Le projet sera considéré comme acceptable si :

1. le dataset IA est généré et documenté ;
2. le pipeline de préparation des données fonctionne ;
3. au moins deux approches sont comparées : règle métier / baseline et modèle ML ;
4. un modèle principal est sélectionné et justifié ;
5. les métriques du modèle sont calculées et interprétées ;
6. l'API IA retourne une prédiction pour une machine ;
7. les résultats IA sont stockés dans PostgreSQL ;
8. les prédictions sont visibles dans un dashboard ou une interface métier ;
9. les tests principaux sont exécutables ;
10. une configuration Docker permet de lancer la solution ;
11. une documentation technique et un guide utilisateur sont fournis ;
12. une stratégie de déploiement progressif et de conduite du changement est décrite.

---

## 15. Hors périmètre du prototype

Le prototype ne couvre pas :

- la connexion à de vrais automates PLC ;
- l'intégration directe à un ERP ou à SAP ;
- la création automatique d'ordres de maintenance ;
- le remplacement d'une décision humaine par une décision automatique ;
- un modèle deep learning industriel complet de type LSTM ou Transformer ;
- une validation sur données réelles de production.

Ces éléments sont positionnés dans la roadmap d'industrialisation.

---

## 16. Justification du choix du cas d'usage

La maintenance prédictive est retenue car elle répond directement aux enjeux de MECHA :

- réduire les arrêts non planifiés ;
- exploiter les données capteurs déjà simulées dans la MSPR 1 ;
- améliorer la disponibilité des machines ;
- fournir une valeur métier claire aux équipes maintenance et production ;
- démontrer concrètement l'apport de l'IA dans le cockpit Industrie 4.0.

Ce cas d'usage est également cohérent avec les scénarios déjà présents dans la MSPR 1, notamment les signaux précurseurs observés sur Zaragoza / CNC-02.

---

## 17. Phrase de synthèse pour la soutenance

Dans la MSPR 1, nous avons construit le socle data et BI de MECHA. Dans la MSPR 2, nous ajoutons un module IA de maintenance prédictive. Ce module prépare les données machines, entraîne un modèle de prédiction du risque, expose les résultats via une API, les stocke dans PostgreSQL et les rend exploitables dans un tableau de bord métier pour aider les équipes maintenance et production à intervenir plus tôt.
