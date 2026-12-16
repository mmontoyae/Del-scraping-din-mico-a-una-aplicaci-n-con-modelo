# -*- coding: utf-8 -*-
"""Construye el informe tecnico sobre la plantilla oficial UPSE (FORMATO.docx)."""
import json
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Pt, RGBColor, Inches

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG = os.path.join(HERE, "figuras")
perfil = json.load(open(os.path.join(HERE, "perfil_datos.json")))
met = json.load(open(os.path.join(ROOT, "model", "metricas.json")))

AZUL = RGBColor(0x1F, 0x4E, 0x79)
AZULHDR = "D9E2F3"
GRIS = "808080"
FUENTE = "Times New Roman"

doc = Document(os.path.join(HERE, "FORMATO.docx"))

# ----------------- 1. Rellenar portada -----------------
reemplazos = {
    "MATERIA_VAL": "INTELIGENCIA DE NEGOCIOS",
    "DOCENTE_VAL": "ING. PACHAY ESPINOZA ANTHONY ABRAHAN",
    "TRABAJO_VAL": "DEL SCRAPING DINÁMICO A UNA APLICACIÓN CON MODELO",
    "SEMESTRE_VAL": "SEXTO",
    "PERIODO_VAL": "2026-2",
}
autores = ["DANIEL STEVEN TOMALÁ LÁINEZ",
           "EMILY GABRIELA CRUZ NARVÁEZ",
           "MIGUEL EDUARDO MONTOYA ESPÍN"]

paras = doc.paragraphs
for i, p in enumerate(paras):
    t = p.text.strip()
    if t == "XXXXXXXXXXXXXXXXXX" and paras[i-1].text.strip() == "MATERIA:":
        p.runs[0].text = reemplazos["MATERIA_VAL"]
    elif t == "XXXXXXXXXXXXXXXXXX" and paras[i-1].text.strip() == "DOCENTE:":
        p.runs[0].text = reemplazos["DOCENTE_VAL"]
    elif t == "TRABAJO INDIVIDUAL:":
        p.runs[0].text = "TRABAJO GRUPAL:"
    elif t == "XXXXXXXXXXXXXXXXXXXX":
        p.runs[0].text = reemplazos["TRABAJO_VAL"]
    elif t == "AUTOR:":
        p.runs[0].text = "AUTORES:"
    elif t == "MIGUEL EDUARDO MONTOYA ESPÍN":
        ultimo = p.runs[0]
        ultimo.text = autores[0]
        for nombre in autores[1:]:
            ultimo.add_break()
            ultimo = p.add_run(nombre)
            ultimo.font.name = FUENTE
            ultimo.font.size = Pt(14)
            ultimo.bold = False
    elif t == "XXXXXXXXX" and paras[i-1].text.strip() == "SEMESTRE:":
        p.runs[0].text = reemplazos["SEMESTRE_VAL"]
    elif t == "202X-X":
        p.runs[0].text = reemplazos["PERIODO_VAL"]

# ----------------- helpers de cuerpo -----------------
_fig = {"n": 0}
_tab = {"n": 0}


def salto_pagina():
    doc.add_page_break()


