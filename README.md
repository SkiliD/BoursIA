# BoursIA — projet MARCHÉ

Collecte et contrôle des données de marché de la plateforme BoursIA : les **120 actions du SBF 120**, **6 indices**, **5 ETF**, **4 taux de change** et **7 séries de taux** de la Banque centrale européenne. Les données sont stockées dans PostgreSQL, contrôlées à chaque passage, et exposées aux autres projets de la plateforme par une vue indexée par ISIN.

C'est la brique de données dont dépendent VALO, PRÉV, RISQUE et PTF : sans prix fiables, aucune valorisation, prévision ni mesure de risque n'est possible.

| | |
|---|---|
| Actifs référencés | **142** (120 actions + 6 indices + 5 ETF + 4 devises + 7 taux) |
| Historique | 5 ans au premier passage, puis incrémental |
| Base | PostgreSQL, écriture en `UPSERT` — relancer ne crée aucun doublon |
| Qualité | 5 règles, en lecture seule : on signale, on ne corrige pas |
| Trace | 1 ligne de journal + 1 section de bilan à chaque passage |
| Tests | 21 tests, sans réseau |

## Règles de collaboration

- **Aucune opération Git en écriture sans demande explicite du responsable du projet.** Ne pas exécuter `git add`, `git commit`, `git push`, `git tag`, `git reset` ni aucune commande qui modifie l'index, l'historique ou un dépôt distant. Les commandes en lecture (`git status`, `git diff`, `git log`) restent autorisées.
- Les modifications restent dans le répertoire de travail : le responsable les relit et décide lui-même de les indexer et de les committer.

## Installation

Prérequis : **Python 3.11 ou plus récent** (développé avec 3.15) et **PostgreSQL 14+**, en local ou avec Docker.

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows
# source .venv/bin/activate       # macOS / Linux
pip install -e ".[dev]"
cp .env.example .env               # puis renseigner DATABASE_URL
```

### PostgreSQL en local (sans Docker)

L'installation native ne dépend pas de Docker : le serveur tourne comme service Windows, les données vivent dans son répertoire `data` et se sauvegardent par `pg_dump`. `pg8000` étant un pilote pur Python, aucun client supplémentaire n'est requis pour le projet.

1. **Installer le serveur** — installateur EDB depuis [postgresql.org/download/windows](https://www.postgresql.org/download/windows/) (garder le port **5432**, mémoriser le mot de passe de `postgres`), ou `winget search postgresql` puis `winget install PostgreSQL.PostgreSQL.18`. L'installateur enregistre le service `postgresql-x64-18`, démarré automatiquement, et installe `psql`, `pg_dump` et `pg_restore` dans `C:\Program Files\PostgreSQL\18\bin\`.

2. **Créer un rôle et la base** — le droit `CREATEDB` est nécessaire : les tests créent eux-mêmes la base `boursia_test` (sans ce droit, ils sont ignorés).

```bash
PSQL="/c/Program Files/PostgreSQL/18/bin/psql.exe"      # Git Bash
"$PSQL" -U postgres -h 127.0.0.1 -p 5432 -c "CREATE ROLE boursia LOGIN PASSWORD '…' CREATEDB;"
"$PSQL" -U postgres -h 127.0.0.1 -p 5432 -c "CREATE DATABASE boursia OWNER boursia;"
```

3. **Renseigner `.env`** — en local, le port par défaut est 5432. Les paramètres d'URL (`?sslmode=require`, …) sont ignorés par `marche/db.py` : inutiles sur la boucle locale.

```
DATABASE_URL=postgresql://boursia:motdepasse@127.0.0.1:5432/boursia
```

4. **Créer le schéma** — automatiquement au premier passage, ou à la main :

```bash
"$PSQL" -U boursia -h 127.0.0.1 -p 5432 -d boursia -f sql/001_schema.sql
```

**Reprendre les données d'un conteneur existant** (facultatif, au lieu de relancer `--complet`) :

```bash
docker exec boursia-pg pg_dump -U postgres -d boursia -Fc -f /tmp/boursia.dump
docker cp boursia-pg:/tmp/boursia.dump ./boursia.dump
"/c/Program Files/PostgreSQL/18/bin/pg_restore.exe" -U boursia -h 127.0.0.1 -p 5432 -d boursia --no-owner boursia.dump
rm boursia.dump
```

`--no-owner` évite d'exiger le rôle `postgres` ; le dump contient les tables, les index et la vue `prix_commun`. Contrôle : `SELECT count(*) FROM prix;` doit rendre le même total qu'avant la migration.

**Sauvegarde** — le gain principal par rapport au volume Docker :

```bash
"/c/Program Files/PostgreSQL/18/bin/pg_dump.exe" -U boursia -h 127.0.0.1 -p 5432 -d boursia -Fc -f "sauvegardes/boursia_$(date +%F).dump"
```

### PostgreSQL avec Docker

Le conteneur publie le port **5433** pour cohabiter avec une installation native sur 5432 ; adaptez `DATABASE_URL` en conséquence. Une seule base à la fois : c'est `DATABASE_URL` qui décide laquelle le projet utilise.

```bash
docker run -d --name boursia-pg \
  -e POSTGRES_PASSWORD=boursia -e POSTGRES_USER=postgres -e POSTGRES_DB=boursia \
  -p 127.0.0.1:5433:5432 \
  -v boursia_pgdata:/var/lib/postgresql \
  postgres:18
