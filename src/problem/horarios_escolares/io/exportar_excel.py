"""
Exporta las vistas de horario (por docente y por curso) a archivos Excel
============================================================================
Misma información que ``vistas.py`` (texto para consola), pero como grilla
día x período en una hoja de Excel, con relleno de color según el tipo de
bloque (clase / recreo / colación / sin disponibilidad) para que se lea de
un vistazo — pensado para imprimir o mandar directo a un docente o a la
sala de un curso.
"""

import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from problem.horarios_escolares.nucleo.completar import GrupoB
from problem.horarios_escolares.instancia import Instancia
from problem.horarios_escolares.io.vistas import Bloque, _separar_por_docente_y_curso

FONT_NAME = "Arial"

FILL_HEADER = PatternFill("solid", fgColor="404040")
FILL_CLASE = PatternFill("solid", fgColor="E2EFDA")
FILL_RECREO = PatternFill("solid", fgColor="DDEBF7")
FILL_COLACION = PatternFill("solid", fgColor="FCE4D6")
FILL_NO_DISP = PatternFill("solid", fgColor="F2F2F2")

THIN = Side(style="thin", color="BFBFBF")
BORDE = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

_FILL_POR_CATEGORIA = {
    "clase": FILL_CLASE,
    "recreo": FILL_RECREO,
    "colacion": FILL_COLACION,
    "no_disp": FILL_NO_DISP,
}


def _clasificar_celda_docente(instancia: Instancia, docente: str, bloque: Bloque, mapa: dict, grupo_b: GrupoB):
    """Devuelve (texto, categoria) — la categoría decide el color de relleno."""
    if bloque in mapa:
        cursos_str, etiqueta = mapa[bloque]
        return f"{etiqueta}\n({cursos_str})", "clase"
    dia, orden = bloque
    if (docente, dia, orden) in grupo_b.colacion_docente:
        return "Colación", "colacion"
    if (docente, dia, orden) in grupo_b.colacion_docente_opcional:
        return "Colación (opcional)", "colacion"
    if (docente, dia, orden) in grupo_b.recreo_docente:
        return "Recreo", "recreo"
    periodo = instancia.periodo_por_orden(orden)
    if periodo.tipo == "recreo":
        return "", "recreo"
    docente_obj = instancia.docentes.get(docente)
    if docente_obj is not None and not docente_obj.disponible(dia, orden):
        return "No disponible", "no_disp"
    return "Libre", "libre"


def _clasificar_celda_curso(instancia: Instancia, curso: str, bloque: Bloque, mapa: dict, grupo_b: GrupoB):
    if bloque in mapa:
        opciones = mapa[bloque]  # [(docente, etiqueta), ...] — puede haber >1 si es franja
        texto = "\n".join(f"{etiqueta}\n({docente})" for docente, etiqueta in opciones)
        return texto, "clase"
    dia, orden = bloque
    if (curso, dia, orden) in grupo_b.colacion_estudiantil:
        return "Colación", "colacion"
    periodo = instancia.periodo_por_orden(orden)
    if periodo.tipo == "recreo":
        return "Recreo", "recreo"
    return "Libre", "libre"


def _armar_filas(instancia: Instancia, clasificar, entidad: str, mapa: dict, grupo_b: GrupoB):
    """filas: lista de (nombre_periodo, {dia: (texto, categoria)}).
    ``clasificar`` es _clasificar_celda_docente o _clasificar_celda_curso —
    ambas con la firma (instancia, entidad, bloque, mapa, grupo_b)."""
    filas = []
    for p in instancia.periodos:
        celdas = {
            dia: clasificar(instancia, entidad, (dia, p.orden), mapa, grupo_b)
            for dia in instancia.dias
        }
        filas.append((p.nombre, celdas))
    return filas


def _escribir_hoja(ws, instancia: Instancia, titulo: str, filas: list) -> None:
    ws.sheet_view.showGridLines = False
    n_dias = len(instancia.dias)

    ws.cell(row=1, column=1, value=titulo).font = Font(name=FONT_NAME, size=13, bold=True)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n_dias + 1)

    fila_header = 3
    ws.cell(row=fila_header, column=1).fill = FILL_HEADER
    ws.cell(row=fila_header, column=1).border = BORDE
    for j, dia in enumerate(instancia.dias, start=2):
        c = ws.cell(row=fila_header, column=j, value=dia)
        c.font = Font(name=FONT_NAME, bold=True, color="FFFFFF")
        c.fill = FILL_HEADER
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = BORDE

    r = fila_header + 1
    for nombre_periodo, celdas_por_dia in filas:
        etiqueta = ws.cell(row=r, column=1, value=nombre_periodo)
        etiqueta.font = Font(name=FONT_NAME, bold=True, size=10)
        etiqueta.border = BORDE
        etiqueta.alignment = Alignment(vertical="center")

        for j, dia in enumerate(instancia.dias, start=2):
            texto, categoria = celdas_por_dia.get(dia, ("", None))
            c = ws.cell(row=r, column=j, value=texto)
            c.font = Font(name=FONT_NAME, size=10)
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            c.border = BORDE
            relleno = _FILL_POR_CATEGORIA.get(categoria)
            if relleno:
                c.fill = relleno
        r += 1

    ws.column_dimensions["A"].width = 12
    for j in range(2, n_dias + 2):
        ws.column_dimensions[get_column_letter(j)].width = 24
    for rr in range(fila_header + 1, r):
        ws.row_dimensions[rr].height = 34


def exportar_docente_excel(instancia: Instancia, grilla: dict, grupo_b: GrupoB, docente: str, ruta: str) -> None:
    por_docente, _ = _separar_por_docente_y_curso(grilla)
    mapa = por_docente.get(docente, {})
    filas = _armar_filas(instancia, _clasificar_celda_docente, docente, mapa, grupo_b)

    wb = Workbook()
    ws = wb.active
    ws.title = "Horario"
    _escribir_hoja(ws, instancia, f"Horario docente — {docente}", filas)

    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    wb.save(ruta)


def exportar_curso_excel(instancia: Instancia, grilla: dict, grupo_b: GrupoB, curso: str, ruta: str) -> None:
    _, por_curso = _separar_por_docente_y_curso(grilla)
    mapa = por_curso.get(curso, {})
    nombre_curso = instancia.cursos[curso].nombre if curso in instancia.cursos else curso
    filas = _armar_filas(instancia, _clasificar_celda_curso, curso, mapa, grupo_b)

    wb = Workbook()
    ws = wb.active
    ws.title = "Horario"
    _escribir_hoja(ws, instancia, f"Horario curso — {nombre_curso}", filas)

    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    wb.save(ruta)
