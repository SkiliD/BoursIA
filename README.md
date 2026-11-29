# BoursIA — projet MARCHÉ

Collecte et contrôle des données de marché de la plateforme BoursIA : les 120 actions du SBF 120, 6 indices, 5 ETF, 4 taux de change et 7 taux d'intérêt de la BCE. Les données sont stockées dans PostgreSQL, contrôlées à chaque passage, et exposées aux autres projets par une vue indexée par ISIN.

## Règles de collaboration

- **Aucune opération Git en écriture sans demande explicite du responsable du projet.** Ne pas exécuter `git add`, `git commit`, `git push`, `git tag`, `git reset` ni aucune commande qui modifie l'index, l'historique ou un dépôt distant. Les commandes en lecture (`git status`, `git diff`, `git log`) restent autorisées.
- Les modifications restent dans le répertoire de travail : le responsable les relit et décide lui-même de les indexer et de les committer.

## Ce que le programme fait

- Télécharge les prix quotidiens (ouverture, haut, bas, clôture, clôture ajustée, volume) et les opérations sur titres (dividendes, divisions, regroupements).
- Télécharge 11 séries de la BCE (devises, courbe des taux, €STR).
- Écrit dans PostgreSQL avec `UPSERT` : **relancer ne crée aucun doublon**, une valeur corrigée remplace l'ancienne.
- Reprend depuis la dernière date moins 5 jours ; le premier passage couvre 5 ans.
- Contrôle la qualité (actif sans données, retard, historique court, variation > 30 %, prix figé) **sans corriger**.
- Écrit une ligne de journal et une section de bilan à chaque passage.

## Installation

Prérequis : Python 3.11+, PostgreSQL 14+ (ou Docker).

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows
# source .venv/bin/activate       # macOS / Linux
pip install -e .
cp .env.example .env               # puis renseigner DATABASE_URL
```

### PostgreSQL avec Docker

```bash
docker run -d --name boursia-pg \
  -e POSTGRES_PASSWORD=boursia -e POSTGRES_USER=postgres -e POSTGRES_DB=boursia \
  -p 127.0.0.1:5433:5432 \
  -v boursia_pgdata:/var/lib/postgresql \
  postgres:18
