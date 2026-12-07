# Journal de bord IA — MARCHÉ

## 1. Démarrage

**Prompt** : « Voici le cadrage du projet MARCHÉ et le guide de réalisation en 9 étapes. Propose l'arborescence, crée l'environnement, pytest, le README, `AGENTS.md` et `BACKLOG.md`. »

**Résultat** : arborescence `marche/`, `config/`, `sql/`, `tests/`, `tools/`, `docs/`, `journal/` ; `pyproject.toml` ; 21 tests ; ce README.

## 2. Erreurs de l'IA et corrections

| Problème | Ce qui s'est passé | Correction |
|---|---|---|
| `psycopg[binary]` | DLL bloquée par la stratégie de contrôle d'application de Windows (`ImportError: no pq wrapper available`) | Pilote **pg8000**, pur Python, sans DLL |
| Docker PostgreSQL 18 | Le conteneur sortait avec `PostgreSQL data in /var/lib/postgresql/data (unused mount/volume)` | Volume monté sur `/var/lib/postgresql`, pas `/data` |
| Composition Euronext | L'endpoint `ajax/getIndexComposition` renvoie une charge chiffrée ; le POST vers un serveur local a été bloqué par le CSP | Extraction du tableau rendu dans le navigateur, transmission par navigation vers un serveur local |
| `pip install -e .` | Échec de découverte de paquets (plusieurs dossiers racine) | `[tool.setuptools] packages = ["marche", "marche.sources"]` |
| Outils en ligne de commande | `ModuleNotFoundError: marche` depuis `tools/` | Installation éditable du paquet |

## 3. Décisions prises avec l'IA

- **Stellantis** : Yahoo propose d'abord Milan (`STLAM.MI`) ; la place Euronext est Paris. Correction manuelle vers `STLAP.PA`, documentée.
- **Schéma** : `code` en interne, vue `prix_commun` par ISIN. Aucune réécriture du guide, contrat de plateforme respecté.
- **Horizon** : 5 ans conformément au cadrage, paramétrable pour PTF.
- **ETF** : pas d'ISIN inventé ; Yahoo ne le fournit pas, RÉF le complétera.
- **Agent superviseur** : exclu du cadrage, signalé comme critère manquant dans `BACKLOG.md` (M-22).

## 4. Ce que l'IA n'a pas fait

- Elle n'a pas créé de compte Twelve Data : la clé doit être fournie par l'équipe.
- Elle n'a pas corrigé les anomalies : le contrôle est en lecture seule.
- Elle n'a pas fabriqué de valeur manquante : `^SBF120` reste à un jour, documenté.
- Elle n'a pas écrit de recommandation d'investissement.

## 5. Résultats et contrôles

- Premier passage : 131/131 instruments, 164 768 prix, 636 opérations, 11/11 séries BCE, 58 anomalies.
- Passages incrémentaux (2 et 3) : 649 prix reçus, 0 nouveau, 164 768 lignes inchangées.
- Contrôle indépendant Euronext : SBF 120 et Stellantis concordants à 0,00 % ; Atos confirmé comme erreur de source (regroupement mal daté). Voir `docs/controle_sources.md`.
- Les causes datées ont été appliquées au second passage (5 anomalies classées).
- Le 07/12/2026, 52 causes datées ont été ajoutées après vérification dans la presse financière et les communiqués : 59 anomalies sur 60 sont classées, 1 reste à instruire (Inventiva, 10/10/2022). Aucun prix n'a été corrigé.
- `AGENTS.md` retiré le 29/11/2026 à la demande : jugé inutile tel quel. `CLAUDE.md` n'a jamais existé.
- Le 30/11/2026, `AGENTS.md` est réécrit (besoin, contrats, conventions, critères des 9 étapes, limites) et `CLAUDE.md` l'importe ; les deux ne sont plus ignorés par Git.
- Le 07/12/2026, les écarts code/tests/cahier des charges M-27 à M-32 sont corrigés : `--verifier` en lecture seule, `prix_ecrits` limité aux nouvelles lignes, `IS DISTINCT FROM`, BCE incrémentale, `sslmode`, paramètres YAML inconnus refusés. La suite passe de 28 à 37 tests.

## 6. Vérifications faites par l'équipe (à compléter)

- [ ] Comparer le cours de TotalEnergies avec un site de Bourse.
- [ ] Ouvrir les tables dans pgAdmin et vérifier les clés.
- [ ] Classer au moins trois anomalies sur un site d'information financière.
- [ ] Vérifier la couverture de l'offre gratuite Twelve Data pour Euronext Paris.
