# BACKLOG — MARCHÉ

État au 29/11/2026. `[x]` fait, `[~]` partiel, `[ ]` à faire.

## Vague 1 — fondations

- [x] **M-01** Dépôt, environnement virtuel, `pyproject.toml`, `pytest`, README.
- [x] **M-02** Spécifications projet : rédigées puis retirées à la demande le 29/11/2026 (l'historique Git les conserve).
- [x] **M-03** `docs/sources.md` + smoke tests yfinance et BCE.
- [x] **M-04** Composition officielle Euronext du 27/11/2026 (120 lignes, ISIN + place) archivée dans `config/`.
- [x] **M-05** Résolution ISIN → ticker, contrôle Luhn, correction Stellantis, rapport des places.
- [x] **M-06** `config/actifs.yaml` : 142 actifs, aucun doublon.
- [x] **M-07** `sql/001_schema.sql` : 4 tables, clés primaires, vue `prix_commun`.
- [x] **M-08** Chargement du référentiel (142 actifs) en base.
- [x] **M-09** Collecte des prix sur 5 ans, par lots de 15 avec pause et reprise.
- [x] **M-10** Dividendes et divisions d'actions dans `operations`.
- [x] **M-11** 11 séries BCE dans `series_bce`.
- [x] **M-12** Incrémental `max(date) - 5 jours` : second passage = 649 prix reçus, **0 nouveau**, 164 768 lignes inchangées.
- [x] **M-13** Cinq règles de qualité, en lecture seule.
- [x] **M-14** Anomalies listées et classées ; causes documentées dans `config/anomalies_connues.yaml`.
- [x] **M-15** Journal CSV et bilan Markdown.
- [x] **M-16** CLI `python -m marche` (`--complet`, `--only`, `--dry-run`, `--limit`, `--verifier`).
- [ ] **M-17** API `GET /cours/{isin}` + OpenAPI (vague 2, avec APP).
- [ ] **M-18** Outils MCP `cours`, `rendements`, `taux_sans_risque`, `convertir_devise` (vague 2).
- [x] **M-19** Tests hors ligne (21 tests).
- [x] **M-20** ADR + journal IA + rapport hebdomadaire.
- [~] **M-21** Comparaison deuxième source : contrôle indépendant Euronext fait (SBF 120 et Stellantis concordants à 0,00 %, Atos confirmé comme erreur de source) ; script Twelve Data prêt, clé à fournir.
- [ ] **M-22** Agent superviseur : exclu du cadrage, à réactiver ou à faire acter (voir ADR).

## Décisions ouvertes

1. **Agent superviseur** : la fiche projet le déclare obligatoire, le cadrage l'exclut. Décision à prendre avant la démonstration de vague 1.
2. **Horizon 10 ans** : le cadrage fixe 5 ans ; PTF (vague 3) aura besoin de compositions sur 10 ans. Paramètre déjà prévu, à trancher avec RÉF.
3. **API/MCP** : à brancher en vague 2 avec APP ; le schéma et la vue sont prêts.
4. **ETF** : ISIN à compléter via RÉF / l'émetteur (Yahoo ne le fournit pas).
5. **Base hébergée** : local (Docker) pour le développement, Supabase/Neon pour l'intégration.

## Prochain point d'intégration

- Livrer `prix_commun` et `GET /cours/{isin}` à APP et VALO.
- Confirmer avec RÉF le format des opérations sur titres.
- Mesurer la couverture et expliquer les 3 anomalies les plus fortes.
