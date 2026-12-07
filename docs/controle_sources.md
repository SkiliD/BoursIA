# Contrôle indépendant des cours — Euronext

Le 29/11/2026, les valeurs de yfinance ont été confrontées à la page officielle Euronext du titre. Ce contrôle complète l'étape 9 (Twelve Data ou Alpha Vantage), qui reste conditionnée à une clé gratuite.

| Actif | Date | yfinance | Euronext | Écart | Verdict |
|---|---|---|---:|---:|---|
| SBF 120 (`^SBF120`) | 27/11/2026 | 6 167,330078 | 6 167,33 | 0,00 % | concordant |
| Stellantis (`STLAP.PA`) | 27/11/2026 | 3,58 | 3,58 | 0,00 % | concordant |
| Atos (`ATO.PA`) | 12/11/2024 | 4 187,00 | non consulté | — | erreur de source confirmée par la structure des données |

## Ce que cela règle

1. **SBF 120** : Yahoo ne renvoie qu'un seul jour, mais ce jour est exact. L'anomalie est un **historique court**, pas un mauvais prix. Une autre source reste nécessaire pour l'historique complet.
2. **Stellantis** : le cours de 3,13 € signalé comme suspect dans le cadrage n'est pas une erreur de source. Euronext affiche 3,58 € le 27/11/2026, avec une fourchette sur 52 semaines de 3,085 à 10,494 €. La valeur est simplement basse ; le cours est confirmé.
3. **Atos** : la base reproduit exactement le cas du cadrage, 48,528732 € le 11/11/2024 puis 4 187 € le 12/11/2024 (+8 527,9 %). Aucune opération n'est enregistrée à cette date : le seul regroupement connu est daté du 24/04/2025 (ratio 0,0001). Le saut est donc bien un **regroupement mal daté/reporté par la source**, pas un mouvement de marché.

## Méthode

- La page Euronext rend le dernier cours et la clôture de valorisation dans le DOM ; la valeur a été lue directement, sans passer par l'endpoint chiffré.
- Les valeurs yfinance viennent de `prix` en base, après le premier passage.
- L'écart est calculé comme `(Euronext / yfinance - 1) × 100`.

## Reste à faire (étape 9)

- Créer une clé Alpha Vantage (25 requêtes par jour), la placer dans `.env` (`ALPHA_VANTAGE_API_KEY`), puis lancer :

```bash
python tools/comparer_sources.py --source alphavantage
```

- Cette clé gratuite peut confirmer **Stellantis** (27/11/2026), qui est dans les 100 dernières séances, si le suffixe `.PAR` est accepté. Pour **Atos** (12/11/2024), le cours quotidien exact reste payant ; le script tente un repli hebdomadaire (`TIME_SERIES_WEEKLY`), comparé à la clôture hebdomadaire yfinance. C'est une confirmation de semaine, pas du cours exact du 12/11.
- Le **SBF 120** est un indice payant chez Alpha Vantage et n'est pas garanti chez Twelve Data gratuit. Il est déjà confirmé par Euronext ; aucune seconde source payante n'est nécessaire pour ce point.
- Twelve Data gratuit ne garantit pas Euronext Paris (XPAR classé Grow+). Pour Atos, il faut soit Alpha Vantage premium avec `--complet`, soit Twelve Data Grow+, soit une autre source historique.
- Le script compare les trois cas, écrit `docs/comparaison_sources.md` et marque « indéterminé » ce que l'offre gratuite ne couvre pas. Aucune valeur n'est inventée.
