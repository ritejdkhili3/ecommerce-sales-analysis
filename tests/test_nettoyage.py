"""Vérifie les règles de nettoyage SQL sur un petit jeu de lignes construit à la main."""
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def test_regles_de_nettoyage(tmp_path, monkeypatch):
    lignes = pd.DataFrame([
        # facture, code, description, quantité, prix, client
        ("500001", "85123A", "CANDLE HOLDER", 6, 2.55, 1),     # vente normale (code avec lettre)
        ("500001", "85123A", "CANDLE HOLDER", 6, 2.55, 1),     # doublon exact
        ("500002", "POST", "POSTAGE", 1, 18.0, 1),            # frais de port : pas un produit
        ("C500003", "85123A", "CANDLE HOLDER", -2, 2.55, 1),  # annulation
        ("500004", "22423", "CAKESTAND", 1, 0.0, None),        # prix nul
        ("500005", "22423", "CAKESTAND", 2, 12.75, None),      # vente sans client identifié : gardée
    ], columns=["facture", "code_produit", "description", "quantite", "prix_unitaire", "client_id"])
    lignes["date"] = pd.Timestamp("2010-12-01 10:00")
    lignes["pays"] = "United Kingdom"
    lignes["client_id"] = lignes["client_id"].astype("Int64")
    (tmp_path / "data").mkdir()
    lignes.to_parquet(tmp_path / "data" / "ventes_brutes.parquet", index=False)

    monkeypatch.chdir(tmp_path)
    con = duckdb.connect()
    con.execute((ROOT / "sql" / "01_nettoyage.sql").read_text(encoding="utf-8"))
    ventes = con.execute("SELECT facture, round(montant, 2) FROM ventes ORDER BY facture").fetchall()
    annul = con.execute("SELECT facture, round(montant_annule, 2) FROM annulations").fetchall()
    assert ventes == [("500001", 15.3), ("500005", 25.5)]
    assert annul == [("C500003", 5.1)]
