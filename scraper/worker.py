"""
Worker de scraping dinamico - Proyecto Integrador BI (Grupo 07)
Fuente: books.toscrape.com (catalogo publico creado para practicar scraping).

El contenido se obtiene recorriendo la paginacion (50 paginas) y luego la pagina
de detalle de cada libro (interaccion/navegacion). Cada registro se identifica por
su UPC, que sirve como clave para hacer upsert idempotente: al re-ejecutar el worker
los registros se ACTUALIZAN y no se duplican.

Guarda:
  - un snapshot del origen en data/raw/books_raw_<run_id>.json (conserva el origen)
  - la capa de staging stg_books en datamart/bi.db (listo para la limpieza/ETL)
  - el registro de la corrida en la tabla scrape_runs

Uso:
  python scraper/worker.py
"""
import json
import os
import re
import sqlite3
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

BASE = "https://books.toscrape.com/"
CATALOGUE = BASE + "catalogue/"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DB_PATH = os.path.join(ROOT, "datamart", "bi.db")
RAW_DIR = os.path.join(ROOT, "data", "raw")

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
HEADERS = {"User-Agent": "BI-UPSE-Grupo07-ScraperBot/1.0 (proyecto academico)"}


def nuevo_session():
    s = requests.Session()
    s.headers.update(HEADERS)
    return s


def get(session, url, reintentos=3):
    """GET con reintentos simples y correccion de codificacion (£)."""
    for intento in range(reintentos):
        try:
            r = session.get(url, timeout=30)
            r.raise_for_status()
            r.encoding = "utf-8"
            return r.text
        except Exception as e:
            if intento == reintentos - 1:
                raise
            time.sleep(1.5 * (intento + 1))


def parse_precio(texto):
    """'£51.77' -> 51.77"""
    if not texto:
        return None
    m = re.search(r"[\d]+\.?\d*", texto.replace(",", ""))
    return float(m.group()) if m else None


def listar_detalles(session):
    """Recorre la paginacion y devuelve las URLs de detalle de todos los libros."""
    urls = []
    pagina = 1
    while True:
        html = get(session, f"{CATALOGUE}page-{pagina}.html")
        soup = BeautifulSoup(html, "lxml")
        arts = soup.select("article.product_pod")
        if not arts:
            break
        for a in arts:
            href = a.h3.a["href"].replace("../../../", "")
            urls.append(CATALOGUE + href)
        if not soup.select_one("li.next a"):
            break
        pagina += 1
        time.sleep(0.15)  # cortesia
    return urls, pagina


def parse_detalle(session, url):
    """Extrae los campos de una pagina de detalle."""
    html = get(session, url)
    soup = BeautifulSoup(html, "lxml")

    titulo = soup.select_one("div.product_main h1").get_text(strip=True)
    rating_cls = soup.select_one("div.product_main p.star-rating")["class"]
    rating = next((RATING_MAP[c] for c in rating_cls if c in RATING_MAP), None)

    tabla = {row.th.get_text(strip=True): row.td.get_text(strip=True)
             for row in soup.select("table.table tr")}

    disponibilidad_txt = tabla.get("Availability", "")
    m = re.search(r"\((\d+) available\)", disponibilidad_txt)
    stock = int(m.group(1)) if m else 0

    breadcrumb = [li.get_text(strip=True) for li in soup.select("ul.breadcrumb li")]
    categoria = breadcrumb[2] if len(breadcrumb) >= 3 else "Desconocida"

    desc_tag = soup.select_one("#product_description ~ p")
    descripcion = desc_tag.get_text(strip=True) if desc_tag else ""

    return {
        "upc": tabla.get("UPC"),
        "titulo": titulo,
        "categoria": categoria,
        "precio_excl_imp": parse_precio(tabla.get("Price (excl. tax)")),
        "precio_incl_imp": parse_precio(tabla.get("Price (incl. tax)")),
        "impuesto": parse_precio(tabla.get("Tax")),
        "rating": rating,
        "stock_disponible": stock,
        "num_resenas": int(re.sub(r"\D", "", tabla.get("Number of reviews", "0") or "0") or 0),
        "largo_descripcion": len(descripcion),
        "largo_titulo": len(titulo),
        "url_detalle": url,
    }


