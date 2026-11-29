-- BoursIA · projet MARCHÉ
-- Schéma de la base « boursia ».
-- Une ligne par actif et par jour ; relancer ne crée aucun doublon.

CREATE TABLE IF NOT EXISTS actifs (
    code        text PRIMARY KEY,              -- code de collecte (ticker yfinance, clé BCE)
    isin        text UNIQUE,                   -- NULL pour les indices, devises et taux
    nom         text NOT NULL,
    type        text NOT NULL CHECK (type IN ('action', 'indice', 'etf', 'devise', 'taux')),
    place       text,                          -- XPAR, XAMS, XBRU, XLIS, XNYS...
    devise      text NOT NULL,
    source      text NOT NULL,                 -- yfinance, bce
    a_verifier  boolean NOT NULL DEFAULT false -- place de cotation signalée par le script ISIN
);

CREATE TABLE IF NOT EXISTS prix (
    code            text NOT NULL REFERENCES actifs(code),
    date            date NOT NULL,
    ouverture       numeric(18, 6),
    haut            numeric(18, 6),
    bas             numeric(18, 6),
    cloture         numeric(18, 6) NOT NULL,
    cloture_ajustee numeric(18, 6),
    volume          bigint,
    source          text NOT NULL DEFAULT 'yfinance',
    collecte_le     timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (code, date)
);

CREATE TABLE IF NOT EXISTS operations (
    code    text NOT NULL REFERENCES actifs(code),
    date    date NOT NULL,
    type    text NOT NULL CHECK (type IN ('dividende', 'division', 'regroupement')),
    ratio   numeric(18, 8),
    montant numeric(18, 6),
    PRIMARY KEY (code, date, type)
);

CREATE TABLE IF NOT EXISTS series_bce (
    code   text NOT NULL,
    date   date NOT NULL,
    valeur numeric(18, 8) NOT NULL,
    PRIMARY KEY (code, date)
);

CREATE INDEX IF NOT EXISTS idx_prix_date ON prix (date);
CREATE INDEX IF NOT EXISTS idx_operations_code ON operations (code, date);

-- Contrat commun de la plateforme : les prix exposés par ISIN.
CREATE OR REPLACE VIEW prix_commun AS
SELECT a.isin,
       p.date,
       p.ouverture,
       p.haut,
       p.bas,
       p.cloture,
       p.cloture_ajustee,
       p.volume,
       p.source
FROM prix p
JOIN actifs a USING (code)
WHERE a.isin IS NOT NULL;
