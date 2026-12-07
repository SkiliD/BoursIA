# AGENTS.md — Projet MARCHÉ (BoursIA)

Spécifications lues par l'IA de génération de code. En cas de contradiction, le cadrage (`cadrage_boursia.html`) et la fiche projet (`BoursIA/projet-marche.html`) font foi sur le besoin.

## 1. Besoin et périmètre

MARCHÉ est le socle de données de BoursIA : collecter les prix de marché, les contrôler et les exposer par ISIN.

- 120 actions du SBF 120, 6 indices et 5 ETF (yfinance) ; 4 taux de change et 7 séries de taux BCE.
- OHLC, clôture ajustée et volume ; dividendes, divisions et regroupements.
- PostgreSQL, idempotence (aucun doublon au second passage), reprise incrémentale.
- 5 règles de qualité en lecture seule (on signale, on ne corrige pas) ; 1 ligne de journal et 1 section de bilan par passage.

Hors périmètre sans demande explicite : cryptoactifs, API `GET /cours/{isin}` et outils MCP (vague 2), interface web, prévision, valorisation, risque, portefeuille, agent superviseur (M-22).

## 2. Arborescence

```
src/marche/  cli, config, db, collecte, qualite, rapport, ajustements, isin, sources/{base,yfinance_source,bce_source,fake}
data/        exports manuels ; les données collectées vivent dans PostgreSQL
config/   actifs.yaml (142 actifs), composition Euronext, anomalies_connues.yaml
sql/      001_schema.sql (4 tables + vue prix_commun), 002_series_bce_fk.sql (clé étrangère)
tests/    37 tests, dont 13 avec la base boursia_test (ignorés sans PostgreSQL)
tools/    résolution ISIN, génération de config, vérification des codes, 2e source
docs/     sources.md, bilan_marche.md, controle_sources.md, code.md, journal_ia.md, decisions/
journal/  journal_marche.csv
```

## 3. Contrats à ne pas casser

### Configuration (`config/actifs.yaml`)

- 142 actifs = 120 actions + 6 indices + 5 ETF + 4 devises + 7 taux ; aucun code ni ISIN en double.
- Une action a un ISIN de 12 caractères ; `place` ∈ `{XPAR, XAMS, XBRU, XLIS, XNYS, XNAS, XETR, XMIL}`.
- Fichier généré par `tools/generer_config.py` : le régénérer plutôt que l'éditer ; toute correction manuelle (Stellantis `STLAP.PA`) se documente.
- Réglages dans `parametres` uniquement : 1 825 jours, reprise 5 jours, lots 45, pause 0,5 s, seuil 30 %, retard 3 jours, historique court 1 460 jours, prix figé 3 jours.

### Base (`sql/001_schema.sql`)

| Table | Clé | Rôle |
|---|---|---|
| `actifs` | `code` | référentiel (ISIN, nom, type, place, devise, source, a_verifier) |
| `prix` | `(code, date)` | OHLC, clôture ajustée, volume, source, collecte_le |
| `operations` | `(code, date, type)` | dividende, division, regroupement |
| `series_bce` | `(code, date)` | devises, courbe des taux, €STR |

- Toute écriture passe par `ON CONFLICT … DO UPDATE` : jamais d'`INSERT` nu ni de `DELETE` de masse.
- Vue `prix_commun` exposée à la plateforme (`isin, date, ouverture, haut, bas, cloture, cloture_ajustee, volume, source`) : ne pas renommer ses colonnes ni les tables.
- Évolution de schéma : nouveau fichier `sql/002_…sql` + ADR ; ne pas réécrire `001_schema.sql`.
- Tout script `sql/00X` doit être rejouable (`IF NOT EXISTS`, `DROP … IF EXISTS` avant `ADD`, etc.) : `initialiser_schema` les applique dans l'ordre à chaque création de base et à chaque fixture de test.

### Sources

`src/marche/sources/base.py` définit `SourcePrix.telecharger(codes, debut, fin)` et `SourceSeries.telecharger(code, debut, fin)`. Ajouter une source consiste à implémenter ces Protocols, sans toucher `collecte.py` (`fake.py` fait de même pour les tests).

### CLI

`python -m marche` avec `--complet`, `--only prix,bce,qualite,rapport`, `--dry-run`, `--limit N`, `--verifier`, `--config`. Codes de sortie : 0 tout collecté, 1 actif ou série vide (ou base injoignable), 2 configuration, étape ou `DATABASE_URL` invalide. Ne pas les changer.

## 4. Règles de données

- Ne jamais inventer une valeur manquante : une série absente reste absente et se documente (`^SBF120`, un seul jour chez Yahoo).
- Le contrôle qualité ne corrige rien. Une cause se classe dans `config/anomalies_connues.yaml` : clé datée `"CODE|AAAA-MM-JJ"` pour un événement, clé simple `"CODE"` pour un historique court, avec `cause` et `classement` (`événement réel`, `erreur de source`, `historique court`, `cours confirmé`, `à instruire`).
- Idempotence obligatoire (`tests/test_idempotence.py`) ; reprise à `max(date) - reprise_jours`.
- Performance calculée sur `cloture_ajustee`, jamais sur `cloture`.
- Secrets uniquement dans `.env` : `DATABASE_URL`, `TWELVE_DATA_API_KEY`, `ALPHA_VANTAGE_API_KEY`. Rien dans le code, les tests, les docs ni les rapports.

## 5. Code et performance

