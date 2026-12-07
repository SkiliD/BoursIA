# Les sources de MARCHÉ

Toutes gratuites et sans clé pour la collecte principale. Vérifiées le 29/11/2026.

## 1. yfinance (Yahoo Finance)

| | |
|---|---|
| Nature | Bibliothèque Python **non officielle**, pas une API contractuelle |
| Données | OHLC, clôture ajustée, volume, dividendes, divisions d'actions |
| Accès | Sans clé ; version utilisée : 1.8.0 |
| Limites | Usage personnel et de recherche ; quota de requêtes ; peut casser sans préavis ; cours souvent différés ; erreurs de la source |
| Test | `TTE.PA` renvoie bien 5 séances (23 au 27/11/2026) ; `CW8.PA` et les indices répondent |

**Pièges vérifiés :**

- Un appel HTTP direct à `query1.finance.yahoo.com` renvoie **429** ; la bibliothèque yfinance 1.8 passe (session avec empreinte navigateur). Prévoir des reprises.
- `auto_adjust=True` est le défaut selon la version : il supprime la clôture brute et la colonne `Adj Close`. Le projet force `auto_adjust=False`, `actions=True`.
- `^SBF120` ne renvoie **qu'un seul jour** chez Yahoo. C'est l'anomalie documentée dans le cadrage ; elle n'est pas corrigée.
- Un ISIN peut être coté sur plusieurs places. Stellantis (`NL00150001Q9`) sort d'abord à Milan (`STLAM.MI`) : correction manuelle vers Paris (`STLAP.PA`).
- Les ETF n'exposent pas leur ISIN dans Yahoo : l'ISIN des ETF est du ressort de RÉF / de l'émetteur.

## 2. API de la BCE

| | |
|---|---|
| Nature | API **officielle**, sans clé |
| Base | `https://data-api.ecb.europa.eu/service/data/{série}` |
| Format | CSV (`format=csvdata`), colonnes `TIME_PERIOD` et `OBS_VALUE` |
| Test | Les 11 séries répondent (dernière observation au 26 ou 27/11/2026) |

### Les 11 séries retenues

| Code | Libellé | Dernière valeur |
|---|---|---|
| `EXR/D.USD.EUR.SP00.A` | EUR/USD | 1,0957 (27/11/2026) |
| `EXR/D.GBP.EUR.SP00.A` | EUR/GBP | 0,83504 (27/11/2026) |
| `EXR/D.CHF.EUR.SP00.A` | EUR/CHF | 0,9157 (27/11/2026) |
| `EXR/D.JPY.EUR.SP00.A` | EUR/JPY | 174,81 (27/11/2026) |
| `YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_3M` | Courbe zone euro 3 mois | 2,6928 % (26/11/2026) |
| `YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_1Y` | Courbe zone euro 1 an | 2,9669 % (26/11/2026) |
| `YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_2Y` | Courbe zone euro 2 ans | 26/11/2026 |
| `YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_5Y` | Courbe zone euro 5 ans | 26/11/2026 |
| `YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y` | Courbe zone euro 10 ans | 3,3053 % (26/11/2026) |
| `YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_30Y` | Courbe zone euro 30 ans | 3,5963 % (26/11/2026) |
| `EST/B.EU000A2X2A25.WT` | €STR (taux sans risque) | 2,445 % (26/11/2026) |

**Piège** : une clé erronée renvoie une série vide sans erreur. Le test de démarrage vérifie que chaque clé du YAML renvoie au moins une valeur.

## 3. Euronext — composition du SBF 120

| | |
|---|---|
| Nature | Site officiel de l'indice |
| Page | `https://live.euronext.com/fr/product/indices/FR0003999481-XPAR` |
| Accès | La liste est rendue dans le navigateur ; l'endpoint `ajax/getIndexComposition` renvoie une charge **chiffrée**. Le guide demande une impression PDF ; la composition a été extraite de la page rendue (section « INDEX COMPOSITION ») |
| Date retenue | **27/11/2026** |
| Résultat | 120 lignes avec nom, ISIN et place (XPAR, XAMS, XBRU) |

