"""
ETL - limpieza, validacion y construccion del datamart (Grupo 07)

Lee la capa de staging (stg_books) que dejo el worker, valida la calidad del
conjunto, limpia lo necesario y construye un datamart en esquema estrella dentro
de la misma base SQLite (datamart/bi.db):

    dim_categoria (categoria)              fact_libros (hechos por libro)
            \\___________________________________/

Genera tambien un perfil de datos (informe/perfil_datos.json) con cantidad final
de registros, duplicados, valores faltantes, rangos y distribucion de variables,
que alimentan el dashboard y el informe.

Uso:
  python etl/process.py
"""
import json
import os
import sqlite3
from datetime import datetime, timezone

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DB_PATH = os.path.join(ROOT, "datamart", "bi.db")
PROC_DIR = os.path.join(ROOT, "data", "processed")
PERFIL = os.path.join(ROOT, "informe", "perfil_datos.json")

# rangos esperados para validacion
RANGOS = {
    "precio_incl_imp": (1.0, 1000.0),
    "rating": (1, 5),
    "stock_disponible": (0, 100),
    "num_resenas": (0, 10000),
}


def cargar_staging(con):
    return pd.read_sql_query("SELECT * FROM stg_books", con)


def perfil_datos(df):
    """Perfil de calidad del conjunto."""
    p = {
        "generado_en": datetime.now(timezone.utc).isoformat(),
        "registros": int(len(df)),
        "columnas": int(df.shape[1]),
        "upc_distintos": int(df["upc"].nunique()),
        "duplicados_por_upc": int(len(df) - df["upc"].nunique()),
        "faltantes_por_columna": {c: int(df[c].isna().sum()) for c in df.columns},
        "numericas": {},
        "categorias": {
            "total": int(df["categoria"].nunique()),
            "top10": df["categoria"].value_counts().head(10).to_dict(),
        },
        "rating_distribucion": df["rating"].value_counts().sort_index().to_dict(),
    }
    for col in ["precio_incl_imp", "precio_excl_imp", "impuesto", "rating",
                "stock_disponible", "num_resenas", "largo_descripcion", "largo_titulo"]:
        s = pd.to_numeric(df[col], errors="coerce")
        p["numericas"][col] = {
            "min": float(s.min()), "max": float(s.max()),
            "media": round(float(s.mean()), 3), "mediana": float(s.median()),
            "desv_std": round(float(s.std()), 3),
        }
    # chequeo de rangos
    p["fuera_de_rango"] = {}
    for col, (lo, hi) in RANGOS.items():
        s = pd.to_numeric(df[col], errors="coerce")
        p["fuera_de_rango"][col] = int(((s < lo) | (s > hi)).sum())
    return p


def limpiar(df):
    """Limpieza minima: tipos correctos, sin duplicados, normalizacion de texto."""
    df = df.drop_duplicates(subset=["upc"]).copy()
    for col in ["precio_excl_imp", "precio_incl_imp", "impuesto", "rating",
                "stock_disponible", "num_resenas", "largo_descripcion", "largo_titulo"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["categoria"] = df["categoria"].str.strip()
    # descartar registros sin precio o sin rating (no utiles para el modelo)
    antes = len(df)
    df = df.dropna(subset=["precio_incl_imp", "rating", "categoria"])
    df = df[df["precio_incl_imp"] > 0]
    descartados = antes - len(df)
    return df, descartados


def construir_datamart(con, df):
    # dimension categoria
    cats = sorted(df["categoria"].unique())
    dim_cat = pd.DataFrame({"id_categoria": range(1, len(cats) + 1), "categoria": cats})
    mapa = dict(zip(dim_cat["categoria"], dim_cat["id_categoria"]))

    fact = pd.DataFrame({
        "upc": df["upc"],
        "id_categoria": df["categoria"].map(mapa),
        "titulo": df["titulo"],
        "precio": df["precio_incl_imp"],
        "impuesto": df["impuesto"],
        "rating": df["rating"].astype(int),
        "stock_disponible": df["stock_disponible"].astype(int),
        "num_resenas": df["num_resenas"].astype(int),
        "largo_descripcion": df["largo_descripcion"].astype(int),
        "largo_titulo": df["largo_titulo"].astype(int),
        "ultima_captura": df["ultima_captura"],
    })

    dim_cat.to_sql("dim_categoria", con, if_exists="replace", index=False)
    fact.to_sql("fact_libros", con, if_exists="replace", index=False)
    con.executescript(
        """
        DROP VIEW IF EXISTS vw_libros;
        CREATE VIEW vw_libros AS
        SELECT f.upc, f.titulo, c.categoria, f.precio, f.impuesto, f.rating,
               f.stock_disponible, f.num_resenas, f.largo_descripcion,
               f.largo_titulo, f.ultima_captura
        FROM fact_libros f
        JOIN dim_categoria c ON c.id_categoria = f.id_categoria;
        """
    )
    con.commit()
    return len(dim_cat), len(fact)


def main():
    os.makedirs(PROC_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(PERFIL), exist_ok=True)
    con = sqlite3.connect(DB_PATH)

    print("[etl] 1/4 cargando staging...")
    df = cargar_staging(con)
    print(f"[etl]   {len(df)} filas en stg_books")

    print("[etl] 2/4 perfil de calidad (sobre crudo)...")
    perfil = perfil_datos(df)

    print("[etl] 3/4 limpieza y validacion...")
    df_limpio, descartados = limpiar(df)
    perfil["registros_finales"] = int(len(df_limpio))
    perfil["descartados_en_limpieza"] = int(descartados)
    with open(PERFIL, "w", encoding="utf-8") as f:
        json.dump(perfil, f, ensure_ascii=False, indent=2)
    print(f"[etl]   finales={len(df_limpio)} descartados={descartados} "
          f"-> perfil en {os.path.relpath(PERFIL, ROOT)}")

    print("[etl] 4/4 construyendo datamart (esquema estrella)...")
    ncat, nfact = construir_datamart(con, df_limpio)
    df_limpio.to_csv(os.path.join(PROC_DIR, "libros_datamart.csv"), index=False)
    con.close()
    print(f"[etl] LISTO: dim_categoria={ncat} filas, fact_libros={nfact} filas")


if __name__ == "__main__":
    main()
