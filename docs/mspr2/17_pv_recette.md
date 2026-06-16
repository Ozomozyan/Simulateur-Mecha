# MSPR 2 MECHA - Procès-verbal de recette prototype

## 1. Informations générales

| Élément | Valeur |
|---|---|
| Projet | MECHA Predict AI |
| MSPR | MSPR 2.2 |
| Objet | Recette du prototype IA de maintenance prédictive |
| Version | Prototype local |
| Environnement | Local Docker + Python |
| Date | À compléter |
| Réalisé par | À compléter |
| Validé par | À compléter |

---

## 2. Périmètre de recette

Le périmètre testé couvre :

- génération des données ;
- préparation du dataset ;
- entraînement des modèles ;
- entraînement du moteur hybride ;
- API FastAPI ;
- stockage PostgreSQL ;
- dashboard Grafana ;
- Docker Compose ;
- tests automatisés ;
- documentation.

---

## 3. Cas de test de recette

| ID | Cas de test | Résultat attendu | Statut |
|---|---|---|---|
| RCT-001 | Générer le dataset IA | fichiers raw et processed générés | ☐ OK / ☐ KO |
| RCT-002 | Préparer le dataset | train/test/features générés | ☐ OK / ☐ KO |
| RCT-003 | Entraîner modèles classiques | rapport modèle généré | ☐ OK / ☐ KO |
| RCT-004 | Entraîner moteur hybride | `mecha_risk_engine.joblib` généré | ☐ OK / ☐ KO |
| RCT-005 | Lancer API | Swagger accessible | ☐ OK / ☐ KO |
| RCT-006 | Tester `/health` | status OK | ☐ OK / ☐ KO |
| RCT-007 | Tester `/model-info` | moteur hybride chargé | ☐ OK / ☐ KO |
| RCT-008 | Tester machine normale | prédiction retournée | ☐ OK / ☐ KO |
| RCT-009 | Tester Zaragoza / CNC-02 | prédiction risque retournée | ☐ OK / ☐ KO |
| RCT-010 | Initialiser PostgreSQL | `/db/init` OK | ☐ OK / ☐ KO |
| RCT-011 | Stocker prédiction | ligne créée dans `ai_predictions` | ☐ OK / ☐ KO |
| RCT-012 | Lire dernières prédictions | `/predictions/latest` OK | ☐ OK / ☐ KO |
| RCT-013 | Ouvrir Grafana | dashboard accessible | ☐ OK / ☐ KO |
| RCT-014 | Voir alertes IA | table alertes remplie | ☐ OK / ☐ KO |
| RCT-015 | Lancer tests pytest | tests pass | ☐ OK / ☐ KO |
| RCT-016 | Lancer tests PostgreSQL | tests pass | ☐ OK / ☐ KO |
| RCT-017 | Build Docker API | image construite | ☐ OK / ☐ KO |
| RCT-018 | CI locale | script terminé avec succès | ☐ OK / ☐ KO |

---

## 4. Critères d'acceptation

Le prototype est accepté si :

| Critère | Validation |
|---|---|
| API disponible | ☐ OK / ☐ KO |
| moteur hybride chargé | ☐ OK / ☐ KO |
| prédiction normale disponible | ☐ OK / ☐ KO |
| prédiction critique disponible | ☐ OK / ☐ KO |
| stockage PostgreSQL fonctionnel | ☐ OK / ☐ KO |
| dashboard Grafana fonctionnel | ☐ OK / ☐ KO |
| tests automatisés passants | ☐ OK / ☐ KO |
| Docker opérationnel | ☐ OK / ☐ KO |
| documentation présente | ☐ OK / ☐ KO |

---

## 5. Résultats de recette

### Résumé

| Indicateur | Résultat |
|---|---|
| Nombre de cas testés | 18 |
| Nombre OK | À compléter |
| Nombre KO | À compléter |
| Nombre bloquants | À compléter |

---

## 6. Anomalies constatées

| ID anomalie | Description | Gravité | Décision |
|---|---|---|---|
| ANO-001 | À compléter | mineure / majeure / bloquante | À compléter |

---

## 7. Réserves

Réserves identifiées :

- données simulées ;
- absence d'authentification ;
- absence de HTTPS ;
- seuils à valider avec les métiers ;
- pas encore d'intégration GMAO ;
- pas encore de scheduler de prédiction.

---

## 8. Décision de recette

Choisir une option :

| Décision | Statut |
|---|---|
| Prototype accepté sans réserve | ☐ |
| Prototype accepté avec réserves | ☐ |
| Prototype refusé | ☐ |

Commentaires :

```text
À compléter
```

---

## 9. Signatures

| Rôle | Nom | Signature | Date |
|---|---|---|---|
| Équipe projet | À compléter | À compléter | À compléter |
| Référent technique | À compléter | À compléter | À compléter |
| Référent métier | À compléter | À compléter | À compléter |
| Direction / jury | À compléter | À compléter | À compléter |

---

## 10. Conclusion

Ce procès-verbal de recette permet de formaliser la validation du prototype.

Il montre que la solution a été testée sur ses principaux composants :

```text
données
IA
API
PostgreSQL
Grafana
Docker
tests
documentation
```

La recette peut servir de preuve dans le dossier MSPR.