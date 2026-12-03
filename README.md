# 🛍️ Analyse e-commerce : 1 million de ventes réelles, de la donnée brute aux recommandations

Analyse complète des ventes d'un e-commerçant britannique de cadeaux (2 ans, 1 067 371 lignes de factures, 5 852 clients, 43 pays) :
- nettoyage des données ;
- indicateurs clés et saisonnalité ;
- rétention par cohorte et segmentation RFM ;
- concentration du chiffre d'affaires et paniers d'achat ;
- **recommandations concrètes** pour l'équipe marketing.

**Stack :** SQL (DuckDB) · Python · pandas · matplotlib · pytest · GitHub Actions

Données : [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) (UCI, licence CC BY 4.0), décembre 2009 → décembre 2011.

## Résumé pour la direction

| | Déc. 2009 - nov. 2010 | Déc. 2010 - nov. 2011 | Évolution |
|---|---|---|---|
| Chiffre d'affaires | 9,40 M£ | 9,63 M£ | **+2,5 %** |
| Commandes | 19 743 | 18 957 | −4,0 % |
| Panier moyen | 476 £ | 508 £ | **+6,8 %** |
| Clients identifiés | 4 239 | 4 293 | +1,3 % |

1. **La croissance vient du panier, pas du volume.** Il y a moins de commandes (−4 %), mais elles sont plus grosses (+6,8 %).
2. **Une activité très saisonnière.** Septembre-novembre pèse **37 % du chiffre d'affaires annuel**, et novembre 2011 est le mois record.
3. **Un chiffre d'affaires très concentré.** 20 % des clients font **77 % du CA**, et 20 % des produits en font **79 %**. Les « Champions » RFM (26 % des clients) représentent **66 % du CA**.
4. **Le business repose sur la fidélité.** En deuxième année, **91 % du CA** vient de clients déjà connus. Pourtant, seulement **21 % des nouveaux clients rachètent le mois suivant**.
5. **Un client sur quatre est perdu** (segment RFM « Perdus »), et **303 bons clients sont en train de s'éloigner** : ils représentent 6 % du CA, à reconquérir en priorité.

![CA mensuel](reports/ca_mensuel.png)

## Nettoyage (`sql/01_nettoyage.sql`)

| Problème | Traitement |
|---|---|
| 34 335 lignes en double exact | supprimées |
| Factures d'annulation (préfixe « C ») | isolées dans une table `annulations` : 3,6 % du CA en valeur |
| Lignes non-produits (frais de port, remises, frais bancaires, frais Amazon, ajustements) | exclues via le format du code produit |
| Prix nuls ou quantités négatives | exclus |
| 22,6 % des lignes sans identifiant client (13,1 % du CA) | gardées pour le CA, exclues des analyses clients |

Résultat : **1 003 213 lignes de ventes propres**. Une règle de nettoyage non documentée est un piège pour l'analyste suivant. Ces règles sont donc **testées** (`tests/test_nettoyage.py`).

## Analyses

**Rétention par cohorte** (`sql/03_cohortes.sql`)

![Cohortes](reports/cohortes.png)

- En moyenne, 21 % des clients rachètent à M+1 et 18 % à M+12.
- Les cohortes de fin d'année réachètent fortement 12 mois plus tard (novembre 2010 : 25 % à M+12) : ce sont des acheteurs saisonniers.
- **Attention à l'interprétation** : la cohorte de décembre 2009 semble bien plus fidèle (38 % à M+12), mais elle contient tous les clients *antérieurs* à la période des données. Ce ne sont pas de vrais nouveaux clients, c'est un biais de censure à gauche.

**Segmentation RFM** (`sql/04_rfm.sql`, quintiles de récence, fréquence et montant sur la dernière année)

![RFM](reports/segments_rfm.png)

**Produits achetés ensemble** (`sql/05_paniers.sql`) : les paires les plus fortes sont des **déclinaisons d'une même gamme**.
- Assiettes REGENCY verte + rose : achetées ensemble 47 fois plus souvent que par hasard.
- Pots à confiture rose + vert : lift de 43.
- Tasses SPOTTY rose + bleue : lift de 41.

**Autres constats**
- Le Royaume-Uni fait 85,5 % du CA. Viennent ensuite l'Irlande (3,2 %), les Pays-Bas (2,8 %), l'Allemagne (2,0 %) et la France (1,6 %).
- Pic des ventes vers midi. Il n'y a quasiment aucune vente le samedi (402 lignes en 2 ans) : la boutique ne travaille pas ce jour-là.
- Le produit le plus annulé, « PAPER CRAFT, LITTLE BIRDIE », est en fait une **seule commande de 80 995 unités annulée le jour même**, probablement une erreur de saisie. C'est un exemple de valeur extrême à repérer avant de conclure.

## Recommandations

1. **Programme Champions** : 26 % des clients font 66 % du CA. Un interlocuteur dédié, des remises sur volume et un accès anticipé aux collections de Noël protègent cette base.
2. **Campagne de reconquête « À risque »** : 303 anciens bons clients font encore 6 % du CA. Un e-mail personnalisé avec leurs produits habituels coûte peu face au risque de les perdre.
3. **Deuxième achat des nouveaux clients** : 79 % ne reviennent pas le mois suivant. Une offre de bienvenue valable 30 jours sur la gamme déjà achetée vise directement ce point faible.
4. **Ventes croisées par gamme** : proposer automatiquement les autres coloris d'une gamme dans le panier (lift > 40).
5. **Préparer septembre dès l'été** : stock, logistique et campagnes, car le trimestre septembre-novembre fait 37 % de l'année.
6. **Qualité de donnée** : 23 % des lignes sans client identifié limitent toutes les analyses clients. Il faut rendre l'identification obligatoire au paiement.

## Utilisation

```bash
pip install -r requirements.txt
python -m src.load       # télécharge le fichier UCI et le convertit en Parquet
python -m src.analyse    # exécute les requêtes SQL → reports/resultats.json + graphiques
pytest -q                # teste les règles de nettoyage
```

```
sql/        # 5 requêtes commentées : nettoyage, KPI, cohortes, RFM, paniers
src/        # chargement et orchestration Python
reports/    # résultats chiffrés (JSON) et graphiques
```
