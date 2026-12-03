-- Nettoyage : une table « ventes » fiable, une table « annulations » à part.
CREATE OR REPLACE TABLE brut AS SELECT DISTINCT * FROM read_parquet('data/ventes_brutes.parquet');

CREATE OR REPLACE TABLE ventes AS
SELECT facture, code_produit, trim(description) AS description, quantite, date, prix_unitaire,
       quantite * prix_unitaire AS montant, client_id, pays,
       date_trunc('month', date) AS mois
FROM brut
WHERE facture NOT LIKE 'C%'                                   -- pas une annulation
  AND quantite > 0 AND prix_unitaire > 0                      -- lignes cohérentes
  AND regexp_matches(code_produit, '^[0-9]{5}[A-Za-z]*$');    -- vrais produits (pas port, frais, remises...)

CREATE OR REPLACE TABLE annulations AS
SELECT facture, code_produit, trim(description) AS description, -quantite AS quantite_annulee,
       -quantite * prix_unitaire AS montant_annule, client_id, date
FROM brut
WHERE facture LIKE 'C%' AND regexp_matches(code_produit, '^[0-9]{5}[A-Za-z]*$');