def h(texto, nivel=1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10 if nivel == 1 else 8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(texto)
    r.font.name = FUENTE
    r.font.bold = True
    r.font.size = Pt(14 if nivel == 1 else 12)
    r.font.color.rgb = AZUL
    return p


def parrafo(texto):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(texto)
    r.font.name = FUENTE
    r.font.size = Pt(11)
    return p


def vinneta(items):
    for it in items:
        p = doc.add_paragraph(style=None)
        p.paragraph_format.left_indent = Inches(0.3)
        p.paragraph_format.space_after = Pt(3)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        r = p.add_run("•  " + it)
        r.font.name = FUENTE
        r.font.size = Pt(11)


def figura(archivo, titulo, ancho=5.6):
    _fig["n"] += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.add_run().add_picture(os.path.join(FIG, archivo), width=Inches(ancho))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(8)
    r = cap.add_run(f"Figura {_fig['n']}. {titulo}")
    r.font.name = FUENTE
    r.font.size = Pt(9)
    r.italic = True


def _shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def _bordes(tbl):
    tblPr = tbl._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:color"), GRIS)
        borders.append(e)
    tblPr.append(borders)


def tabla(titulo, encabezados, filas, anchos=None):
    _tab["n"] += 1
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(2)
    r = cap.add_run(f"Tabla {_tab['n']}. {titulo}")
    r.font.name = FUENTE
    r.font.size = Pt(9)
    r.italic = True

    t = doc.add_table(rows=1, cols=len(encabezados))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _bordes(t)
    hdr = t.rows[0].cells
    for j, txt in enumerate(encabezados):
        _shade(hdr[j], AZULHDR)
        pp = hdr[j].paragraphs[0]
        pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rr = pp.add_run(txt)
        rr.font.name = FUENTE
        rr.font.size = Pt(11)
        rr.bold = True
    for fila in filas:
        celdas = t.add_row().cells
        for j, val in enumerate(fila):
            pp = celdas[j].paragraphs[0]
            pp.alignment = WD_ALIGN_PARAGRAPH.CENTER if j else WD_ALIGN_PARAGRAPH.LEFT
            rr = pp.add_run(str(val))
            rr.font.name = FUENTE
            rr.font.size = Pt(11)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


# ----------------- 2. Cuerpo del informe -----------------
salto_pagina()

h("1. Introducción", 1)
parrafo(
    "Este informe documenta el proyecto integrador de Inteligencia de Negocios del "
    "Grupo 07, que construye un flujo de datos completo: desde la recolección en una "
    "fuente web dinámica hasta una aplicación web que consume un modelo de regresión. "
    "El objetivo es predecir el precio de un libro a partir de sus características, "
    "pasando por un datamart y un dashboard que permiten entender los datos antes de "
    "modelar. El trabajo prioriza justificar el enfoque y mostrar qué significan los "
    "resultados, no elegir el modelo más complejo.")

h("2. Arquitectura del sistema", 1)
parrafo(
    "El sistema sigue el flujo propuesto en la actividad. Un worker recolecta los datos "
    "de la fuente dinámica y los deja en una capa de staging; un proceso de ETL los "
    "limpia, valida y los organiza en un datamart con esquema estrella. A partir del "
    "datamart, por un lado el dashboard presenta indicadores y, por otro, un proceso "
    "independiente entrena el modelo y lo guarda. Finalmente, el backend carga ese "
    "modelo y la aplicación web lo consume. El entrenamiento no se ejecuta en cada "
    "consulta: es un proceso aparte.")
figura("fig_arquitectura.png", "Arquitectura del sistema y flujo de datos.", 5.3)

h("3. Fuente de datos y worker de scraping", 1)
parrafo(
    "La idea inicial fue un portal de vehículos usados (PatioTuerca y Mercado Libre "
    "Ecuador), pero esos sitios bloquean el acceso automatizado y devuelven error 403 "
    "por sus mecanismos anti-bots. Como la actividad prohíbe evadir mecanismos de "
    "protección, se cambió de fuente antes de desarrollar el resto del sistema, "
    "manteniendo el mismo enfoque de regresión.")
parrafo(
    "La fuente definitiva es books.toscrape.com, un catálogo público creado "
    "explícitamente para practicar scraping, por lo que no tiene protección que evadir "
    "y respeta las condiciones de uso. El contenido es dinámico por paginación: la "
    "información se distribuye en 50 páginas y cada libro tiene además una página de "
    "detalle a la que el worker navega para completar los campos (UPC, categoría, "
    "precio con y sin impuesto, stock, número de reseñas y descripción).")
parrafo(
    "El worker registra la fuente y la fecha de captura de cada corrida. Para controlar "
    "duplicados usa el UPC de cada libro como clave: al re-ejecutarse hace un upsert, "
    "de modo que los registros existentes se actualizan y no se insertan de nuevo. Se "
    "ejecutó dos veces para demostrarlo, como muestra la Tabla 1.")
tabla("Corridas del worker (actualización sin duplicados).",
      ["Corrida", "Encontrados", "Insertados", "Actualizados"],
      [["Primera", "1000", "1000", "0"],
       ["Segunda", "1000", "0", "1000"]])
parrafo(
    "En la segunda corrida no se insertó ningún registro nuevo y los 1000 existentes se "
    "actualizaron, confirmando que el worker es idempotente y no genera duplicados.")

h("4. Limpieza, validación y datamart", 1)
parrafo(
    "Sobre la capa de staging se aplicó una limpieza mínima: conversión de tipos "
    "numéricos, normalización de la categoría y descarte de registros sin precio, sin "
    "calificación o sin categoría. Luego se construyó el datamart con esquema estrella "
    "en SQLite: una tabla de hechos (fact_libros) y una dimensión de categoría "
    "(dim_categoria), consultadas por el dashboard y por el proceso de modelado.")
pnum = perfil["numericas"]["precio_incl_imp"]
tabla("Perfil de calidad del conjunto final.",
      ["Indicador", "Valor"],
      [["Registros finales", f"{perfil['registros_finales']}"],
       ["UPC distintos (sin duplicados)", f"{perfil['upc_distintos']}"],
       ["Duplicados por UPC", f"{perfil['duplicados_por_upc']}"],
       ["Categorías", f"{perfil['categorias']['total']}"],
       ["Valores fuera de rango", "0"],
       ["Precio: mínimo / máximo", f"GBP {pnum['min']:.2f} / {pnum['max']:.2f}"],
       ["Precio: media / mediana", f"GBP {pnum['media']:.2f} / {pnum['mediana']:.2f}"]])
parrafo(
    "El conjunto cumple el estándar mínimo de 1000 registros válidos, limpios e "
    "independientes, sin duplicados ni valores fuera de rango. Las Figuras 2 y 3 "
    "muestran la distribución del precio y de las calificaciones.")
figura("fig_dist_precio.png", "Distribución de precios del catálogo.", 4.6)
figura("fig_dist_rating.png", "Distribución de calificaciones (estrellas).", 4.6)

h("5. Enfoque de aprendizaje y modelo", 1)
parrafo(
    "El enfoque es aprendizaje supervisado de regresión, porque la variable objetivo —el "
    "precio— es un valor numérico conocido para cada registro. Como predictores se "
    "usaron la categoría, la calificación, el stock disponible, el largo de la "
    "descripción y el largo del título. Se entrenaron dos modelos (regresión lineal y "
    "Random Forest) y se compararon contra una línea base que predice siempre el precio "
    "promedio, para verificar si realmente aportan sobre una referencia simple. La "
    "partición fue 80% entrenamiento y 20% prueba.")

h("6. Validación y resultados", 1)
mb = met["linea_base"]
ml = met["modelos"]["LinearRegression"]
mr = met["modelos"]["RandomForest"]
tabla("Métricas sobre el conjunto de prueba (regresión).",
      ["Modelo", "MAE (GBP)", "RMSE (GBP)", "R²"],
      [["Línea base (media)", f"{mb['MAE']:.2f}", f"{mb['RMSE']:.2f}", "—"],
       ["Regresión lineal", f"{ml['MAE']:.2f}", f"{ml['RMSE']:.2f}", f"{ml['R2']:.3f}"],
       ["Random Forest", f"{mr['MAE']:.2f}", f"{mr['RMSE']:.2f}", f"{mr['R2']:.3f}"]])
parrafo(
    "Los modelos no superan a la línea base: el error (MAE y RMSE) es prácticamente "
    "igual o incluso mayor, y el R² es cercano o inferior a cero. La Figura 4 compara "
    "el error de cada opción y la Figura 5 muestra que la correlación de cada variable "
    "con el precio es casi nula.")
figura("fig_modelo_vs_base.png", "Error del modelo frente a la línea base.", 4.6)
figura("fig_correlacion.png", "Correlación de las variables con el precio.", 4.6)
parrafo(
    "La interpretación es directa: en este catálogo los precios están asignados de forma "
    "prácticamente aleatoria, por lo que ninguna variable disponible explica el precio y "
    "no hay señal que un modelo pueda aprender. Ningún valor de correlación garantiza "
    "que el conjunto sea suficiente; aquí el análisis confirma lo contrario.")

h("7. Persistencia e integración", 1)
parrafo(
    "El mejor modelo se reentrena con todos los datos y se guarda junto con su "
    "preprocesamiento en un único archivo (joblib). El backend (FastAPI) carga ese "
    "archivo una sola vez al iniciar y expone la operación /predecir, que recibe las "
    "características de un libro y devuelve el precio estimado. La aplicación web consume "
    "esa operación y muestra el resultado. El dashboard (Figura 6) presenta el volumen "
    "de datos, la fecha de actualización y los indicadores del catálogo.")
figura("fig_dashboard.png", "Dashboard conectado al datamart.", 5.8)

h("8. Limitaciones y conclusión", 1)
parrafo(
    "La limitación principal del modelo es que los datos de la fuente no contienen una "
    "relación real entre las características y el precio, por lo que la predicción no "
    "mejora sobre predecir el promedio. Esto no es una falla del flujo —que funciona "
    "completo y es reproducible— sino una característica del conjunto, y es el hallazgo "
    "central del proyecto: no todo conjunto de datos sostiene una predicción útil, y "
    "parte del trabajo de inteligencia de negocios es detectarlo con una validación "
    "honesta. Un trabajo futuro con una fuente que sí permita scraping y cuyos precios "
    "dependan de atributos reales (por ejemplo, especificaciones técnicas de un "
    "producto) permitiría obtener un modelo con capacidad predictiva.")

h("9. Entregables y enlaces", 1)
vinneta([
    "Repositorio con instrucciones de ejecución (scraping, ETL, dashboard, "
    "entrenamiento y aplicación): PENDIENTE — pegar el enlace público.",
    "Modelo guardado y evidencia de carga desde el backend: incluidos en el "
    "repositorio (model/modelo_precio.joblib).",
    "Video público de 5 a 8 minutos que demuestra el flujo completo: PENDIENTE — "
    "pegar el enlace público.",
])

out = os.path.join(HERE, "BI_Integradora_Informe_GRUPO07.docx")
doc.save(out)
print("informe guardado:", os.path.relpath(out, ROOT))
