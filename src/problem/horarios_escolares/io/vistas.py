"""
Vistas legibles del horario — por docente y por curso
========================================================
El decodificador produce una sola estructura plana (``grilla``: qué se
dicta en cada bloque, más ``grupo_b``: recreo/colación). Este módulo la
convierte en las DOS vistas que de verdad le importan a alguien del
colegio:

    - **Vista por docente** — el horario personal de un profesor: qué
      asignatura dicta, en qué curso(s), en cada bloque de la semana.
    - **Vista por curso** — el horario de una sala: qué asignatura y qué
      docente les toca a esos alumnos en cada bloque. Un curso puede tener
      MÁS DE UNA opción simultánea en un mismo bloque (Optativa/Electiva:
      varias secciones a elegir a la misma hora) — no es un choque, es la
      misma franja mostrada desde el curso.

Ambas son la misma información, solo miradas desde ángulos distintos —
igual que RLE.01 y RLE.02 son la misma restricción de no-solapamiento
mirada desde el docente y desde el curso (ver "Restricciones paso a paso").
"""

from typing import Dict, List, Tuple

from problem.horarios_escolares.nucleo.completar import GrupoB
from problem.horarios_escolares.instancia import Instancia

Bloque = Tuple[str, int]  # (dia, orden)


def _separar_por_docente_y_curso(grilla: dict):
    """grilla: {(dia,orden): {"docente:curso1+curso2...": (etiqueta, nodo_id)}} ->
    (por_docente: {docente: {bloque: (cursos_str, etiqueta)}},
     por_curso:   {curso: {bloque: [(docente, etiqueta), ...]}})

    ``por_curso`` guarda una LISTA porque una franja (Optativa/Electiva)
    puede ofrecer más de una sección simultánea para el mismo curso."""
    por_docente: Dict[str, Dict[Bloque, tuple]] = {}
    por_curso: Dict[str, Dict[Bloque, List[tuple]]] = {}
    for bloque, entradas in grilla.items():
        for clave, valor in entradas.items():
            etiqueta = valor[0] if isinstance(valor, tuple) else valor
            docente, cursos_str = clave.split(":", 1)
            por_docente.setdefault(docente, {})[bloque] = (cursos_str, etiqueta)
            for curso in cursos_str.split("+"):
                por_curso.setdefault(curso, {}).setdefault(bloque, []).append((docente, etiqueta))
    return por_docente, por_curso


def _celda_docente(instancia: Instancia, docente: str, bloque: Bloque, mapa: dict, grupo_b: GrupoB) -> str:
    if bloque in mapa:
        cursos_str, etiqueta = mapa[bloque]
        return f"{etiqueta} ({cursos_str})"
    dia, orden = bloque
    if (docente, dia, orden) in grupo_b.colacion_docente:
        return "Colación"
    if (docente, dia, orden) in grupo_b.colacion_docente_opcional:
        return "Colación (opcional)"
    if (docente, dia, orden) in grupo_b.recreo_docente:
        return "Recreo"
    periodo = instancia.periodo_por_orden(orden)
    if periodo.tipo == "recreo":
        return "· · ·"  # recreo no marcado como activo para este docente (Y=0 ahí)
    docente_obj = instancia.docentes.get(docente)
    if docente_obj is not None and not docente_obj.disponible(dia, orden):
        return "— no disp. —"
    return "libre"


def _celda_curso(instancia: Instancia, curso: str, bloque: Bloque, mapa: dict, grupo_b: GrupoB) -> str:
    if bloque in mapa:
        opciones = mapa[bloque]  # [(docente, etiqueta), ...] — 1 opción normal, >1 si es franja
        return " / ".join(f"{etiqueta} ({docente})" for docente, etiqueta in opciones)
    dia, orden = bloque
    if (curso, dia, orden) in grupo_b.colacion_estudiantil:
        return "Colación"
    periodo = instancia.periodo_por_orden(orden)
    if periodo.tipo == "recreo":
        return "Recreo"
    return "libre"


def _celda_con_relleno(texto: str, ancho: int) -> str:
    """Como texto.ljust(ancho), pero SIEMPRE deja al menos 2 espacios de
    separación aunque el texto sea más largo que ``ancho`` (si no, dos
    celdas largas seguidas se pegan sin espacio entre ellas)."""
    return texto.ljust(ancho) if len(texto) < ancho else texto + "  "


def _formato_tabla(instancia: Instancia, titulo: str, filas: list) -> str:
    """filas: lista de (nombre_periodo, {dia: texto_celda})."""
    ancho_col = 26
    lineas = [titulo, "=" * len(titulo)]
    encabezado = f"{'':<10}" + "".join(_celda_con_relleno(dia, ancho_col) for dia in instancia.dias)
    lineas.append(encabezado)
    lineas.append("-" * len(encabezado))
    for nombre_periodo, celdas_por_dia in filas:
        fila = f"{nombre_periodo:<10}"
        for dia in instancia.dias:
            texto = celdas_por_dia.get(dia, "")
            fila += _celda_con_relleno(texto, ancho_col)
        lineas.append(fila)
    return "\n".join(lineas)


def vista_docente(instancia: Instancia, grilla: dict, grupo_b: GrupoB, docente: str) -> str:
    por_docente, _ = _separar_por_docente_y_curso(grilla)
    mapa = por_docente.get(docente, {})
    filas = []
    for p in instancia.periodos:
        celdas = {dia: _celda_docente(instancia, docente, (dia, p.orden), mapa, grupo_b) for dia in instancia.dias}
        filas.append((p.nombre, celdas))
    return _formato_tabla(instancia, f"Horario docente — {docente}", filas)


def vista_curso(instancia: Instancia, grilla: dict, grupo_b: GrupoB, curso: str) -> str:
    _, por_curso = _separar_por_docente_y_curso(grilla)
    mapa = por_curso.get(curso, {})
    nombre_curso = instancia.cursos[curso].nombre if curso in instancia.cursos else curso
    filas = []
    for p in instancia.periodos:
        celdas = {dia: _celda_curso(instancia, curso, (dia, p.orden), mapa, grupo_b) for dia in instancia.dias}
        filas.append((p.nombre, celdas))
    return _formato_tabla(instancia, f"Horario curso — {nombre_curso}", filas)


def todas_las_vistas_docente(instancia: Instancia, grilla: dict, grupo_b: GrupoB) -> Dict[str, str]:
    return {d: vista_docente(instancia, grilla, grupo_b, d) for d in instancia.docentes}


def todas_las_vistas_curso(instancia: Instancia, grilla: dict, grupo_b: GrupoB) -> Dict[str, str]:
    return {c: vista_curso(instancia, grilla, grupo_b, c) for c in instancia.cursos}