```

Note : l'image PostgreSQL 18 attend le volume sur `/var/lib/postgresql` (et non `/var/lib/postgresql/data`).

Le schéma est créé automatiquement au premier passage ; il est aussi dans `sql/001_schema.sql`.

## Utilisation

```bash
python -m marche --verifier     # configuration, base, yfinance, BCE
python -m marche --complet      # premier passage : 5 ans
python -m marche                # passage incrémental
python -m marche --only qualite,rapport
python -m marche --dry-run      # aucune écriture
python -m marche --limit 10     # développement
```

| Option | Effet |
|---|---|
| `--complet` | 5 ans d'historique pour tous les instruments |
| `--only prix,bce,qualite,rapport` | limite les étapes |
| `--dry-run` | lit et contrôle, n'écrit ni base ni rapport |
| `--limit N` | limite le nombre d'instruments |
| `--verifier` | test de configuration et des sources |

Sortie : code 0 si tout est collecté, 1 si un actif ou une série est vide, 2 si la configuration ou la connexion échoue.

## Résultats du premier passage (29/11/2026)

- **131/131 instruments** avec données, **164 768 prix**, **636 opérations** sur titres.
- **11/11 séries BCE**, **14 061 valeurs** (devises, courbe des taux, €STR).
- **58 anomalies** : 55 variations > 30 %, 2 historiques courts, 1 prix figé. Aucune donnée manquante, aucune cotation en retard.
- **5 causes documentées** : Atos (erreur de source), Abivax et Vivendi (événements réels), Exosens et SBF 120 (historiques courts).
- **Passages incrémentaux (2 et 3)** : 649 prix reçus à chaque fois, **0 nouveau**, 164 768 lignes inchangées — l'idempotence est vérifiée.
- **Contrôle indépendant Euronext** : SBF 120 à 6 167,33 et Stellantis à 3,58 €, écart 0,00 % avec Yahoo (voir `docs/controle_sources.md`).

Les historiques les plus courts : SBF 120 (1 jour), Exosens (634), Pluxee (722), Unibail-Rodamco-Westfield (927), S&P 500 et Nasdaq (1 254, jours fériés américains), EURO STOXX 50 (1 256).

Exemple de conversion : TotalEnergies clôture 78,56 € le 27/11/2026, soit **86,08 USD** avec le taux BCE 1,0957.

Le détail de chaque passage est dans `docs/bilan_marche.md` ; l'historique des passages est dans `journal/journal_marche.csv`.

## Structure

```
marche/            package : config, db, collecte, qualite, rapport, cli, sources/
config/            actifs.yaml (142 actifs), composition Euronext, anomalies connues
sql/               schéma PostgreSQL et vue prix_commun
tests/             21 tests, sans réseau
tools/             résolution ISIN, génération de config, vérification, 2e source
docs/              sources, bilan, décisions (ADR), journal IA
journal/           journal_marche.csv
```

## Modèle de données

| Table | Clé | Contenu |
|---|---|---|
| `actifs` | `code` | référentiel : ISIN, nom, type, place, devise, source |
| `prix` | `(code, date)` | OHLC, clôture ajustée, volume, source |
| `operations` | `(code, date, type)` | dividendes, divisions, regroupements |
| `series_bce` | `(code, date)` | devises, courbe des taux, €STR |
| `prix_commun` (vue) | `isin, date` | contrat exposé à la plateforme |

## Qualité

Cinq règles, toutes en lecture seule :

1. actif sans données ;
2. cotation en retard (> 3 jours) ;
3. historique court (< 50 % de la médiane) ;
4. variation > 30 % sur la clôture ajustée ;
5. prix figé (clôture identique + volume nul sur 3 jours).

Les causes connues sont dans `config/anomalies_connues.yaml`. Le reste est « à instruire ».

## Tests

```bash
python -m pytest
```

Les tests de collecte, d'ajustement, de qualité et de parsing BCE ne touchent pas au réseau. Les tests d'idempotence utilisent une base `boursia_test` créée automatiquement ; ils sont ignorés si PostgreSQL est injoignable.

## Sources et limites

Voir `docs/sources.md`. En bref :

- **yfinance** est non officielle, réservée à un usage personnel et de recherche ; les cours gratuits peuvent être différés et la source peut casser. Le projet gère les lots, les pauses et les reprises.
- **BCE** est officielle et sans clé.
- **Euronext** fournit la composition officielle ; la page rendue a été utilisée (l'endpoint JSON est chiffré), composition du **27/11/2026**.
- `^SBF120` ne renvoie qu'un seul jour chez Yahoo : anomalie connue, non corrigée.
- La source de secours (Twelve Data) nécessite une clé gratuite dans `.env` ; voir `tools/comparer_sources.py`. Un contrôle indépendant Euronext a déjà confirmé le SBF 120 et Stellantis (`docs/controle_sources.md`).

## Décisions

- `docs/decisions/ADR-001-collecte.md` : PostgreSQL Docker, pilote `pg8000`, schéma `code` + vue `ISIN`, horizon 5 ans, pas d'agent superviseur en vague 1.
- `BACKLOG.md` : tickets, état, décisions ouvertes.
- `config/anomalies_connues.yaml` : causes documentées.

## Limites connues

- L'API `GET /cours/{isin}` et les outils MCP ne sont pas encore branchés : la vue `prix_commun` est prête, l'API est prévue en vague 2 avec APP.
- L'agent superviseur est exclu du cadrage ; la fiche projet le déclare obligatoire. Décision à rouvrir (M-22).
- Les ISIN des ETF ne sont pas dans Yahoo ; ils seront complétés par RÉF.
- La base locale est un conteneur : les données ne sont pas sauvegardées en dehors du volume Docker.
