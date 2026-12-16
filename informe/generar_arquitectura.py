"""Diagrama de arquitectura del sistema (coincide con el flujo de la consigna)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figuras")
os.makedirs(FIG, exist_ok=True)

AZUL = "#1f4e79"; AZULC = "#d9e2f3"; VERDE = "#e2efda"; AMBAR = "#fdf2dc"
fig, ax = plt.subplots(figsize=(8.2, 6.6)); ax.axis("off")
ax.set_xlim(0, 10); ax.set_ylim(0, 12)


def caja(x, y, w, h, texto, color, sub=""):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.12",
                                linewidth=1.2, edgecolor=AZUL, facecolor=color))
    ax.text(x + w/2, y + h/2 + (0.18 if sub else 0), texto, ha="center", va="center",
            fontsize=9.5, fontweight="bold", color="#13293d")
    if sub:
        ax.text(x + w/2, y + h/2 - 0.28, sub, ha="center", va="center",
                fontsize=7.6, color="#44566b")


def flecha(x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                 mutation_scale=14, linewidth=1.3, color=AZUL))


caja(3, 10.8, 4, 1.0, "Fuente web dinamica", AZULC, "books.toscrape.com (paginacion)")
caja(3, 9.1, 4, 1.0, "Worker de scraping", AZULC, "recolecta y actualiza (upsert por UPC)")
caja(2.2, 7.3, 5.6, 1.0, "Datos originales -> limpieza/validacion -> datamart",
     AZULC, "SQLite - esquema estrella (conserva el origen)")
caja(0.4, 5.3, 4.0, 1.1, "Dashboard", VERDE, "Streamlit: KPIs, tendencias,\nestado de actualizacion")
caja(5.6, 5.3, 4.0, 1.1, "Entrenamiento / analisis", AMBAR,
     "proceso independiente:\nregresion de precio")
caja(5.6, 3.5, 4.0, 1.0, "Modelo guardado", AMBAR, "pipeline scikit-learn (joblib)")
caja(5.6, 1.8, 4.0, 1.0, "Backend (FastAPI)", AZULC, "carga el modelo, expone /predecir")
caja(5.6, 0.2, 4.0, 1.0, "Aplicacion web", AZULC, "consume la prediccion")

flecha(5, 10.8, 5, 10.1)
flecha(5, 9.1, 5, 8.3)
flecha(4.2, 7.3, 2.4, 6.4)   # a dashboard
flecha(5.8, 7.3, 7.6, 6.4)   # a entrenamiento
flecha(7.6, 5.3, 7.6, 4.5)   # a modelo
flecha(7.6, 3.5, 7.6, 2.8)   # a backend
flecha(7.6, 1.8, 7.6, 1.2)   # a app

ax.text(5, 11.95, "Arquitectura del sistema - Proyecto Integrador BI (Grupo 07)",
        ha="center", fontsize=10.5, fontweight="bold", color=AZUL)
plt.savefig(os.path.join(FIG, "fig_arquitectura.png"), bbox_inches="tight", dpi=130)
print("figura: fig_arquitectura.png")
