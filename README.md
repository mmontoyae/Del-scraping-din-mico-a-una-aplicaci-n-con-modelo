# Del scraping dinámico a una aplicación con modelo — Grupo 07

Proyecto integrador de **Inteligencia de Negocios** (UPSE, 2026-2). Recolecta datos de
una fuente web dinámica, los organiza en un datamart, muestra un dashboard y entrena
un modelo de **regresión** que luego se consume desde una aplicación web.

- **Fuente:** `books.toscrape.com` — catálogo público creado explícitamente para
  practicar scraping (sin mecanismos de protección que evadir). El contenido es
  dinámico por **paginación** (50 páginas) y se completa navegando a la página de
  detalle de cada libro.
- **Enfoque:** aprendizaje supervisado — **regresión**. Variable objetivo: **precio**.
- **Integrantes (Grupo 07):** Miguel Eduardo Montoya Espín · Emily Gabriela Cruz
  Narváez · Daniel Steven Tomalá Láinez.

> Nota de fuente: la idea inicial era un portal de vehículos usados (PatioTuerca /
> Mercado Libre Ecuador), pero esos sitios bloquean el acceso automatizado (HTTP 403,
> protección anti-bots). Como la actividad prohíbe evadir mecanismos de protección, se
> cambió a una fuente pública que sí permite scraping, manteniendo el mismo enfoque y
> flujo completo.

## Arquitectura

```
Fuente web dinámica (books.toscrape.com)
        │  scraping por paginación + detalle
        ▼
Worker de scraping  ──►  staging (stg_books)   [upsert por UPC: actualiza sin duplicar]
        │
        ▼
ETL: limpieza + validación  ──►  Datamart (esquema estrella en SQLite)
        │                               │
        ▼                               ▼
   Dashboard (Streamlit)        Entrenamiento (proceso independiente)
                                        │
                                        ▼
                                Modelo guardado (joblib)
                                        │
                                        ▼
                             Backend (FastAPI)  ──►  App web
```

## Estructura del repositorio

```
scraper/worker.py     Worker de scraping dinámico (idempotente por UPC)
etl/process.py        Limpieza, validación y construcción del datamart
model/train.py        Entrenamiento de la regresión + persistencia (joblib)
dashboard/app.py      Dashboard Streamlit conectado al datamart
backend/main.py       Backend FastAPI que carga el modelo y expone /predecir
app/index.html        Aplicación web que consume la predicción
datamart/bi.db        Base SQLite (staging + datamart) — se genera al ejecutar
data/raw/             Snapshots del origen (JSON) con fecha de captura
data/processed/       Datamart exportado a CSV
informe/              Figuras, perfil de datos y métricas
```

## Cómo ejecutarlo

Requisitos: Python 3.10+.

```bash
pip install -r requirements.txt
```

**1. Scraping** (recolecta ~1000 registros; ejecútalo dos veces para ver la
actualización sin duplicados):

```bash
python scraper/worker.py
```

**2. ETL + datamart:**

```bash
python etl/process.py
```

**3. Entrenar el modelo** (proceso independiente):

```bash
python model/train.py
```

**4. Dashboard:**

```bash
streamlit run dashboard/app.py
```

**5. Backend + app web** (la app se abre en la raíz del backend):

```bash
uvicorn backend.main:app --port 8000
# abrir http://localhost:8000/
```

Comprobación rápida de la API:

```bash
curl -X POST http://localhost:8000/predecir -H "Content-Type: application/json" \
  -d '{"categoria":"Poetry","rating":4,"stock_disponible":15,"largo_descripcion":600,"largo_titulo":25}'
```

## Validación (resumen)

- **Volumen:** 1000 registros válidos, limpios e independientes (UPC único), 0 duplicados.
- **Regresión:** se compara contra una línea base (predecir el precio promedio) e
  informa MAE y RMSE. Detalle en `model/metricas.json` y en el informe.
- **Limitación principal:** en este catálogo los precios están asignados de forma
  aleatoria, por lo que ninguna variable tiene relación real con el precio y el modelo
  no supera a la línea base. El flujo completo es correcto; el hallazgo honesto es que
  los datos no sostienen una predicción de precio.

## Enlace al video

Video de demostración (5–8 min): **PENDIENTE** — pegar aquí el enlace público.