def init_db(con):
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS stg_books (
            upc               TEXT PRIMARY KEY,
            titulo            TEXT,
            categoria         TEXT,
            precio_excl_imp   REAL,
            precio_incl_imp   REAL,
            impuesto          REAL,
            rating            INTEGER,
            stock_disponible  INTEGER,
            num_resenas       INTEGER,
            largo_descripcion INTEGER,
            largo_titulo      INTEGER,
            url_detalle       TEXT,
            fuente            TEXT,
            primera_captura   TEXT,
            ultima_captura    TEXT,
            run_id            TEXT
        );
        CREATE TABLE IF NOT EXISTS scrape_runs (
            run_id         TEXT PRIMARY KEY,
            fuente         TEXT,
            inicio         TEXT,
            fin            TEXT,
            paginas        INTEGER,
            encontrados    INTEGER,
            insertados     INTEGER,
            actualizados   INTEGER
        );
        """
    )


def upsert(con, reg, run_id, ahora, fuente):
    cur = con.execute("SELECT upc FROM stg_books WHERE upc = ?", (reg["upc"],))
    existe = cur.fetchone() is not None
    if existe:
        con.execute(
            """UPDATE stg_books SET titulo=?, categoria=?, precio_excl_imp=?, precio_incl_imp=?,
                 impuesto=?, rating=?, stock_disponible=?, num_resenas=?, largo_descripcion=?,
                 largo_titulo=?, url_detalle=?, ultima_captura=?, run_id=? WHERE upc=?""",
            (reg["titulo"], reg["categoria"], reg["precio_excl_imp"], reg["precio_incl_imp"],
             reg["impuesto"], reg["rating"], reg["stock_disponible"], reg["num_resenas"],
             reg["largo_descripcion"], reg["largo_titulo"], reg["url_detalle"], ahora, run_id,
             reg["upc"]),
        )
        return "update"
    else:
        con.execute(
            """INSERT INTO stg_books (upc, titulo, categoria, precio_excl_imp, precio_incl_imp,
                 impuesto, rating, stock_disponible, num_resenas, largo_descripcion, largo_titulo,
                 url_detalle, fuente, primera_captura, ultima_captura, run_id)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (reg["upc"], reg["titulo"], reg["categoria"], reg["precio_excl_imp"],
             reg["precio_incl_imp"], reg["impuesto"], reg["rating"], reg["stock_disponible"],
             reg["num_resenas"], reg["largo_descripcion"], reg["largo_titulo"],
             reg["url_detalle"], fuente, ahora, ahora, run_id),
        )
        return "insert"


def main():
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    ahora = datetime.now(timezone.utc).isoformat()
    session = nuevo_session()

    print(f"[worker] run_id={run_id}")
    print("[worker] 1/3 recorriendo paginacion...")
    detalles, paginas = listar_detalles(session)
    print(f"[worker]   -> {len(detalles)} libros en {paginas} paginas")

    print("[worker] 2/3 descargando paginas de detalle...")
    registros = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(parse_detalle, nuevo_session(), u): u for u in detalles}
        for i, fut in enumerate(as_completed(futs), 1):
            try:
                registros.append(fut.result())
            except Exception as e:
                print(f"[worker]   ! error en {futs[fut]}: {e}")
            if i % 200 == 0:
                print(f"[worker]   {i}/{len(detalles)} detalles")

    # snapshot del origen
    snap = os.path.join(RAW_DIR, f"books_raw_{run_id}.json")
    with open(snap, "w", encoding="utf-8") as f:
        json.dump({"fuente": BASE, "capturado_en": ahora, "registros": registros},
                  f, ensure_ascii=False, indent=2)
    print(f"[worker]   snapshot -> {os.path.relpath(snap, ROOT)}")

    print("[worker] 3/3 upsert en staging (idempotente por UPC)...")
    con = sqlite3.connect(DB_PATH)
    init_db(con)
    ins = upd = 0
    for reg in registros:
        if not reg.get("upc"):
            continue
        if upsert(con, reg, run_id, ahora, BASE) == "insert":
            ins += 1
        else:
            upd += 1
    con.execute(
        """INSERT INTO scrape_runs (run_id, fuente, inicio, fin, paginas, encontrados,
             insertados, actualizados) VALUES (?,?,?,?,?,?,?,?)""",
        (run_id, BASE, ahora, datetime.now(timezone.utc).isoformat(), paginas,
         len(registros), ins, upd),
    )
    con.commit()
    total = con.execute("SELECT COUNT(*) FROM stg_books").fetchone()[0]
    con.close()

    print(f"[worker] LISTO: encontrados={len(registros)} insertados={ins} "
          f"actualizados={upd} total_en_staging={total}")


if __name__ == "__main__":
    main()
