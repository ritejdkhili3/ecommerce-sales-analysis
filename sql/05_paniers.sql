-- Produits achetés ensemble : support, confiance et lift des paires les plus fréquentes.
WITH paniers AS (SELECT DISTINCT facture, code_produit FROM ventes WHERE date >= '2010-12-01'),
n AS (SELECT count(DISTINCT facture) AS total FROM paniers),
freq AS (SELECT code_produit, count(*) AS nb FROM paniers GROUP BY 1),
paires AS (SELECT a.code_produit AS a, b.code_produit AS b, count(*) AS ensemble
           FROM paniers a JOIN paniers b ON a.facture = b.facture AND a.code_produit < b.code_produit
           WHERE a.code_produit IN (SELECT code_produit FROM freq WHERE nb >= 300)
             AND b.code_produit IN (SELECT code_produit FROM freq WHERE nb >= 300)
           GROUP BY 1, 2 HAVING count(*) >= 150)
SELECT p.a, p.b, p.ensemble,
       round(p.ensemble / n.total, 4) AS support,
       round(p.ensemble / fa.nb, 3) AS confiance_a_vers_b,
       round(p.ensemble * n.total / (fa.nb * fb.nb), 1) AS lift
FROM paires p, n, freq fa, freq fb
WHERE fa.code_produit = p.a AND fb.code_produit = p.b
ORDER BY lift DESC LIMIT 15;
