"""
Dashboard BI - Proyecto Integrador (Grupo 07)
Consulta el datamart (datamart/bi.db) y muestra indicadores, tendencias y el
estado de actualizacion de los datos.

Uso:
  streamlit run dashboard/app.py
"""
import os
import sqlite3

import pandas as pd
import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DB_PATH = os.path.join(ROOT, "datamart", "bi.db")

st.set_page_config(page_title="BI - Catalogo de libros (Grupo 07)", layout="wide")


@st.cache_data(ttl=60)
def cargar():
    con = sqlite3.connect(DB_PATH)
    libros = pd.read_sql_query("SELECT * FROM vw_libros", con)
    runs = pd.read_sql_query(
        "SELECT * FROM scrape_runs ORDER BY inicio DESC", con)
    con.close()
    return libros, runs


libros, runs = cargar()

st.title("Inteligencia de Negocios - Catalogo de libros")
st.caption("Fuente: books.toscrape.com (scraping dinamico por paginacion). "
           "Enfoque: regresion de precio. Grupo 07 - UPSE 2026-2")

# ---- Estado de actualizacion ----
ult_captura = libros["ultima_captura"].max() if len(libros) else "s/d"
n_corridas = len(runs)
st.subheader("Estado de los datos")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Registros (volumen)", f"{len(libros):,}")
c2.metric("Categorias", libros["categoria"].nunique())
c3.metric("Corridas del worker", n_corridas)
c4.metric("Ultima actualizacion (UTC)", str(ult_captura)[:19].replace("T", " "))

if len(runs):
    with st.expander("Historial de corridas del worker (actualizacion sin duplicados)"):
        st.dataframe(runs[["run_id", "inicio", "encontrados", "insertados",
                           "actualizados"]], use_container_width=True)

st.divider()

# ---- KPIs de precio ----
st.subheader("Indicadores de precio")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Precio promedio", f"GBP {libros['precio'].mean():.2f}")
k2.metric("Precio mediana", f"GBP {libros['precio'].median():.2f}")
k3.metric("Precio minimo", f"GBP {libros['precio'].min():.2f}")
k4.metric("Precio maximo", f"GBP {libros['precio'].max():.2f}")

col_a, col_b = st.columns(2)

with col_a:
    st.markdown("**Distribucion de precios**")
    hist = pd.cut(libros["precio"], bins=12).value_counts().sort_index()
    hist.index = [f"{int(i.left)}-{int(i.right)}" for i in hist.index]
    st.bar_chart(hist)

with col_b:
    st.markdown("**Distribucion de calificaciones (estrellas)**")
    st.bar_chart(libros["rating"].value_counts().sort_index())

st.markdown("**Precio promedio por categoria (top 15 por cantidad)**")
top_cats = libros["categoria"].value_counts().head(15).index
prom = (libros[libros["categoria"].isin(top_cats)]
        .groupby("categoria")["precio"].mean().sort_values(ascending=False))
st.bar_chart(prom)

col_c, col_d = st.columns(2)
with col_c:
    st.markdown("**Cantidad de libros por categoria (top 15)**")
    st.bar_chart(libros["categoria"].value_counts().head(15))
with col_d:
    st.markdown("**Precio vs. stock disponible**")
    st.scatter_chart(libros, x="stock_disponible", y="precio")

st.divider()
st.subheader("Datos del datamart")
st.dataframe(libros.sort_values("precio", ascending=False), use_container_width=True,
             height=300)