```

Le mot de passe ne vit que dans `.env`, exclu de Git. L'image PostgreSQL 18 attend le volume sur `/var/lib/postgresql` (et non `/var/lib/postgresql/data`).

Dans les deux cas, le schéma est créé automatiquement au premier passage ; il est aussi dans `sql/001_schema.sql`.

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
| `--config CHEMIN` | autre YAML d'actifs (défaut : `config/actifs.yaml`) |

Codes de sortie : **0** tout est collecté, **1** un actif ou une série est sans données (ou la base est injoignable), **2** la configuration ou `DATABASE_URL` est invalide.

## Fonctionnement

1. **Fenêtre de collecte.** Premier passage : `aujourd'hui - 1 825 jours`. Ensuite : `max(date) en base - 5 jours`, pour absorber les corrections de la source.
2. **Prix.** yfinance, par lots de 45 avec une pause de 0,5 s et 3 tentatives ; OHLC, clôture ajustée, volume, dividendes, divisions et regroupements.
3. **BCE.** 11 séries en CSV (`TIME_PERIOD` / `OBS_VALUE`), devises, courbe des taux 3 mois → 30 ans, €STR.
4. **Écriture.** `INSERT … ON CONFLICT (code, date) DO UPDATE` : une valeur corrigée remplace l'ancienne, un second passage n'ajoute aucune ligne.
5. **Qualité.** Cinq règles appliquées après la collecte, sans jamais modifier les données.
6. **Rapport.** Une ligne dans `journal/journal_marche.csv`, une section en haut de `docs/bilan_marche.md`.

## Modèle de données

| Table | Clé | Contenu |
|---|---|---|
| `actifs` | `code` | référentiel : ISIN, nom, type, place, devise, source, `a_verifier` |
| `prix` | `(code, date)` | ouverture, haut, bas, clôture, clôture ajustée, volume, source |
| `operations` | `(code, date, type)` | dividendes, divisions, regroupements |
| `series_bce` | `(code, date)` | devises, courbe des taux, €STR |
| `prix_commun` (vue) | `isin, date` | contrat exposé à la plateforme |

`code` est le code de collecte (ticker Yahoo, clé BCE) ; la vue `prix_commun` traduit en ISIN, l'identifiant utilisé par les autres projets.

Exemple : convertir le cours de TotalEnergies en dollars avec le taux BCE du jour.

```sql
SELECT p.date, p.cloture, p.cloture * b.valeur AS cours_usd
FROM prix p
JOIN series_bce b ON b.date = p.date AND b.code = 'EXR/D.USD.EUR.SP00.A'
WHERE p.code = 'TTE.PA'
ORDER BY p.date DESC
LIMIT 10;
```

Couverture par actif, utile après un passage :

```sql
SELECT code, count(*), min(date), max(date)
FROM prix GROUP BY code ORDER BY count(*);
```

## Contrôle qualité

Cinq règles, toutes en lecture seule :

1. **actif sans données** — aucune ligne sur la fenêtre demandée ;
2. **cotation en retard** — dernière cotation de plus de 3 jours avant le marché ;
3. **historique court** — moins de 50 % de la médiane des jours de cotation ;
4. **variation forte** — plus de 30 % d'un jour sur l'autre, sur la clôture ajustée ;
5. **prix figé** — clôture identique et volume nul sur 3 jours.

Les causes connues sont documentées dans `config/anomalies_connues.yaml` (clé datée `CODE|AAAA-MM-JJ` pour un événement précis, clé simple pour un historique structurellement court). Le reste est classé « à instruire ». Une anomalie n'est jamais corrigée automatiquement : elle est signalée, puis expliquée.

## Résultats vérifiés (29/11/2026)

