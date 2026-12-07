# Comprendre le code de MARCHÉ

Ce document explique le code à une personne qui ne programme pas. Il décrit ce que fait chaque
fichier, dans quel ordre le programme travaille et ce qu'il ne faut pas casser. Les mots écrits en
`police fixe` sont des noms qui existent tels quels dans le code : on peut les chercher dans les
fichiers pour retrouver le passage concerné.

## Les mots employés ici

| Mot | Ce qu'il désigne dans ce projet |
|---|---|
| fichier, ou module | un fichier texte qui contient une partie du programme ; son nom finit par `.py` |
| fonction | une action nommée, qui reçoit des informations et rend un résultat |
| paramètre | un réglage, comme la durée d'historique ou la taille des lots |
| base de données | l'armoire où sont rangés les cours, gérée par PostgreSQL |
| table | un tableau de cette armoire, par exemple les prix ou les actifs |
| test | un petit programme qui vérifie qu'une action donne bien le résultat attendu |
| terminal | la fenêtre où l'on tape les commandes |

## Ce que fait le programme

Le programme se lance avec la commande `python -m marche`. Il lit d'abord la liste des 142 actifs
suivis dans `config/actifs.yaml`, puis il regarde dans la base la date du dernier cours déjà rangé.
Il ne redemande donc que les jours manquants, avec 5 jours de marge pour récupérer les corrections
de la source.

Il télécharge ensuite deux familles de données. Les prix viennent de Yahoo Finance, par lots de
45 pour ne pas multiplier les requêtes. Les taux viennent de la Banque centrale européenne, en
fichiers CSV, et les 11 séries se téléchargent en parallèle.

Tout est écrit dans PostgreSQL avec une règle simple : si une ligne existe déjà pour un actif et un
jour, elle est mise à jour ; sinon elle est ajoutée. Un second passage ne crée donc jamais de
doublon. Après l'écriture, cinq contrôles de qualité signalent les données qui paraissent
anormales, sans jamais les corriger. Enfin, le programme ajoute une ligne au journal
`journal/journal_marche.csv` et une section en haut du bilan `docs/bilan_marche.md`.

## Le trajet d'un passage

```
commande python -m marche
  lit la liste des actifs
  regarde la dernière date présente en base
  télécharge les prix, puis les taux BCE
  écrit en base, sans doublon
  applique les cinq contrôles de qualité
  écrit le journal et le bilan
```

## Les fichiers, un par un

### `src/marche/__main__.py`, la porte d'entrée

C'est le fichier appelé quand on tape `python -m marche`. Il ne fait qu'une chose : passer la main à
`main`, qui se trouve dans `cli.py`.

### `src/marche/cli.py`, le chef d'orchestre

Il lit les options tapées dans le terminal, vérifie que la configuration et la connexion sont
utilisables, puis appelle les autres fichiers dans le bon ordre. La fonction `main` est le point de
départ de tout le programme. Elle renvoie un nombre qui indique comment le passage s'est terminé :
0 si tout a été collecté, 1 si un actif ou une série est sans données ou si la base est
injoignable, 2 si la configuration, une étape ou `DATABASE_URL` est invalide. Les options sont
décrites dans le `README.md`.

Une option mérite une précision : `--verifier` contrôle la configuration, la base, Yahoo et la BCE
en lecture seule. Elle ne crée pas le schéma et ne met pas à jour la liste des actifs ; un premier
passage de collecte reste nécessaire pour préparer la base.

### `src/marche/config.py`, la liste des actifs

`charger_config` lit `config/actifs.yaml` et construit la liste des actifs. Elle refuse le fichier
si un code ou un ISIN est en double, si une action n'a pas d'ISIN de 12 caractères valide (clé de
Luhn comprise), si une action n'a pas de place ou si une place de cotation est inconnue. L'erreur
porte le nom `ErreurConfig` et se traduit par le code de sortie 2.

Trois fiches décrivent les données lues. `Parametres` contient les réglages, `Actif` décrit un actif
suivi, `Config` rassemble l'ensemble et permet de retrouver un actif par son code. Un réglage
inconnu dans le fichier YAML est refusé avec son nom : une faute de frappe ne passe plus inaperçue.

### `src/marche/db.py`, le dialogue avec la base

Ce fichier contient tout ce qui parle à PostgreSQL. `analyser_url` découpe l'adresse de connexion
`DATABASE_URL` et conserve `sslmode` ; `connexion` transforme ce mode en contexte TLS accepté par
pg8000, puis ouvre une connexion. `transaction` l'entoure d'un engagement ou d'un retour en arrière.
`initialiser_schema` applique dans l'ordre tous les scripts `sql/*.sql` (le schéma `001`, puis la
clé étrangère `002`), chacun découpé en instructions par `decouper_sql`.