- Python ≥ 3.11, code et messages en français, `from __future__ import annotations`, type hints, dataclasses.
- Dépendances : `yfinance`, `pandas`, `pg8000`, `PyYAML`, `python-dotenv`, `requests`, `pytest`. Aucune autre sans nécessité démontrée.
- `pg8000`, pas `psycopg` : la DLL de `psycopg` est bloquée par la stratégie Windows (voir `docs/journal_ia.md`).
- SQL : paramètres `%s` ; f-string admise seulement pour des placeholders ou une table validée par liste blanche (`db.compter`).
- Écritures par requêtes multi-lignes de 500 valeurs, jamais `executemany`. Lecture Yahoo par colonnes (`to_numpy`), jamais `iterrows`. BCE en parallèle, 6 fils.
- Performance mesurée le 30/11/2026 : passage complet 37,4 s contre 421,6 s au premier passage ; SQL 0,08 ms/ligne contre 3,9 ms (×48) ; normalisation 0,19 s contre 3,59 s sur 57 600 lignes (×19) ; BCE 0,2 s contre 14,4 s (×72). Mesurer avant et après, ne rien régler à l'aveugle.
- Erreurs : `ErreurConfig` pour la configuration (code 2) ; une erreur réseau ou une source vide s'accumule dans `resultat.erreurs` / `resultat.vides` sans interrompre le passage.
- Tests sans réseau sauf collecte réelle ; fixtures `config`, `url_test`, `conn` dans `tests/conftest.py`, base `boursia_test` créée puis vidée (`TRUNCATE`) entre les tests.
- Toute modification de `src/marche/`, `tools/` ou `tests/` met à jour `docs/code.md` (section, date, journal) ; `tests/test_documentation.py` échoue sinon.

## 6. Commandes et base

```bash
python -m venv .venv && .venv/Scripts/activate     # Windows
pip install -e ".[dev]"
cp .env.example .env                               # renseigner DATABASE_URL
python -m pytest                                   # 37 tests
python -m marche --complet                         # premier passage : 5 ans
python -m marche --verifier                        # config, base, yfinance, BCE, sans écriture
python -m marche                                   # passage incrémental
python -m marche --only qualite,rapport            # recalculer sans retélécharger
python -m marche --dry-run --limit 10              # développement, aucune écriture
```

Base locale, une seule à la fois, désignée par `DATABASE_URL` :

- **Natif (recommandé)** : PostgreSQL 19 (14 minimum), port 5432, rôle `boursia` avec droit `CREATEDB`, base `boursia`, binaires dans `C:\Program Files\PostgreSQL\19\bin`.
- **Docker** : image `postgres:18`, port 5433, volume `boursia_pgdata` sur `/var/lib/postgresql`, compte `postgres`.

`.env.example` pointe sur le natif ; la variante Docker y est en commentaire.

## 7. Les 9 étapes

1. Arborescence, venv, `pytest`, README, `AGENTS.md`, `BACKLOG.md` : pytest sans erreur, mot de passe uniquement dans `.env`.
2. `docs/sources.md` : sources, conditions et limites.
3. `config/actifs.yaml` : 142 actifs, ISIN et codes vérifiés.
4. `sql/001_schema.sql` : 4 tables avec clés primaires ; `sql/002_series_bce_fk.sql` ajoute la clé étrangère de `series_bce`.
5. `src/marche/collecte.py` : historique par actif, second passage en mises à jour seules.
6. `src/marche/sources/bce_source.py` : 11 séries BCE en base.
7. `src/marche/qualite.py` : anomalies listées, au moins trois expliquées.
8. `journal/journal_marche.csv` et `docs/bilan_marche.md` : une trace par passage.
9. `tools/comparer_sources.py` : chaque cas douteux confirmé ou infirmé par une 2e source.

## 8. Interdits

- Aucune opération Git en écriture (`add`, `commit`, `push`, `tag`, `reset`) sans demande explicite ; lecture (`status`, `diff`, `log`) autorisée.
- Ne pas modifier le cadrage ni les fiches pour faire coïncider le code : signaler l'écart (`BACKLOG.md`, ADR).
- Ne pas corriger une anomalie, combler un trou, fabriquer un ISIN ni écrire de recommandation d'investissement.
- Ne pas créer de compte ou de clé à la place de l'équipe, ni de valeur par défaut silencieuse dans `.env`.

## 9. Où écrire quoi

ADR : `docs/decisions/ADR-00X-….md`. Cause d'anomalie : `config/anomalies_connues.yaml`. Erreur ou correction de l'IA : `docs/journal_ia.md`. Explication du code : `docs/code.md`. Ticket ou décision ouverte : `BACKLOG.md`. Sources : `docs/sources.md`. Résultats : `journal/journal_marche.csv` et `docs/bilan_marche.md` (générés).

## 10. État au 07/12/2026

Les neuf étapes sont faites. Dernier passage complet : 131/131 instruments, 164 784 prix, 637 opérations, 11/11 séries BCE, 14 051 valeurs, 60 anomalies, 59 classées et 1 encore à instruire. Les passages incrémentaux reçoivent 599 prix et n'ajoutent aucune ligne. Passage complet en 37,4 s contre 421,6 s au premier passage. Base native PostgreSQL 19 sur 5432, Docker en variante ; 37 tests passent avec la base accessible, dont 13 avec PostgreSQL.

Restent ouverts : API et MCP (vague 2), agent superviseur (M-22), clé Twelve Data, ISIN des ETF, hébergement de la base pour l'intégration.