| Passage | Mode | Prix reçus | Nouveaux | Opérations | Séries BCE | Anomalies |
|---|---|---:|---:|---:|---:|---:|
| 15:50 | complet | 164 768 | 164 768 | 636 | 11/11 | 58 |
| 15:58 | incrémental | 649 | **0** | 1 | 11/11 | 58 |
| 16:02 | incrémental | 649 | **0** | 1 | 11/11 | 58 |

- **131/131 instruments** de prix avec données, **11/11 séries BCE**, 14 061 valeurs.
- **58 anomalies** : 55 variations > 30 %, 2 historiques courts, 1 prix figé ; aucune donnée manquante, aucune cotation en retard.
- **5 causes documentées** : Atos (erreur de source), Abivax et Vivendi (événements réels), Exosens et SBF 120 (historiques courts).
- **Idempotence** : les passages 2 et 3 reçoivent les mêmes 649 lignes et laissent les 164 768 lignes inchangées.
- **Contrôle indépendant Euronext** : SBF 120 à 6 167,33 et Stellantis à 3,58 €, écart 0,00 % avec Yahoo (voir `docs/controle_sources.md`).

Les historiques les plus courts : SBF 120 (1 jour), Exosens (634), Pluxee (722), Unibail-Rodamco-Westfield (927), S&P 500 et Nasdaq (1 254, jours fériés américains), EURO STOXX 50 (1 256).

Exemple de conversion : TotalEnergies clôture 78,56 € le 27/11/2026, soit **86,08 USD** avec le taux BCE 1,0957.

## Structure

```
marche/            package : cli, config, db, collecte, qualite, rapport, ajustements, isin, sources/
config/            actifs.yaml (142 actifs), composition Euronext, anomalies connues
sql/               schéma PostgreSQL et vue prix_commun
tests/             21 tests, sans réseau
tools/             résolution ISIN, génération de config, vérification, 2e source
docs/              sources, bilan, contrôle des sources, journal IA, décisions (ADR)
journal/           journal_marche.csv
AGENTS.md          spécifications du projet pour l'IA (importé par CLAUDE.md)
BACKLOG.md         tickets, état, décisions ouvertes
```

## Tests

```bash
python -m pytest
```

Les tests de collecte, d'ajustement, de qualité et de parsing BCE ne touchent pas au réseau. Les tests d'idempotence utilisent une base `boursia_test` créée automatiquement ; ils sont ignorés si PostgreSQL est injoignable.

## Sources et limites

Voir `docs/sources.md`. En bref :

- **yfinance** est non officielle, réservée à un usage personnel et de recherche ; les cours gratuits peuvent être différés et la source peut casser. Le projet gère les lots, les pauses et les reprises, et force `auto_adjust=False` pour conserver la clôture brute et la clôture ajustée.
- **BCE** est officielle, sans clé, en CSV.
- **Euronext** fournit la composition officielle ; la page rendue a été utilisée (l'endpoint JSON est chiffré), composition du **27/11/2026** archivée dans `config/`.
- `^SBF120` ne renvoie qu'un seul jour chez Yahoo : anomalie connue, non corrigée.
- La source de secours **Twelve Data** nécessite une clé gratuite dans `.env` (voir `tools/comparer_sources.py`) ; sans clé, le script s'arrête avec un message explicite et n'invente aucun résultat. Un contrôle indépendant Euronext a déjà confirmé le SBF 120 et Stellantis.

## Décisions

- `AGENTS.md` : besoin, contrats de données, conventions et critères de réussite, pour l'IA comme pour un nouveau développeur.
- `docs/decisions/ADR-001-collecte.md` : PostgreSQL Docker, pilote `pg8000`, schéma `code` + vue ISIN, horizon 5 ans, pas d'agent superviseur en vague 1.
- `BACKLOG.md` : tickets, état et décisions ouvertes.
- `docs/journal_ia.md` : prompts, erreurs de l'IA et corrections.
- `config/anomalies_connues.yaml` : causes documentées des anomalies.

## Limites connues

- L'API `GET /cours/{isin}` et les outils MCP ne sont pas encore branchés : la vue `prix_commun` est prête, l'API est prévue en vague 2 avec APP.
- L'agent superviseur est exclu du cadrage alors que la fiche projet le déclare obligatoire : décision à rouvrir (M-22).
- Les ISIN des ETF ne sont pas fournis par Yahoo ; ils seront complétés par RÉF.
- La base est locale par défaut : un conteneur Docker (données dans le seul volume), ou une installation native (section « PostgreSQL en local ») sans sauvegarde planifiée. Dans les deux cas, la collecte doit être rejouée (ou la base migrée) à l'intégration.
- L'horizon est de 5 ans ; PTF aura besoin de 10 ans pour les compositions historiques (paramètre déjà prévu).