Quatre fonctions écrivent les données, toujours avec la même règle de mise à jour sans doublon :
`upsert_actifs` pour la liste des actifs, `upsert_prix` pour les cours, `upsert_operations` pour les
dividendes et divisions, `upsert_series` pour les taux de la BCE. Les lignes partent par paquets de
500, ce qui est beaucoup plus rapide qu'une ligne à la fois. `upsert_prix` ne réécrit pas une ligne
inchangée et renvoie le nombre de lignes réellement ajoutées, ce qui alimente le compteur
`prix_ecrits`.

Les autres fonctions servent à lire. `dernieres_dates` donne la dernière date connue de chaque
actif, `dernieres_dates_series` fait de même pour les séries BCE, `compter` compte les lignes d'une
table, `statistiques_prix` résume la couverture par actif, `variations_fortes` repère les écarts de
plus de 30 % d'un jour à l'autre, `prix_figes` repère les cours identiques avec un volume nul, et
`couverture_bce` compte les valeurs des séries de taux.

### `src/marche/collecte.py`, le téléchargement

`fenetre` calcule les dates à demander : 5 ans au premier passage, puis la dernière date connue
moins 5 jours. `normaliser` transforme la réponse de Yahoo en lignes rangées dans l'ordre attendu
par la base. Elle ignore les lignes sans clôture et transforme les dividendes et divisions en
opérations.

`collecter_prix` télécharge les prix par lots et retente seul un actif revenu vide. `collecter_bce`
télécharge les 11 séries de taux en parallèle et reprend, comme les prix, à la dernière date connue
moins 5 jours ; seul le premier passage demande 5 ans. Les deux fonctions remplissent une fiche de
résultats, `ResultatPrix` et `ResultatBCE`, qui sert ensuite au journal et au bilan : nombre
d'actifs reçus, lignes reçues, lignes nouvelles, actifs vides et erreurs.

### `src/marche/sources/`, les fournisseurs de données

`base.py` définit le contrat que doit respecter tout fournisseur : `SourcePrix` pour les prix et
`SourceSeries` pour les séries. Grâce à ce contrat, on peut changer de fournisseur sans toucher au
reste du programme.

`yfinance_source.py` parle à Yahoo. `extraire_par_code` sépare la réponse par actif, et
`YFinanceSource` gère les lots, les pauses et les nouvelles tentatives. `bce_source.py` parle à la
Banque centrale européenne : `parse_csv` lit le fichier CSV et `BCESource` gère les tentatives.
`fake.py` fournit de faux fournisseurs pour les tests, `FakeSourcePrix` et `FakeSourceSeries`, ainsi
qu'un constructeur de données d'essai, `dataframe_prices`. C'est ce qui permet de tester le programme
sans Internet.

### `src/marche/qualite.py`, le contrôle

`detecter` applique les cinq règles : actif sans données, cotation en retard de plus de 3 jours,
historique trop court (moins de 1 460 jours entre la première et la dernière cotation), variation de plus de 30 % sur la clôture
ajustée, et prix figé sur 3 jours. Chaque constat devient une `Anomalie`, avec son actif, sa date,
la règle déclenchée et un message lisible.

`charger_causes` lit les explications déjà connues dans `config/anomalies_connues.yaml`. Une cause
peut viser un événement daté précis ou un actif en général. Les variations fortes et les prix figés
n'acceptent qu'une cause datée, pour éviter qu'une explication générale ne masque un vrai incident.

### `src/marche/rapport.py`, la trace écrite

`ajouter_journal` ajoute une ligne au fichier CSV, en créant l'en-tête au premier passage.
`construire_section` rédige le bloc du bilan : compteurs, actifs vides, erreurs, répartition des
anomalies et couverture des séries BCE. `prependre_bilan` place ce bloc juste après le titre du
bilan, sans effacer les passages précédents.

### `src/marche/ajustements.py` et `src/marche/isin.py`, les utilitaires

`ajustements.py` ne sert pas à la collecte : Yahoo fournit déjà la clôture ajustée. Il sert de
contrôle indépendant et de support aux tests, avec `facteur_division` et `ajuster_division` pour les
divisions d'actions, `facteur_dividende` et `ajuster_dividendes` pour les dividendes.

`isin.py` contient `isin_valide`, qui vérifie qu'un code ISIN est bien formé grâce à la clé de
contrôle de Luhn. Ce contrôle est utilisé pour la liste des actifs et par l'outil de résolution des
codes.

## Ce que le programme ne fait jamais

- Il n'invente pas une valeur manquante : un trou reste un trou et se documente.
- Il ne corrige pas une anomalie : il la signale pour qu'une personne l'explique.
- Il ne crée pas de doublon : une seconde exécution met à jour les lignes existantes.
- Il n'écrit pas de mot de passe dans le code : la connexion et les clés restent dans `.env`.
- Il ne change pas les noms des tables ni de la vue `prix_commun` sans prévenir les autres projets.

## Les points faibles connus

