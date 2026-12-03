"""Télécharge « Online Retail II » (UCI, licence CC BY 4.0) et le convertit en Parquet pour DuckDB.

1 067 371 lignes de factures d'un e-commerçant britannique de cadeaux (déc. 2009 → déc. 2011).
Usage : python -m src.load
"""
import io
import zipfile
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
XLSX = ROOT / "data" / "online_retail_II.xlsx"
PARQUET = ROOT / "data" / "ventes_brutes.parquet"


def main() -> None:
    PARQUET.parent.mkdir(exist_ok=True)
    if not XLSX.exists():
        with zipfile.ZipFile(io.BytesIO(requests.get(URL, timeout=600).content)) as z:
            z.extractall(XLSX.parent)
    feuilles = pd.read_excel(XLSX, sheet_name=None, dtype={"Invoice": str, "StockCode": str})
    df = pd.concat(feuilles.values(), ignore_index=True)
    df.columns = ["facture", "code_produit", "description", "quantite", "date", "prix_unitaire", "client_id", "pays"]
    df["client_id"] = df["client_id"].astype("Int64")
    df["description"] = df["description"].astype("string")  # quelques descriptions sont des nombres
    df.to_parquet(PARQUET, index=False)
    print(f"{len(df):,} lignes → {PARQUET.name}")


if __name__ == "__main__":
    main()
