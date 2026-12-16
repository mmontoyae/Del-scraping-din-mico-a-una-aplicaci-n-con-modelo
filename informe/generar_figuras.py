"""Genera las figuras del informe a partir del datamart y las metricas reales."""
import json
import os
import sqlite3

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG = os.path.join(HERE, "figuras")
os.makedirs(FIG, exist_ok=True)

AZUL = "#1f4e79"
AZULC = "#9db8d8"
GRIS = "#808080"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                     "axes.edgecolor": GRIS, "axes.grid": True,
                     "grid.color": "#e3e8ef", "figure.dpi": 130})

con = sqlite3.connect(os.path.join(ROOT, "datamart", "bi.db"))
df = pd.read_sql_query("SELECT * FROM vw_libros", con)
con.close()
met = json.load(open(os.path.join(ROOT, "model", "metricas.json")))


def guardar(nombre):
    plt.tight_layout()
    plt.savefig(os.path.join(FIG, nombre), bbox_inches="tight")
    plt.close()
    print("  figura:", nombre)


# 1. distribucion de precios
plt.figure(figsize=(6, 3.4))
plt.hist(df["precio"], bins=15, color=AZUL, edgecolor="white")
plt.xlabel("Precio (GBP)"); plt.ylabel("Cantidad de libros")
plt.title("Distribucion de precios")
guardar("fig_dist_precio.png")

# 2. distribucion de rating
plt.figure(figsize=(6, 3.4))
vc = df["rating"].value_counts().sort_index()
plt.bar(vc.index.astype(str), vc.values, color=AZULC, edgecolor=GRIS)
plt.xlabel("Calificacion (estrellas)"); plt.ylabel("Cantidad")
plt.title("Distribucion de calificaciones")
guardar("fig_dist_rating.png")

# 3. precio promedio por categoria (top 15)
plt.figure(figsize=(6.4, 4.2))
top = df["categoria"].value_counts().head(15).index
prom = (df[df["categoria"].isin(top)].groupby("categoria")["precio"]
        .mean().sort_values())
plt.barh(prom.index, prom.values, color=AZUL)
plt.xlabel("Precio promedio (GBP)")
plt.title("Precio promedio por categoria (top 15 por volumen)")
guardar("fig_precio_categoria.png")

# 4. modelo vs linea base (MAE y RMSE)
plt.figure(figsize=(6, 3.6))
nombres = ["Linea base\n(media)"] + list(met["modelos"].keys())
mae = [met["linea_base"]["MAE"]] + [met["modelos"][m]["MAE"] for m in met["modelos"]]
rmse = [met["linea_base"]["RMSE"]] + [met["modelos"][m]["RMSE"] for m in met["modelos"]]
x = np.arange(len(nombres)); w = 0.38
plt.bar(x - w/2, mae, w, label="MAE", color=AZUL)
plt.bar(x + w/2, rmse, w, label="RMSE", color=AZULC, edgecolor=GRIS)
plt.xticks(x, nombres); plt.ylabel("Error (GBP)")
plt.title("Error del modelo frente a la linea base")
plt.legend()
guardar("fig_modelo_vs_base.png")

# 5. correlacion de variables numericas con el precio (sustento de la limitacion)
plt.figure(figsize=(6, 3.4))
num = ["rating", "stock_disponible", "largo_descripcion", "largo_titulo"]
corr = df[num + ["precio"]].corr()["precio"].drop("precio")
colores = [AZUL if abs(v) >= 0.1 else GRIS for v in corr.values]
plt.barh(corr.index, corr.values, color=colores)
plt.axvline(0, color="#333", linewidth=0.8)
plt.xlim(-0.2, 0.2)
plt.xlabel("Correlacion de Pearson con el precio")
plt.title("Relacion de las variables con el precio")
guardar("fig_correlacion.png")

print("Figuras generadas en informe/figuras/")
