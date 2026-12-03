"""Exécute les requêtes SQL (DuckDB) et produit les résultats chiffrés, les graphiques et le rapport HTML.

Usage : python -m src.analyse   (après python -m src.load)
"""
import json
from pathlib import Path

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SQL, R = ROOT / "sql", ROOT / "reports"
COUL = ["#6a4cff", "#2bb594", "#ff8a5b", "#c9cfdb", "#ffc94d", "#ff6b6b"]
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False, "font.size": 10})


def sql(con, nom: str) -> pd.DataFrame:
    return con.execute((SQL / nom).read_text(encoding="utf-8")).fetchdf()


def main() -> None:
    R.mkdir(exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET file_search_path='{ROOT}'")
    con.execute((SQL / "01_nettoyage.sql").read_text(encoding="utf-8"))
    q = lambda s: con.execute(s).fetchdf()  # noqa: E731
    res = {}

    # Qualité des données
    brut = q("SELECT count(*) n FROM read_parquet('data/ventes_brutes.parquet')")["n"][0]
    res["qualite"] = {
        "lignes_brutes": int(brut),
        "doublons_exacts": int(brut - q("SELECT count(*) n FROM brut")["n"][0]),
        "lignes_ventes_propres": int(q("SELECT count(*) n FROM ventes")["n"][0]),
        "part_lignes_sans_client": round(float(q("SELECT avg((client_id IS NULL)::int) p FROM ventes")["p"][0]), 3),
        "part_ca_sans_client": round(float(q("SELECT sum(CASE WHEN client_id IS NULL THEN montant END)/sum(montant) p FROM ventes")["p"][0]), 3),
    }

    kpi = sql(con, "02_kpi.sql")
    res["kpi"] = kpi.to_dict(orient="records")
    a, b = kpi.iloc[0], kpi.iloc[1]
    res["evolution"] = {c: round(float(b[c] / a[c] - 1), 3) for c in ["chiffre_affaires", "commandes", "panier_moyen", "clients_identifies"]}

    mensuel = q("SELECT mois, sum(montant) ca FROM ventes WHERE date < '2011-12-01' GROUP BY 1 ORDER BY 1")
    res["mois_record"] = mensuel.loc[mensuel["ca"].idxmax(), "mois"].strftime("%Y-%m")
    t4 = q("""SELECT sum(CASE WHEN month(date) IN (9,10,11) THEN montant END)/sum(montant) p
              FROM ventes WHERE date >= '2010-12-01' AND date < '2011-12-01'""")["p"][0]
    res["part_ca_sept_nov"] = round(float(t4), 3)

    pays = q("SELECT pays, sum(montant) ca FROM ventes GROUP BY 1 ORDER BY 2 DESC")
    pays["part"] = pays["ca"] / pays["ca"].sum()
    res["pays"] = {"nb": len(pays), "part_royaume_uni": round(float(pays.loc[pays.pays == "United Kingdom", "part"].iloc[0]), 3),
                   "top5_hors_ru": pays[pays.pays != "United Kingdom"].head(5).assign(part=lambda d: d.part.round(3))[["pays", "part"]].to_dict(orient="records")}

    # Pareto clients et produits
    for nom, col in [("clients", "client_id"), ("produits", "code_produit")]:
        p = q(f"SELECT {col}, sum(montant) ca FROM ventes WHERE {col} IS NOT NULL GROUP BY 1 ORDER BY 2 DESC")
        top = int(len(p) * 0.2)
        res[f"pareto_{nom}"] = {"nb": len(p), "part_ca_top_20pct": round(float(p["ca"].head(top).sum() / p["ca"].sum()), 3)}

    coh = sql(con, "03_cohortes.sql")
    pivot = coh.pivot(index="cohorte", columns="age_mois", values="retention")
    res["retention_moyenne"] = {f"M+{m}": round(float(pivot[m].dropna().mean()), 3) for m in (1, 3, 6, 12)}
    res["retention_cohorte_dec_2009"] = {f"M+{m}": round(float(pivot.loc[pd.Timestamp("2009-12-01"), m]), 3) for m in (1, 3, 6, 12)}

    rfm = sql(con, "04_rfm.sql")
    seg = rfm.groupby("segment").agg(clients=("client_id", "count"), ca=("montant", "sum")).sort_values("ca", ascending=False)
    seg["part_clients"], seg["part_ca"] = seg.clients / seg.clients.sum(), seg.ca / seg.ca.sum()
    res["rfm"] = {s: {"clients": int(r.clients), "part_clients": round(float(r.part_clients), 3),
                      "part_ca": round(float(r.part_ca), 3)} for s, r in seg.iterrows()}

    ann = q("""SELECT (SELECT sum(montant_annule) FROM annulations) / (SELECT sum(montant) FROM ventes) taux""")["taux"][0]
    res["taux_annulation_valeur"] = round(float(ann), 3)
    top_ann = q("""WITH an AS (SELECT code_produit, sum(quantite_annulee) annule FROM annulations GROUP BY 1),
                        ve AS (SELECT code_produit, any_value(description) produit, sum(quantite) vendu FROM ventes GROUP BY 1)
                   SELECT ve.produit, an.annule, ve.vendu FROM an JOIN ve USING (code_produit)
                   WHERE ve.vendu > 2000 ORDER BY an.annule / ve.vendu DESC LIMIT 5""")
    top_ann["taux"] = (top_ann.annule / top_ann.vendu).round(3)
    res["produits_plus_annules"] = top_ann[["produit", "taux"]].to_dict(orient="records")

    paires = sql(con, "05_paniers.sql")
    noms = q("SELECT code_produit, any_value(description) d FROM ventes GROUP BY 1").set_index("code_produit")["d"]
    paires["a"], paires["b"] = paires.a.map(noms), paires.b.map(noms)
    res["paires_produits"] = paires.head(5).to_dict(orient="records")

    jours = q("""SELECT dayname(date) jour, isodow(date) n, sum(montant) ca FROM ventes GROUP BY 1, 2 ORDER BY 2""")
    res["jours_de_vente"] = jours.jour.tolist()
    heures = q("SELECT hour(date) h, sum(montant) ca FROM ventes GROUP BY 1 ORDER BY 1")
    res["heure_pic"] = int(heures.loc[heures.ca.idxmax(), "h"])

    nouveaux = q("""WITH p AS (SELECT client_id, min(mois) m0 FROM ventes WHERE client_id IS NOT NULL GROUP BY 1)
                    SELECT v.mois, sum(CASE WHEN v.mois = p.m0 THEN montant ELSE 0 END) nouveaux,
                           sum(CASE WHEN v.mois > p.m0 THEN montant ELSE 0 END) anciens
                    FROM ventes v JOIN p USING (client_id) WHERE v.date < '2011-12-01' GROUP BY 1 ORDER BY 1""")
    an2 = nouveaux[nouveaux.mois >= "2010-12-01"]
    res["part_ca_clients_existants_an2"] = round(float(an2.anciens.sum() / (an2.anciens.sum() + an2.nouveaux.sum())), 3)

    (R / "resultats.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    figures(mensuel, pivot, seg, nouveaux)
    print(json.dumps(res, ensure_ascii=False, indent=2, default=str))


def figures(mensuel, pivot, seg, nouveaux) -> None:
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.bar(nouveaux.mois, nouveaux.anciens / 1e3, width=20, color=COUL[0], label="clients déjà connus")
    ax.bar(nouveaux.mois, nouveaux.nouveaux / 1e3, width=20, bottom=nouveaux.anciens / 1e3, color=COUL[1], label="nouveaux clients")
    ax.set_ylabel("CA mensuel (k£)"); ax.set_title("Chiffre d'affaires mensuel (clients identifiés) : pic de fin d'année")
    ax.legend(frameon=False); fig.tight_layout(); fig.savefig(R / "ca_mensuel.png"); plt.close(fig)

    p = pivot.loc[:, 0:12].iloc[:13]
    fig, ax = plt.subplots(figsize=(10, 5))
    im = ax.imshow(p.values, cmap="Purples", vmin=0, vmax=0.6, aspect="auto")
    ax.set_xticks(range(p.shape[1]), [f"M+{c}" for c in p.columns])
    ax.set_yticks(range(len(p)), [d.strftime("%Y-%m") for d in p.index])
    for i in range(p.shape[0]):
        for j in range(p.shape[1]):
            v = p.values[i, j]
            if pd.notna(v) and j > 0:
                ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=7, color="white" if v > 0.35 else "#333")
    ax.set_title("Rétention par cohorte d'acquisition (part des clients qui rachètent)")
    fig.colorbar(im, ax=ax, fraction=0.025); fig.tight_layout(); fig.savefig(R / "cohortes.png"); plt.close(fig)

    s = seg.sort_values("part_ca")
    fig, ax = plt.subplots(figsize=(10, 3.4))
    ax.barh(s.index, s.part_clients * 100, height=0.4, align="edge", color=COUL[3], label="% des clients")
    ax.barh(s.index, s.part_ca * 100, height=-0.4, align="edge", color=COUL[0], label="% du chiffre d'affaires")
    ax.set_xlabel("%"); ax.set_title("Segments RFM : poids en clients et en chiffre d'affaires")
    ax.legend(frameon=False, loc="lower right"); fig.tight_layout(); fig.savefig(R / "segments_rfm.png"); plt.close(fig)


if __name__ == "__main__":
    main()