- La comparaison avec une seconde source (étape 9) n'a pas encore été exécutée avec une vraie clé
  Alpha Vantage ou Twelve Data ; le script est prêt, mais ce contrôle reste à faire.
- Les erreurs d'échelle de certaines valeurs restent dans la base : elles sont signalées et
  documentées, jamais corrigées automatiquement.

## Les tests

Les tests se lancent avec `python -m pytest`. Ils n'utilisent pas Internet. Ceux qui ont besoin de
la base créent une base d'essai `boursia_test` et la vident entre deux essais ; si PostgreSQL n'est
pas disponible, ils sont simplement ignorés.

| Fichier | Ce qu'il protège |
|---|---|
| `tests/conftest.py` | prépare la configuration et la base d'essai pour les autres tests |
| `tests/test_ajustements.py` | formules de division et de dividende |
| `tests/test_bce.py` | lecture du fichier CSV de la BCE et reprise à la dernière date |
| `tests/test_cli.py` | `--verifier` en lecture seule et refus d'une étape inconnue |
| `tests/test_collecte.py` | fenêtre de collecte et transformation des réponses Yahoo |
| `tests/test_config.py` | 142 actifs, codes et ISIN uniques, places, réglages et refus des réglages inconnus |
| `tests/test_documentation.py` | vérifie que ce document décrit tout le code et sa date |
| `tests/test_idempotence.py` | pas de doublon, valeur corrigée, comptage des nouvelles lignes, `sslmode`, dernières dates |
| `tests/test_marche.py` | les trois contrôles de la séance 3 : 120 actions, réglages, fenêtre de collecte |
| `tests/test_qualite.py` | les cinq familles d'anomalies et le rattachement des causes |

## Les outils rangés à part

| Fichier | Ce qu'il fait |
|---|---|
| `tools/resoudre_tickers.py` | retrouve le code Yahoo de chaque action à partir de son ISIN ; `choisir` retient la bonne place, `resoudre` interroge Yahoo, `main` traite les 120 lignes |
| `tools/generer_config.py` | réécrit `config/actifs.yaml` ; `main` refuse un total différent de 142 |
| `tools/verifier_codes.py` | `main` vérifie par petits lots que chaque actif renvoie des données |
| `tools/comparer_sources.py` | compare Yahoo à Twelve Data ou Alpha Vantage ; `valeur_yahoo`, `valeur_twelve` et `valeur_alpha` font les lectures, `valeur_alpha` bascule en hebdomadaire quand le quotidien gratuit ne couvre pas la date ; `main` choisit la source et écrit le tableau ; sans clé, il s'arrête ; `--complet` demande l'historique Alpha Vantage payant |

## Mettre ce document à jour

Dernière mise à jour : 2026-12-07

Ce document fait partie du projet : il doit être modifié en même temps que le code. Un contrôle
automatique, `tests/test_documentation.py`, échoue si un fichier, une fonction publique, une classe
publique ou un fichier de test n'est pas cité ici, ou si la date ci-dessus manque.

À chaque modification de `src/marche/`, `tools/` ou `tests/` :

1. décrire le nouveau comportement dans la section concernée ;
2. remplacer la date par celle du jour ;
3. ajouter une ligne au journal ci-dessous ;
4. lancer `python -m pytest` pour vérifier que le document est complet.

| Date | Changement |
|---|---|
| 2026-12-07 | Création du document et du test de couverture |
| 2026-12-07 | Réécriture pour un lecteur qui ne programme pas |
| 2026-12-07 | Nettoyage des commentaires et docstrings, sans changement de comportement |
| 2026-12-07 | Correction de l'adresse de la base d'essai dans `tests/conftest.py` |
| 2026-12-07 | Renommage de la variable d'encodage du mot de passe dans `tests/conftest.py`, sans changement de comportement |
| 2026-12-07 | Ajout de `tests/test_marche.py`, les trois contrôles de la séance 3 |
| 2026-12-07 | `initialiser_schema` applique tous les `sql/*.sql` dans l'ordre |
| 2026-12-07 | Lecture du code : branche redondante retirée dans `collecte.py`, commentaires ajoutés aux parties non évidentes |
| 2026-12-07 | Test de la clé étrangère `series_bce_code_fkey` sur la base d'essai |
| 2026-12-07 | Historique court : seuil absolu de 1 460 jours (`historique_court_jours`), ADR-003 et test |
| 2026-12-07 | Paquet déplacé dans `src/marche/` et dossier `data/` ajouté pour la structure attendue |
| 2026-12-07 | Étape 9 : comparaison Twelve Data ou Alpha Vantage, avec limites des offres gratuites |
| 2026-12-07 | Classement de 52 anomalies datées ; 1 cas reste à instruire, sans modification des prix |
| 2026-12-07 | Correction des écarts code/tests/cahier des charges : vérification sans écriture, compteurs, BCE incrémentale, `sslmode`, validation YAML |
