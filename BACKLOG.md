# BACKLOG — MARCHÉ

État au 07/12/2026. `[x]` fait, `[~]` partiel, `[ ]` à faire.

## Tickets

| ID | Étape | Tâche | Statut | Critère de fait |
|---|---|---|---|---|
| M-01 | 1 | Dépôt et arborescence | [x] | Les dossiers `src/marche/`, `data/`, `config/`, `sql/`, `tests/`, `tools/`, `docs/` et `journal/` existent. |
| M-02 | 1 | Environnement et dépendances | [x] | `python -m pytest` démarre dans le venv. |
| M-03 | 1 | `AGENTS.md` et `CLAUDE.md` | [x] | Besoin, contrats et hors-périmètre écrits. |
| M-04 | 2 | `docs/sources.md` | [x] | Sources, conditions et limites décrites. |
| M-05 | 3 | Composition Euronext du 27/11/2026 | [x] | 142 actifs datés. |
| M-06 | 3 | Résolution ISIN et Luhn | [x] | 120 actions avec un ISIN valide. |
| M-07 | 3 | `config/actifs.yaml` | [x] | 142 actifs, aucun doublon. |
| M-08 | 4 | Schéma, vue et référentiel | [x] | 4 tables, vue `prix_commun`, 142 actifs en base. |
| M-09 | 5 | Collecte de 5 ans par lots de 45 | [x] | 131/131 instruments, 164 784 prix. |
| M-10 | 5 | Dividendes, divisions, regroupements | [x] | 637 opérations classées. |
| M-11 | 6 | 11 séries BCE | [x] | 11/11 séries, 14 051 valeurs. |
| M-12 | 5 | Reprise incrémentale `max(date) - 5 j` | [x] | Second passage : 0 nouveau. |
| M-13 | 7 | Cinq règles de qualité | [x] | 60 anomalies listées. |
| M-14 | 7 | Causes d'anomalies | [x] | 59 anomalies classées, 1 à instruire. |
| M-15 | 8 | Journal et bilan | [x] | Une ligne et une section par passage. |
| M-16 | 5 | CLI complète | [x] | Options et codes de sortie 0/1/2 conformes. |
| M-17 | vague 2 | API `GET /cours/{isin}` et OpenAPI | [ ] | Répond pour un ISIN connu. |
| M-18 | vague 2 | Outils MCP | [ ] | Outils branchés avec APP. |
| M-19 | transverse | Tests automatisés | [x] | 37 tests passent, dont 13 avec PostgreSQL. |
| M-20 | transverse | ADR et journal IA | [x] | ADR-001 et ADR-002 écrites, journal à jour. |
| M-21 | 9 | Deuxième source | [~] | SBF 120 et Stellantis à 0,00 % via Euronext ; Atos : cours quotidien non couvert, repli hebdomadaire préparé. |
| M-22 | vague 2 | Agent superviseur | [ ] | Décision actée. |
| M-23 | 1 | `docs/code.md` et son test | [x] | `test_documentation` passe. |
| M-24 | 1 | PostgreSQL natif et `.env.example` | [x] | `--verifier` OK sur le port 5432. |
| M-25 | 5 | Optimisations mesurées | [x] | 37,4 s contre 421,6 s au premier passage. |
| M-26 | 1 | URL de `boursia_test` | [x] | 7 tests avec la base passent. |
| M-27 | 6 | BCE incrémentale | [x] | Reprise à la dernière date ; premier passage complet. |
| M-28 | 5 | `IS DISTINCT FROM` | [x] | Une ligne inchangée n'est pas réécrite ; test dédié. |
| M-29 | 5 | Compteur `prix_ecrits` | [x] | Compteur égal aux nouvelles lignes ; test dédié. |
| M-30 | 1 | `sslmode` dans `analyser_url` | [x] | L'URL conserve `sslmode` et la connexion crée le contexte TLS. |
| M-31 | 1 | `--verifier` sans écriture | [x] | Zéro écriture pendant la vérification ; test dédié. |
| M-32 | 3 | Paramètre YAML inconnu | [x] | La clé est signalée avec son nom ; test dédié. |
| M-33 | 1 | Docs alignées sur PostgreSQL 19 | [x] | Aucune mention native de la version 18 ; Docker 18 assumé. |
| M-34 | 7 | Seuil d'historique court absolu (4 ans) | [x] | 4 actifs signalés, tests et ADR-003. |

## Performance (mesurée)

| Poste | Avant | Après | Gain |
|---|---:|---:|---:|
| Passage complet | 421,6 s | 37,4 s | ×11 |
| Écriture SQL | 3,9 ms/ligne | 0,08 ms/ligne | ×48 |
| Normalisation Yahoo (57 600 lignes) | 3,59 s | 0,19 s | ×19 |
| BCE (11 séries) | 14,4 s | 0,2 s | ×72 |

Écritures par paquets de 500, lecture par colonnes, BCE en 6 fils, mesure avant et après. `--only qualite,rapport` recalcule sans réseau.

## Décisions ouvertes

1. Agent superviseur : la fiche projet l'impose, le cadrage l'exclut.
2. Horizon 10 ans pour PTF, alors que le cadrage fixe 5 ans (paramètre prévu).
3. API et MCP en vague 2 avec APP ; schéma et vue prêts.
4. ISIN des ETF à compléter avec RÉF ; Yahoo ne les fournit pas.
5. Base : natif 5432 au développement, Docker 5433 en variante, Supabase/Neon pour l'intégration.

## Intégration

- Livrer `prix_commun` et `GET /cours/{isin}` à APP et VALO.
- Confirmer avec RÉF le format des opérations sur titres.
- Mesurer la couverture et expliquer les 3 anomalies les plus fortes.
