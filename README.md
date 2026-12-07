# BoursIA — projet MARCHÉ

MARCHÉ rassemble les données de marché de la plateforme BoursIA. Le programme télécharge les cours
de 120 actions du SBF 120, de 6 indices et de 5 ETF, ainsi que 4 taux de change et 7 séries de taux
de la BCE. Il les range dans PostgreSQL, vérifie qu'ils n'ont pas l'air faux et laisse une trace de
chaque passage.

Ces données servent aux autres projets de la plateforme : VALO pour la valorisation, PRÉV pour les
prévisions, RISQUE et PTF pour le portefeuille. Sans prix fiables, aucun de ces projets ne peut
fonctionner.

Deux règles guident le code : une valeur manquante n'est jamais inventée, et une anomalie n'est
jamais corrigée automatiquement. On la signale, puis on l'explique.

En chiffres : 142 actifs suivis, 5 ans d'historique au premier passage, environ 165 000 lignes de
prix, 37 tests automatiques.

## Installation

Il faut Python 3.11 ou plus récent, PostgreSQL 14 ou plus récent, une connexion Internet et un
terminal. Le reste s'installe avec le projet. Comptez une demi-heure la première fois, surtout pour
PostgreSQL.

### 1. Installer Python

Téléchargez Python sur [python.org/downloads](https://www.python.org/downloads/) et lancez
l'installateur. Cochez « Add python.exe to PATH » sur la première fenêtre, sinon l'ordinateur ne
trouvera pas Python ensuite, puis cliquez sur « Install Now ».

Vérifiez dans un terminal :

```powershell
python --version
```

La réponse doit ressembler à `Python 3.15.2`. Si Windows ouvre le Microsoft Store à la place,
Python n'est pas installé : reprenez l'installation en cochant bien la case, ou utilisez `py -3` au
lieu de `python` dans les commandes qui suivent.

### 2. Installer PostgreSQL

PostgreSQL est le logiciel qui garde les données. Il tourne en arrière-plan et redémarre avec
l'ordinateur ; il n'y a rien à lancer à la main.

Téléchargez l'installateur Windows sur
[postgresql.org/download/windows](https://www.postgresql.org/download/windows/) et exécutez-le.
Gardez le port 5432 proposé par défaut, choisissez un mot de passe pour le compte `postgres` et
notez-le. Laissez « Stack Builder » décoché à la fin.

Créez maintenant un compte et une base pour le projet. Ouvrez « SQL Shell (psql) » depuis le menu
Démarrer, validez chaque question avec Entrée et saisissez le mot de passe choisi. À l'invite
`postgres=#`, tapez ces deux ordres :

```sql
CREATE ROLE boursia LOGIN PASSWORD 'boursia' CREATEDB;
CREATE DATABASE boursia OWNER boursia;
```

Quittez avec `\q`. Le droit `CREATEDB` sert aux tests, qui créent leur propre base `boursia_test` ;
sans lui, ils sont ignorés.

Les mêmes ordres depuis Git Bash :

```bash
PSQL="/c/Program Files/PostgreSQL/19/bin/psql.exe"
$PSQL -U postgres -h 127.0.0.1 -p 5432 -c "CREATE ROLE boursia LOGIN PASSWORD 'boursia' CREATEDB;"
$PSQL -U postgres -h 127.0.0.1 -p 5432 -c "CREATE DATABASE boursia OWNER boursia;"
```

Le chemin dépend de la version installée : remplacez `19` par la vôtre si nécessaire. Le service
doit tourner. `Get-Service *postgres*` affiche `Running` ; sinon,
`Start-Service postgresql-x64-19`. Si vous préférez Docker, la section « PostgreSQL avec Docker »
plus bas donne la variante, sur le port 5433.

### 3. Installer les bibliothèques du projet

Dans le dossier qui contient ce README, ouvrez un terminal (clic droit dans le dossier, « Ouvrir
dans le Terminal »), puis créez un environnement virtuel. C'est un dossier `.venv` propre au projet,
qui contient ses bibliothèques sans rien changer au reste de l'ordinateur.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

Le début de la ligne affiche `(.venv)` quand l'environnement est actif ; il faut le réactiver à
chaque nouveau terminal. Si PowerShell refuse d'exécuter le script, autorisez-le pour la session :

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Sous Git Bash, l'activation s'écrit `source .venv/Scripts/activate`.

### 4. Renseigner la connexion

Le programme lit la connexion dans un fichier `.env`, qui reste sur l'ordinateur et n'est jamais
publié. Copiez le modèle et ouvrez-le :

```powershell
Copy-Item .env.example .env
notepad .env
```

Vérifiez la ligne `DATABASE_URL` : le modèle contient déjà cette valeur, à adapter si vous avez choisi un autre mot de passe :

```
DATABASE_URL=postgresql://boursia:boursia@127.0.0.1:5432/boursia
```

Elle se lit dans l'ordre : utilisateur `boursia`, mot de passe `boursia`, machine `127.0.0.1` (cet
ordinateur), port `5432`, base `boursia`. Un mot de passe contenant `@`, `:` ou `/` doit être
encodé : `@` devient `%40`, par exemple.

### 5. Charger les données

```powershell
python -m marche --complet
```

Ce premier passage crée le schéma, met à jour le référentiel des 142 actifs, télécharge 5 ans
d'historique et écrit environ 165 000 lignes de prix, plus les 11 séries de la BCE. Comptez une à
deux minutes ; selon la réponse de Yahoo, un passage peut dépasser cinq minutes (37 s à 317 s
mesurés au journal). Le récapitulatif final donne les instruments traités, les séries reçues et le
nombre d'anomalies signalées. Si la base est injoignable, voir « En cas de problème ».

Une fois la base préparée, la commande suivante contrôle la configuration, la base, Yahoo Finance et
la BCE sans rien écrire :

```powershell
python -m marche --verifier
```

Les fois suivantes, `python -m marche` suffit : le programme repart de la dernière date connue,
avec 5 jours de marge pour récupérer les corrections de la source. Un second passage n'ajoute aucun
doublon.

## Utilisation

```powershell
python -m marche --complet      # premier passage : 5 ans, crée le schéma
python -m marche --verifier     # contrôle sans écriture
python -m marche                # mise à jour incrémentale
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
| `--verifier` | contrôle la configuration, la base, Yahoo et la BCE, sans écriture ; la base doit déjà exister |
| `--config CHEMIN` | autre YAML d'actifs (défaut : `config/actifs.yaml`) |

Le programme renvoie aussi un code de sortie, utilisé par les scripts d'automatisation : 0 si tout
est collecté, 1 si un actif ou une série est sans données (ou si la base est injoignable), 2 si la
configuration, une étape ou `DATABASE_URL` est invalide.

## Vérifier les données

Ouvrez « SQL Shell (psql) », connectez-vous comme à l'installation, puis basculez sur la base du
projet et interrogez-la :

```sql
\c boursia
SELECT count(*) FROM prix;
```

Au 30/11/2026, la base contenait 164 769 lignes. Pour voir la couverture par actif :

```sql
SELECT code, count(*), min(date), max(date)
FROM prix GROUP BY code ORDER BY count(*);
```

Un exemple de jointure, le cours de TotalEnergies converti en dollars avec le taux BCE du jour :

```sql
SELECT p.date, p.cloture, p.cloture * b.valeur AS cours_usd
FROM prix p
JOIN series_bce b ON b.date = p.date AND b.code = 'EXR/D.USD.EUR.SP00.A'
WHERE p.code = 'TTE.PA'
ORDER BY p.date DESC
LIMIT 10;
```

## En cas de problème

| Message | Cause probable | Solution |
|---|---|---|
| `DATABASE_URL absente` | `.env` manquant, renommé `.env.txt`, ou commande lancée depuis un autre dossier | refaire l'étape 4, vérifier que le terminal est dans le dossier du projet |
| `Connexion PostgreSQL impossible`, `Base : ÉCHEC` | service arrêté ou mauvais port | `Start-Service postgresql-x64-19`, vérifier 5432 (local) ou 5433 (Docker) |
| `password authentication failed` | mot de passe différent de celui de l'installation, ou caractère spécial non encodé | corriger `.env` ; `@` s'écrit `%40` |
| `relation "prix" does not exist` | mauvaise base sélectionnée ou schéma absent | `\c boursia` dans psql, puis relancer `python -m marche --complet` |
| `python` ouvre le Microsoft Store | Python absent ou hors du PATH | réinstaller en cochant « Add python.exe to PATH », ou utiliser `py -3` |
| `pip` n'est pas reconnu | environnement virtuel non activé | relancer `.\.venv\Scripts\Activate.ps1` |
| `Activate.ps1 cannot be loaded` | PowerShell bloque les scripts par défaut | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| les tests sont ignorés | PostgreSQL injoignable, ou compte `boursia` sans le droit `CREATEDB` | démarrer le service ; sinon `ALTER ROLE boursia CREATEDB;` dans psql, en tant que `postgres` |
| port 5432 déjà utilisé | un autre PostgreSQL tourne | garder une seule installation, ou choisir 5433 et l'indiquer dans `.env` |

## Glossaire

| Terme | Explication |
|---|---|
| actif | ce que l'on suit : action, indice, ETF, devise ou taux |
| action | une part d'entreprise, par exemple TotalEnergies ou LVMH |
| indice | un panier d'actions qui résume un marché, comme le CAC 40 ou le SBF 120 |
| ETF | un fonds qui réplique un indice et se négocie comme une action |
| ISIN | le code d'identité international d'un titre, sur 12 caractères |
| ticker | le raccourci utilisé par la source pour désigner un actif (`TTE.PA`) |
| clôture | le dernier cours de la journée |
| clôture ajustée | le cours corrigé des dividendes et divisions, utile pour comparer des performances |
| volume | le nombre de titres échangés dans la journée |
| dividende | la part de bénéfice versée aux actionnaires |
| division, regroupement | opération qui multiplie ou divise le nombre de titres |
| BCE | Banque centrale européenne, source des taux de change et des taux d'intérêt |
| yfinance | bibliothèque non officielle qui récupère les cours de Yahoo Finance |
| PostgreSQL | le logiciel de base de données qui range les cours |
| table | un tableau de la base (`prix`, `actifs`, `operations`, `series_bce`) |
| vue | un tableau calculé à la demande ; `prix_commun` présente les prix par ISIN |
| UPSERT | mettre à jour la ligne si elle existe, l'ajouter sinon |
| idempotent | relancer l'opération ne crée pas de doublon |
| incrémental | ne traiter que ce qui manque depuis la dernière fois |
| environnement virtuel | le dossier `.venv`, qui isole les bibliothèques du projet |
| `.env` | fichier local qui contient la connexion et les clés, jamais publié |
| dépôt Git | l'historique versionné du projet |

## Fonctionnement

1. Le programme regarde la dernière date en base et ne redemande que les jours manquants, avec
   5 jours de marge. Au premier passage, il prend `aujourd'hui - 1 825 jours`.
2. Il télécharge les prix chez yfinance par lots de 45, avec une pause de 0,5 s et 3 tentatives :
   ouverture, haut, bas, clôture, clôture ajustée, volume, dividendes, divisions et regroupements.
3. Il télécharge les 11 séries de la BCE en CSV (colonnes `TIME_PERIOD` et `OBS_VALUE`) : devises,
   courbe des taux de 3 mois à 30 ans, €STR.
4. Il écrit en base avec `INSERT … ON CONFLICT (code, date) DO UPDATE`. Une valeur corrigée remplace
   l'ancienne, un second passage n'ajoute aucune ligne.
5. Il applique les cinq règles de qualité, sans modifier les données.
6. Il ajoute une ligne dans `journal/journal_marche.csv` et une section en haut de
   `docs/bilan_marche.md`.

## Modèle de données

| Table | Clé | Contenu |
|---|---|---|
| `actifs` | `code` | ISIN, nom, type, place, devise, source, `a_verifier` |
| `prix` | `(code, date)` | ouverture, haut, bas, clôture, clôture ajustée, volume, source |
| `operations` | `(code, date, type)` | dividendes, divisions, regroupements |
| `series_bce` | `(code, date)` | devises, courbe des taux, €STR |
| `prix_commun` (vue) | `isin, date` | contrat exposé à la plateforme |

`code` est le code de collecte (ticker Yahoo, clé BCE). La vue `prix_commun` le traduit en ISIN,
l'identifiant utilisé par les autres projets. Le schéma complet est dans `sql/001_schema.sql`,
complété par `sql/002_series_bce_fk.sql`, et s'applique automatiquement au premier passage.

## Contrôle qualité

Cinq règles, toutes en lecture seule :

1. actif sans données : aucune ligne sur la fenêtre demandée ;
2. cotation en retard : dernière cotation de plus de 3 jours avant le marché ;
3. historique court : moins de 1 460 jours entre la première et la dernière cotation (4 ans) ;
4. variation forte : plus de 30 % d'un jour sur l'autre, sur la clôture ajustée ;
5. prix figé : clôture identique et volume nul sur 3 jours.

Les causes connues sont dans `config/anomalies_connues.yaml`, avec une clé datée
`CODE|AAAA-MM-JJ` pour un événement précis ou une clé simple pour un historique court. Le reste est
classé « à instruire ». Une anomalie n'est jamais corrigée automatiquement.

## Résultats vérifiés (29/11/2026)

| Passage | Mode | Prix reçus | Nouveaux | Opérations | Séries BCE | Anomalies |
|---|---|---:|---:|---:|---:|---:|
| 15:50 | complet | 164 768 | 164 768 | 636 | 11/11 | 58 |
| 15:58 | incrémental | 649 | 0 | 1 | 11/11 | 58 |
| 16:02 | incrémental | 649 | 0 | 1 | 11/11 | 58 |

Au 07/12/2026, 131 instruments de prix sur 131 ont des données et les 11 séries BCE sont
présentes, soit 14 051 valeurs. Les 60 anomalies se répartissent en 55 variations de plus de 30 %,
4 historiques courts et 1 prix figé ; aucune donnée manquante et aucune cotation en retard.

Les causes sont documentées dans `config/anomalies_connues.yaml` : 59 anomalies sont classées, dont
51 événements réels et 4 erreurs de source, et 1 reste à instruire (Inventiva, 10/10/2022). Aucun
prix n'a été modifié. Les passages 2 et 3 ont reçu les mêmes 649 lignes et laissé
les 164 768 lignes inchangées. Un contrôle Euronext indépendant confirme le SBF 120 à 6 167,33 et
Stellantis à 3,58 €, avec un écart de 0,00 % avec Yahoo (voir `docs/controle_sources.md`).

Les historiques les plus courts : SBF 120 (1 jour), Exosens (634), Pluxee (722),
Unibail-Rodamco-Westfield (927), S&P 500 et Nasdaq (1 254, jours fériés américains), EURO STOXX 50
(1 256).

TotalEnergies clôturait 78,56 € le 27/11/2026, soit 86,08 USD au taux BCE de 1,0957.

## PostgreSQL avec Docker

Le conteneur publie le port 5433, pour cohabiter avec une installation locale sur 5432. C'est
`DATABASE_URL` qui désigne la base utilisée.

```bash
docker run -d --name boursia-pg \
  -e POSTGRES_PASSWORD=boursia -e POSTGRES_USER=postgres -e POSTGRES_DB=boursia \
  -p 127.0.0.1:5433:5432 \
  -v boursia_pgdata:/var/lib/postgresql \
  postgres:18
```

Le mot de passe ne vit que dans `.env`, exclu de Git. L'image PostgreSQL 18 attend le volume sur
`/var/lib/postgresql`, et non `/var/lib/postgresql/data`.

Pour reprendre les données d'un conteneur existant au lieu de relancer `--complet` :

```bash
docker exec boursia-pg pg_dump -U postgres -d boursia -Fc -f /tmp/boursia.dump
docker cp boursia-pg:/tmp/boursia.dump ./boursia.dump
"/c/Program Files/PostgreSQL/19/bin/pg_restore.exe" -U boursia -h 127.0.0.1 -p 5432 -d boursia --no-owner boursia.dump
rm boursia.dump
```

`--no-owner` évite d'exiger le compte `postgres`. Le dump contient les tables, les index et la vue
`prix_commun`.

Une sauvegarde de la base locale tient en deux commandes. Le dossier de destination doit exister,
sinon `pg_dump` échoue ; le chemin de `pg_dump.exe` dépend de la version installée.

```bash
mkdir -p sauvegardes
"/c/Program Files/PostgreSQL/19/bin/pg_dump.exe" -U boursia -h 127.0.0.1 -p 5432 -d boursia -Fc -f "sauvegardes/boursia_$(date +%F).dump"
```

## Structure

```
src/marche/        package : cli, config, db, collecte, qualite, rapport, ajustements, isin, sources/
data/              exports manuels ; les données collectées sont dans PostgreSQL
config/            actifs.yaml (142 actifs), composition Euronext, anomalies connues
sql/               schéma PostgreSQL et vue prix_commun
tests/             37 tests, sans réseau
tools/             résolution ISIN, génération de config, vérification, 2e source
docs/              sources, bilan, contrôle des sources, code.md, journal des corrections, décisions
journal/           journal_marche.csv
AGENTS.md          spécifications du projet
BACKLOG.md         tickets, état, décisions ouvertes
```

Le code est expliqué module par module dans `docs/code.md` : rôles, fonctions, invariants et points
fragiles. Ce document est mis à jour à chaque modification, et un test le vérifie.

## Tests

```powershell
python -m pytest
```

Les tests de collecte, d'ajustement, de qualité et de lecture BCE ne touchent pas au réseau. Les
tests d'idempotence utilisent la base `boursia_test`, créée automatiquement ; ils sont ignorés si
PostgreSQL est injoignable ou si le compte n'a pas le droit `CREATEDB`.

## Sources et limites

Le détail est dans `docs/sources.md`. En résumé :

- yfinance est non officielle, réservée à un usage personnel et de recherche. Les cours gratuits
  peuvent être différés et la source peut casser. Le projet gère les lots, les pauses et les
  reprises, et force `auto_adjust=False` pour conserver la clôture brute et la clôture ajustée.
- La BCE est officielle, sans clé, en CSV.
- Euronext fournit la composition officielle ; la page rendue a été utilisée, l'endpoint JSON étant
  chiffré. La composition du 27/11/2026 est archivée dans `config/`.
- `^SBF120` ne renvoie qu'un seul jour chez Yahoo. C'est une anomalie connue, non corrigée.
- La source de secours est Twelve Data ou Alpha Vantage ; chaque clé se met dans `.env` (voir
  `tools/comparer_sources.py`). Sans clé, le script s'arrête avec un message explicite et n'invente
  aucun résultat. Twelve Data gratuit ne garantit pas Euronext Paris ; Alpha Vantage gratuit ne
  remonte que 100 séances en quotidien (repli hebdomadaire) et réserve l'historique quotidien
  complet et les indices au payant. Le détail est dans `docs/sources.md`.

## Limites connues

- L'API `GET /cours/{isin}` et les outils MCP ne sont pas branchés. La vue `prix_commun` est prête,
  l'API est prévue en vague 2 avec APP.
- L'agent superviseur est exclu du cadrage alors que la fiche projet le déclare obligatoire : la
  décision reste à rouvrir (M-22).
- Les ISIN des ETF ne sont pas fournis par Yahoo ; ils seront complétés par RÉF.
- La base est locale : conteneur Docker ou installation native, sans sauvegarde planifiée. La
  collecte doit être rejouée, ou la base migrée, à l'intégration.
- L'horizon est de 5 ans ; PTF aura besoin de 10 ans pour les compositions historiques, paramètre
  déjà prévu.

## Règles de collaboration

Aucune opération Git en écriture (`git add`, `git commit`, `git push`, `git tag`, `git reset`) sans
demande explicite du responsable du projet. Les commandes de lecture (`git status`, `git diff`,
`git log`) restent possibles. Les modifications restent dans le répertoire de travail : le
responsable les relit et décide lui-même de les indexer et de les committer.
