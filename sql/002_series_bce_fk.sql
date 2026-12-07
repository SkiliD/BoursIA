-- BoursIA · projet MARCHÉ
-- 002 : clé étrangère de series_bce.code vers actifs.code.
-- À exécuter sur une base créée avec 001_schema.sql ; le script est rejouable.

ALTER TABLE series_bce
    DROP CONSTRAINT IF EXISTS series_bce_code_fkey;

ALTER TABLE series_bce
    ADD CONSTRAINT series_bce_code_fkey
    FOREIGN KEY (code) REFERENCES actifs (code);
