"""
Entrenamiento del modelo de regresion - Proyecto Integrador BI (Grupo 07)

Enfoque: APRENDIZAJE SUPERVISADO - REGRESION.
Variable objetivo: precio del libro (precio incl. impuesto).
Predictores: categoria, rating, stock disponible, largo de la descripcion y
             largo del titulo.

Es un PROCESO INDEPENDIENTE: se ejecuta por separado (manual/programado), guarda
el pipeline entrenado en model/modelo_precio.joblib y el backend solo lo carga.
Compara el modelo contra una LINEA BASE (predecir siempre el precio promedio) e
informa MAE y RMSE sobre un conjunto de prueba, como exige la rubrica.

Uso:
  python model/train.py
"""
import json
import os
import sqlite3
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import joblib
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DB_PATH = os.path.join(ROOT, "datamart", "bi.db")
MODELO = os.path.join(HERE, "modelo_precio.joblib")
METRICAS = os.path.join(HERE, "metricas.json")

NUM = ["rating", "stock_disponible", "largo_descripcion", "largo_titulo"]
CAT = ["categoria"]
OBJETIVO = "precio"


def rmse(y, yhat):
    return float(np.sqrt(mean_squared_error(y, yhat)))


def main():
    con = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM vw_libros", con)
    con.close()
    print(f"[model] datos: {len(df)} registros del datamart")

    X = df[NUM + CAT]
    y = df[OBJETIVO].astype(float)

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42)

    # ---- Linea base: predecir el precio promedio del entrenamiento ----
    base_pred = np.full(len(y_te), y_tr.mean())
    base = {"MAE": float(mean_absolute_error(y_te, base_pred)),
            "RMSE": rmse(y_te, base_pred)}
    print(f"[model] linea base (media): MAE={base['MAE']:.3f} RMSE={base['RMSE']:.3f}")

    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), CAT),
        ("num", "passthrough", NUM),
    ])

    candidatos = {
        "LinearRegression": LinearRegression(),
        "RandomForest": RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1),
    }

    resultados = {}
    mejor_nombre, mejor_pipe, mejor_rmse = None, None, float("inf")
    for nombre, est in candidatos.items():
        pipe = Pipeline([("pre", pre), ("modelo", est)])
        pipe.fit(X_tr, y_tr)
        pred = pipe.predict(X_te)
        m = {"MAE": float(mean_absolute_error(y_te, pred)),
             "RMSE": rmse(y_te, pred),
             "R2": float(r2_score(y_te, pred))}
        resultados[nombre] = m
        print(f"[model] {nombre}: MAE={m['MAE']:.3f} RMSE={m['RMSE']:.3f} R2={m['R2']:.3f}")
        if m["RMSE"] < mejor_rmse:
            mejor_nombre, mejor_pipe, mejor_rmse = nombre, pipe, m["RMSE"]

    # reentrenar el mejor con todos los datos antes de guardar
    mejor_pipe.fit(X, y)
    joblib.dump({"pipeline": mejor_pipe, "num": NUM, "cat": CAT,
                 "categorias": sorted(df["categoria"].unique().tolist()),
                 "objetivo": OBJETIVO}, MODELO)

    mejora_mae = (base["MAE"] - resultados[mejor_nombre]["MAE"]) / base["MAE"] * 100
    salida = {
        "generado_en": datetime.now(timezone.utc).isoformat(),
        "n_registros": int(len(df)),
        "particion": {"train": int(len(X_tr)), "test": int(len(X_te))},
        "linea_base": base,
        "modelos": resultados,
        "modelo_elegido": mejor_nombre,
        "mejora_MAE_vs_base_%": round(float(mejora_mae), 2),
    }
    with open(METRICAS, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=2)

    print(f"[model] modelo elegido: {mejor_nombre}")
    print(f"[model] mejora MAE vs base: {mejora_mae:.2f}%")
    print(f"[model] guardado -> {os.path.relpath(MODELO, ROOT)}")


if __name__ == "__main__":
    main()
