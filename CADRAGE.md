# Cadrage du projet MARCHÉ (BoursIA)

Source : `cadrage_boursia.html`, conservé tel quel. Les sections 1 à 6 en sont reprises ; les
sections 7 à 9 sont mises à jour au 07/12/2026.

## 1. Le projet en une phrase

Collecter les prix quotidiens des actions du SBF 120, des grands indices et d'une sélection d'ETF,
ainsi que les taux de change et les taux d'intérêt de la BCE, puis contrôler leur qualité pour
livrer aux autres projets des données propres et comparables.

## 2. Ce que le projet livre

- Un programme Python documenté, lancé à la main : `python -m marche`.
- Une base PostgreSQL `boursia` : `actifs` (référentiel), `prix` (ouverture, plus haut, plus bas,
  clôture, clôture ajustée, volume), `operations` (dividendes, divisions d'actions), `series_bce`
  (devises et taux).
- La liste des actifs (`config/actifs.yaml`), dont la composition officielle du SBF 120.
- Un contrôle de qualité à chaque passage, un journal CSV et un bilan lisible.

## 3. Les sources

| Source | Données | Accès |
|---|---|---|
| yfinance (Yahoo Finance) | Actions, indices, ETF : prix quotidiens, dividendes, divisions | Sans clé. Non officielle : usage personnel et de recherche, peut cesser sans prévenir |
| API de la BCE | Taux de change de référence, courbe des taux de la zone euro, €STR | Sans clé, officielle |
| Euronext | Composition officielle du SBF 120 (téléchargée à la main, au format PDF) | Site public |

## 4. Les règles

- Une ligne par actif et par jour : relancer ne crée aucun doublon ; une valeur corrigée par la
  source remplace l'ancienne.
- Premier passage : 5 ans d'historique. Ensuite : reprise depuis la dernière date, moins 5 jours
  (cours corrigés).
- Les codes yfinance sont retrouvés à partir de l'ISIN officiel, et leur place de cotation est
  vérifiée.
- Chaque passage contrôle la qualité et signale les anomalies, sans les corriger automatiquement.
- Aucun paramètre écrit en dur dans le code.

## 5. Hors périmètre

- Les cryptoactifs (option de la fiche).
- L'agent superviseur prévu dans la fiche : non réalisé dans ce projet.
- Les sources de secours avec clé (Alpha Vantage, Twelve Data) : plus tard si nécessaire.

## 6. Critères de réussite

- Chaque actif a son historique en base, ou une anomalie signalée.
- Relancer ne crée aucun doublon.
- Les anomalies de qualité sont listées dans le bilan, avec leur cause quand elle est connue.

## 7. Décisions

| Date | Décision | Raison |
|---|---|---|
| 23/11/2026 | Les 120 actions du SBF 120, composition Euronext du 20/11/2026 | Demande de l'enseignant |
| 23/11/2026 | Composition récupérée par une impression PDF de la page Euronext | Le site sert la liste chiffrée aux programmes : on ne la déchiffre pas |
| 23/11/2026 | Codes yfinance retrouvés par l'ISIN, Stellantis corrigé à la main (Paris au lieu de Milan) | Fiabilité de la correspondance |
| 23/11/2026 | S&P 500 et Nasdaq gardés comme indices de référence internationaux (en dollars) | Comparer avec le marché américain |
| 23/11/2026 | Pas de cryptoactifs, pas d'agent | Se concentrer sur les données |
| 27/11/2026 | Composition mise à jour du 27/11/2026 : 142 actifs | Suivre la composition officielle |
| 29/11/2026 | Pilote `pg8000` au lieu de `psycopg` | La DLL de `psycopg` est bloquée par la stratégie Windows |
| 30/11/2026 | Lots de 45, SQL par paquets de 500, BCE en 6 fils | Mesures : passage complet de 421,6 s à 37,4 s |
| 07/12/2026 | Base native PostgreSQL 19 sur 5432, Docker 5433 en variante | Installation locale plus simple pour l'équipe |
| 07/12/2026 | Évolution du schéma par `sql/002_series_bce_fk.sql` et une ADR | Ne pas réécrire `001_schema.sql` après livraison |
| 07/12/2026 | `tests/test_marche.py` avec les trois contrôles de la séance 3 | Répondre à la grille d'évaluation |
| 07/12/2026 | Seuil d'historique court fixé à 4 ans (1 460 jours) | Signal stable, indépendant de la médiane |

## 8. Ce qui a été fait

- Dernier passage complet, le 07/12/2026 : 131/131 instruments, 164 784 prix, 637 opérations sur
  titres, 11/11 séries BCE, 14 051 valeurs, 60 anomalies, 59 classées et 1 encore à instruire.
- Premier passage du 23/11/2026 : 164 618 prix, 635 opérations, 14 050 valeurs BCE, 58 anomalies.
- Idempotence vérifiée : un passage incrémental reçoit 599 prix, n'ajoute aucune ligne et laisse les
  totaux inchangés.
- Schéma : 4 tables avec clés primaires, la vue `prix_commun` et les trois clés étrangères vers
  `actifs` (`prix`, `operations`, `series_bce`).
- Qualité : événements réels (Abivax +510 % le 23/07/2025, Vivendi −78 % le 09/12/2024,
  restructurations d'Atos, d'Emeis et d'Eutelsat), erreur de source (regroupement Atos mal daté),
  historiques courts (SBF 120, Exosens, Pluxee, Unibail-Rodamco-Westfield).
- Performance mesurée : passage complet de 421,6 s à 37,4 s ; écriture SQL de 3,9 à 0,08 ms par
  ligne ; normalisation Yahoo de 3,59 à 0,19 s ; BCE de 14,4 à 0,2 s.
- 37 tests passent, dont 13 avec PostgreSQL ; `docs/code.md` est vérifié par
  `tests/test_documentation.py`.
- Journal `journal/journal_marche.csv` et bilan `docs/bilan_marche.md` : une ligne et une section par
  passage. Documentation : `README.md`, `AGENTS.md`, `docs/sources.md`, ADR-001 et ADR-002.

## 9. Ce qu'il reste à faire

- Fournir une clé Twelve Data (ou Alpha Vantage) pour compléter l'étape 9 et vérifier les cas
  douteux. Le script est prêt, la clé manque.
- Compléter l'ISIN des ETF avec RÉF ; Yahoo ne le fournit pas.
- Livrer `GET /cours/{isin}` et les outils MCP en vague 2 avec APP.
- Acter la décision sur l'agent superviseur (M-22), exclu du cadrage.
- Choisir la base hébergée pour l'intégration (Supabase ou Neon) et mesurer la couverture.
- Tickets techniques M-27 à M-32 traités : BCE incrémentale, `IS DISTINCT FROM`, compteur
  `prix_ecrits`, `sslmode`, `--verifier` sans écriture, paramètre YAML inconnu.
- Plus tard : la collecte quotidienne automatique.
