-- Segmentation RFM (Récence, Fréquence, Montant) en quintiles, sur la dernière année.
WITH base AS (
  SELECT client_id,
         datediff('day', max(date), TIMESTAMP '2011-12-10') AS recence,
         count(DISTINCT facture) AS frequence,
         sum(montant) AS montant
  FROM ventes WHERE client_id IS NOT NULL AND date >= '2010-12-10' GROUP BY 1),
notes AS (
  SELECT *, 6 - ntile(5) OVER (ORDER BY recence) AS r,
         ntile(5) OVER (ORDER BY frequence) AS f, ntile(5) OVER (ORDER BY montant) AS m FROM base)
SELECT *, CASE
    WHEN r >= 4 AND f >= 4 THEN 'Champions'
    WHEN r >= 3 AND f >= 3 THEN 'Fidèles'
    WHEN r >= 4 AND f <= 2 THEN 'Nouveaux / prometteurs'
    WHEN r <= 2 AND f >= 4 THEN 'À risque (bons clients qui s''éloignent)'
    WHEN r <= 2 AND f <= 2 THEN 'Perdus'
    ELSE 'À développer' END AS segment
FROM notes;
