"""
Backend - Proyecto Integrador BI (Grupo 07)

Carga el modelo guardado (model/modelo_precio.joblib) UNA sola vez al iniciar y
expone una operacion consumible por la aplicacion: predecir el precio de un libro.
Tambien sirve la app web (app/index.html) para que todo sea una integracion simple.

Uso:
  uvicorn backend.main:app --reload --port 8000
  (abrir http://localhost:8000/)
"""
import os

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MODELO_PATH = os.path.join(ROOT, "model", "modelo_precio.joblib")
APP_HTML = os.path.join(ROOT, "app", "index.html")

app = FastAPI(title="BI Grupo 07 - Prediccion de precio de libros", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"],
                   allow_headers=["*"])

# El modelo se carga una vez al arrancar (no en cada consulta).
_bundle = None


def modelo():
    global _bundle
    if _bundle is None:
        if not os.path.exists(MODELO_PATH):
            raise HTTPException(503, "Modelo no encontrado. Ejecute model/train.py primero.")
        _bundle = joblib.load(MODELO_PATH)
    return _bundle


class EntradaLibro(BaseModel):
    categoria: str = Field(..., examples=["Poetry"])
    rating: int = Field(..., ge=1, le=5, examples=[4])
    stock_disponible: int = Field(..., ge=0, examples=[15])
    largo_descripcion: int = Field(..., ge=0, examples=[600])
    largo_titulo: int = Field(..., ge=0, examples=[25])


@app.on_event("startup")
def _cargar():
    modelo()
    print("[backend] modelo cargado en memoria")


@app.get("/salud")
def salud():
    b = modelo()
    return {"estado": "ok", "modelo_cargado": True, "objetivo": b["objetivo"],
            "n_categorias": len(b["categorias"])}


@app.get("/categorias")
def categorias():
    return {"categorias": modelo()["categorias"]}


@app.post("/predecir")
def predecir(e: EntradaLibro):
    b = modelo()
    X = pd.DataFrame([{
        "rating": e.rating, "stock_disponible": e.stock_disponible,
        "largo_descripcion": e.largo_descripcion, "largo_titulo": e.largo_titulo,
        "categoria": e.categoria,
    }])
    precio = float(b["pipeline"].predict(X)[0])
    return {"precio_estimado": round(precio, 2), "moneda": "GBP",
            "entrada": e.model_dump()}


@app.get("/")
def home():
    if os.path.exists(APP_HTML):
        return FileResponse(APP_HTML)
    return {"mensaje": "App no encontrada. Use /docs para la API."}
