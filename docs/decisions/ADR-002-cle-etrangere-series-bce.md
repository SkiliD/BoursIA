# ADR-002 — Clé étrangère de `series_bce` vers `actifs`

**Date** : 07/12/2026 · **Statut** : acceptée.

## Contexte

`sql/001_schema.sql` déclare une clé étrangère vers `actifs` sur `prix` et `operations`, mais pas sur
`series_bce`. La grille de la séance 3 demande explicitement que les trois tables de données
pointent vers le référentiel. La base contient 14 051 valeurs BCE réparties sur 11 codes, et ces
11 codes sont déjà dans `actifs` (types `devise` et `taux`) : la contrainte est donc satisfiable
sans nettoyage préalable.

## Décision

Ajouter une contrainte `series_bce_code_fkey` (`FOREIGN KEY (code) REFERENCES actifs (code)`) dans un
nouveau fichier `sql/002_series_bce_fk.sql`, sans modifier `001_schema.sql`. Le script est rejouable :
il supprime la contrainte si elle existe avant de la recréer.

## Alternatives écartées

- **Modifier `001_schema.sql`** : interdit après livraison, et les bases déjà créées ne seraient pas
  corrigées.
- **`ON DELETE CASCADE`** : une suppression d'actif ne doit pas effacer l'historique des taux.
- **Laisser la table sans clé étrangère** : une série BCE hors référentiel passerait sans erreur,
  et la grille de la séance resterait incomplète.

## Conséquences

- Toute valeur de `series_bce` doit correspondre à un actif déclaré. `cli.main` exécute
  `db.upsert_actifs` avant `collecter_bce`, donc un passage normal n'est pas bloqué.
- Une série absente de `config/actifs.yaml` sera refusée par la base au lieu d'être stockée.
- Les bases existantes doivent exécuter `sql/002_series_bce_fk.sql` une fois ; `initialiser_schema`
  applique désormais `001` puis `002` à toute base neuve.
- Vérification : la requête `pg_constraint` de la séance 3 doit afficher
  `series_bce | FOREIGN KEY (code) REFERENCES actifs(code)`.
