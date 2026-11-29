# ADR-001 — Architecture de la collecte MARCHÉ

**Date** : 29/11/2026 · **Statut** : acceptée pour la vague 1.

## Contexte

MARCHÉ est la brique de données de la plateforme BoursIA. Quatre projets obligatoires (VALO, PRÉV, RISQUE, PTF) en dépendent. Il faut collecter 131 instruments de prix et 11 séries BCE, de façon rejouable, sans doublon, avec un contrôle qualité et une trace de chaque passage.

## Décision

1. **PostgreSQL 18 en conteneur Docker**, exposé sur `127.0.0.1:5433`, données dans un volume nommé. Le guide utilise pgAdmin en local ; le conteneur évite une installation système et reste conforme au contrat PostgreSQL. Une base hébergée (Supabase/Neon) prendra le relais à l'intégration, avec le même schéma.
2. **Pilote `pg8000`** (pur Python) plutôt que `psycopg` : la DLL de `psycopg[binary]` est bloquée par la stratégie de contrôle d'application de la machine. `pg8000` ne dépend d'aucune bibliothèque native.
3. **Schéma indexé par `code`** (ticker yfinance) en interne, avec une **vue `prix_commun` indexée par `isin`** pour respecter le contrat de la plateforme. Choix : éviter une réécriture du guide tout en exposant `GET /cours/{isin}` en vague 2.
4. **Horizon de 5 ans** au premier passage, paramétrable. Le cadrage le fixe ; PTF aura besoin de 10 ans, la valeur se change dans `config/actifs.yaml` sans toucher au code.
5. **Aucune correction automatique** des anomalies. Les causes connues sont documentées dans `config/anomalies_connues.yaml` ; le reste est « à instruire ».
6. **Pas d'agent superviseur en vague 1** : le cadrage l'exclut explicitement. La fiche projet le déclare obligatoire ; la décision est rouverte dans `BACKLOG.md` (M-22). Un agent minimal (bascule de source, tri des anomalies, rapport) est le candidat naturel pour la vague 2.
7. **ETF sans ISIN** : Yahoo ne le fournit pas et l'inventer serait pire que l'absence. L'ISIN des ETF sera complété par RÉF / l'émetteur.

## Alternatives écartées

- **SQLite** : plus simple, mais ne respecte pas le contrat PostgreSQL de la plateforme (types, `timestamptz`, vue, accès concurrent).
- **`psycopg`** : bloqué par la politique DLL de la machine.
- **Un fichier CSV comme base** : pas de clé primaire, pas d'upsert fiable, pas d'intégration.
- **Recalculer la clôture ajustée** : Yahoo la fournit déjà et l'ajuste des divisions. Un recalculmaison ajouterait un risque sans bénéfice ; les fonctions d'ajustement servent de contrôle et de test.

## Conséquences

- Un `UPSERT` sur `(code, date)` garantit l'idempotence ; un second passage ne crée aucun doublon.
- La vue `prix_commun` est le seul point de contact avec les autres projets ; elle peut évoluer sans casser la collecte.
- La base locale est jetable : le volume Docker peut être recréé, la collecte rejoue 5 ans en quelques minutes.
- Le contrôle qualité peut signaler beaucoup d'anomalies sur les petites capitalisations ; c'est attendu, elles sont classées, pas corrigées.