Fichier brut archivé : `config/euronext_sbf120_2026-11-27.json`.
Décision : la date de composition utilisée et la correction Stellantis sont inscrites dans le cadrage.

## 4. Source de secours (étape 9)

Deux sources sont prévues. Limites vérifiées le 07/12/2026. Les clés se mettent dans `.env` : `TWELVE_DATA_API_KEY` et `ALPHA_VANTAGE_API_KEY`.

### Twelve Data

| | |
|---|---|
| Offre gratuite | Basic : 8 crédits par minute, 800 par jour ; `time_series` coûte 1 crédit par symbole |
| Euronext Paris | La place XPAR est classée **Grow+** (payante). L'offre gratuite ne garantit donc pas Atos, Stellantis ni le SBF 120 |
| Script | envoie `symbol=ATO` et `exchange=XPAR` ; une erreur de plan est affichée telle quelle |

Un essai peut donner accès à certains symboles internationaux, mais ce n'est pas une garantie et le script ne s'appuie pas dessus.

### Alpha Vantage

| | |
|---|---|
| Offre gratuite | 25 requêtes par jour |
| Actions | `TIME_SERIES_DAILY` couvre les actions mondiales ; Paris utilise le suffixe `.PAR` (`ATO.PAR`) |
| Historique quotidien | `outputsize=compact` = 100 dernières séances, seul mode gratuit ; `outputsize=full` est **payant** |
| Historique hebdomadaire | `TIME_SERIES_WEEKLY` n'est pas marqué payant et couvre 25 ans ; utilisé en repli, comparé à la clôture hebdomadaire yfinance |
| Indices | Les indices, dont le SBF 120, sont **payants** |

Le suffixe `.PAR` est déduit de la table des places (MIC XPAR) ; la documentation officielle ne montre que `.LON` et `.DEX`. En cas de refus, `SYMBOL_SEARCH` permet de retrouver le code exact.

### Ce que le script peut vérifier

- **Stellantis (27/11/2026)** : dans les 100 dernières séances, donc accessible avec une clé Alpha Vantage gratuite si le suffixe `.PAR` est accepté.
- **SBF 120 (27/11/2026)** : indice payant chez Alpha Vantage, non couvert par Twelve Data gratuit. Il est déjà confirmé par la page officielle Euronext (6 167,33 ; écart 0,00 %).
- **Atos (12/11/2024)** : le cours quotidien exact est hors des 100 dernières séances. Le script tente `TIME_SERIES_WEEKLY` et compare la clôture de la semaine à celle de yfinance : c'est une confirmation hebdomadaire, pas le cours exact du 12/11. Pour le quotidien exact, il faut `--complet` avec une clé payante, Twelve Data Grow+, ou une autre source historique.

### Utilisation

```bash
python tools/comparer_sources.py --source alphavantage
python tools/comparer_sources.py --source alphavantage --complet   # clé payante
python tools/comparer_sources.py --source twelvedata                # clé Grow+ ou essai couvrant XPAR
```

Sans clé, le script s'arrête avec le code 2 et n'écrit aucun résultat. Un cas non couvert apparaît « indéterminé », jamais avec une valeur inventée.

**Déjà vérifié sans clé** : la page officielle Euronext confirme le SBF 120 (6 167,33) et Stellantis (3,58 €), à 0,00 % de Yahoo. Voir `docs/controle_sources.md`.

## 5. Ce qui a été écarté

- **Stooq** : bloqué par une protection anti-robot (test du cadrage).
- **Cryptoactifs (CoinGecko)** : option de la fiche, hors périmètre du cadrage.
- **Obligations d'entreprise et produits dérivés** : pas de données gratuites.
