-- KPI sur deux périodes de 12 mois comparables (déc. → nov.).
SELECT CASE WHEN date < '2010-12-01' THEN 'déc. 2009 - nov. 2010' ELSE 'déc. 2010 - nov. 2011' END AS periode,
       round(sum(montant)) AS chiffre_affaires,
       count(DISTINCT facture) AS commandes,
       round(sum(montant) / count(DISTINCT facture), 1) AS panier_moyen,
       count(DISTINCT client_id) AS clients_identifies
FROM ventes WHERE date < '2011-12-01'
GROUP BY 1 ORDER BY 1;
