-- Rétention par cohorte : part des clients d'un mois d'acquisition qui rachètent N mois plus tard.
WITH premier AS (SELECT client_id, min(mois) AS cohorte FROM ventes WHERE client_id IS NOT NULL GROUP BY 1),
actifs AS (SELECT DISTINCT v.client_id, p.cohorte,
                  datediff('month', p.cohorte, v.mois) AS age_mois
           FROM ventes v JOIN premier p USING (client_id))
SELECT cohorte, age_mois, count(*) AS clients,
       round(count(*) / first_value(count(*)) OVER (PARTITION BY cohorte ORDER BY age_mois), 4) AS retention
FROM actifs GROUP BY cohorte, age_mois ORDER BY cohorte, age_mois;
