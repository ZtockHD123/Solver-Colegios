"""
Conversor: Excel de Fases -> UN archivo de instancia (JSON)
================================================================
Lee ``docs/documentacion colegios/03 - Datos de Entrada por Fases.xlsx``
(la hoja única "Datos_Entrada", organizada en bloques "FASE N · Familia")
y escribe UN solo archivo de instancia, con el mismo formato que ya usan
``he01.json``...``he05.json`` (ver ``io_instancias.py``).

El Excel de Fases es un documento para que una PERSONA revise los datos;
este script hace el trabajo de traducirlo al formato que el decodificador
entiende. No inventa datos: si algo falta o es ambiguo, lo reporta como
aviso en vez de adivinar en silencio.

Convierte las Fases 1 a 5 completas: núcleo, habilitación + jefatura
(RLE.08), jornada docente como disponibilidad + jornada contractual
(RLD.01/02/05/06), carga curricular regular + organización del curso, y
Optativa/Electiva/Plan Diferenciado (RCP.03-05) desde Agrupamientos +
Carga curricular no regular.

Uso:
    cd src && python -m problem.horarios_escolares.convertir_excel_fases
"""

import os
import re
import sys
from typing import Dict

import openpyxl

from problem.horarios_escolares.instancia import (
    AsignacionFija,
    CargaCurricular,
    Curso,
    Docente,
    Instancia,
    OfertaNoRegular,
    Periodo,
)
from problem.horarios_escolares.io.io_instancias import guardar_instancia_json
from problem.horarios_escolares.nucleo.decoder import chequeo_factibilidad_necesaria

RUTA_EXCEL_DEFECTO = os.path.join(
    os.path.dirname(__file__), "..", "..", "..",
    "docs", "documentacion colegios", "03 - Datos de Entrada por Fases.xlsx",
)
RUTA_SALIDA_DEFECTO = os.path.join(os.path.dirname(__file__), "Instances", "colegio_real.json")

HOJA = "Datos_Entrada"


# ---------------------------------------------------------------------------
# Paso 1: partir la hoja en bloques (título "FASE N · Familia" -> filas)
# ---------------------------------------------------------------------------

def leer_bloques(ruta_excel: str) -> dict:
    """{familia: (headers, [filas])} — parseo genérico por posición, sin
    hardcodear números de fila (para que siga funcionando si se regenera
    el Excel de Fases con más/menos filas)."""
    wb = openpyxl.load_workbook(ruta_excel, data_only=True)
    ws = wb[HOJA]

    titulos = []  # (fila, familia)
    for r in range(1, ws.max_row + 1):
        v = ws.cell(row=r, column=1).value
        if v and str(v).startswith("FASE "):
            # "FASE 1 · Periodos (...)   —   Restricciones: RLE.05"
            # OJO: el nombre de familia puede contener su propio " — "
            # (ej. "Carga curricular — Asignaturas regulares"), así que no
            # se puede cortar en el primer "—": se ancla en "Restricciones:",
            # que es único y siempre está al final del título.
            resto = str(v).split("·", 1)[1]
            familia = resto.rsplit("Restricciones:", 1)[0].strip()
            familia = familia.rstrip("—").strip()
            titulos.append((r, familia))

    bloques = {}
    for i, (fila_titulo, familia) in enumerate(titulos):
        fila = fila_titulo + 1
        # ¿Nota? (solo columna A con texto, resto vacío)
        valores = [ws.cell(row=fila, column=c).value for c in range(1, 6)]
        if valores[0] and all(v is None for v in valores[1:]):
            fila += 1  # saltar la nota
        headers = [ws.cell(row=fila, column=c).value for c in range(1, ws.max_column + 1)]
        headers = [h for h in headers if h is not None]
        n_cols = len(headers)
        fila += 1

        filas = []
        while fila <= ws.max_row:
            valores = [ws.cell(row=fila, column=c).value for c in range(1, n_cols + 1)]
            if all(v is None for v in valores):
                break
            filas.append(valores)
            fila += 1

        bloques[familia] = (headers, filas)

    return bloques


def _col(headers, filas, nombre):
    idx = headers.index(nombre)
    return [f[idx] for f in filas]


def _normalizar(texto):
    """El Excel fuente mezcla 'º' (ordinal masculino, U+00BA) y '°' (grado,
    U+00B0) para lo mismo según la hoja de origen (ej. Cursos usa 'º',
    Organización_cursos y Cargas_curriculares usan '°') — se normaliza a
    '°' para que los cruces por nombre de nivel/curso no fallen."""
    if texto is None:
        return texto
    return str(texto).replace("º", "°").strip()


# ---------------------------------------------------------------------------
# Paso 2: construir la Instancia a partir de los bloques
# ---------------------------------------------------------------------------

def _minutos(hhmm: str) -> int:
    h, m = str(hhmm).split(":")
    return int(h) * 60 + int(m)


def _grupo_simultaneidad(codigo_agrupamiento: str, asignatura: str, modalidad: str) -> str:
    """Clave real de simultaneidad (RCP.03/04/05): en Optativas, TODAS las
    secciones de un agrupamiento son simultáneas entre sí (RCP.03 punto 2).
    En Electiva/Plan Diferenciado, el dato real usa un prefijo "G<n>" DENTRO
    del nombre de la asignatura (ej. "Plan diferenciado G1 - Filosofía",
    "Minor - G2 - Drama Time") para marcar qué ofertas son simultáneas entre
    sí — grupos G distintos del mismo agrupamiento NO tienen por qué
    coincidir en el tiempo (ver instancia.OfertaNoRegular)."""
    if modalidad == "Optativa":
        return codigo_agrupamiento
    m = re.search(r"\bG(\d+)\b", asignatura)
    if m:
        return f"{codigo_agrupamiento}-G{m.group(1)}"
    return codigo_agrupamiento


def construir_instancia(bloques: dict):
    avisos = []
    DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]

    # ---- Periodos (Fase 1) ----
    headers, filas = bloques["Periodos (bloques horarios del día)"]
    periodos = []
    ordenes_no_viernes = set()
    ordenes_colacion_docente = set()  # orden -> "Posible colación" en la Observación del propio período
    inicio_abs_min = {}  # orden -> minuto absoluto de inicio (desde la hora de reloj real del Excel)
    for row in filas:
        d = dict(zip(headers, row))
        inicio_abs_min[int(d["Orden"])] = _minutos(d["Inicio"])
        tipo_original = d["Tipo de segmento"]
        observacion = str(d.get("Observación") or "")
        if "colación" in observacion.lower() or "colacion" in observacion.lower():
            # Ej. "Posible colación de lunes a jueves" en Bloque 7/Bloque 8
            # (orden 10/11) — dato real y explícito de qué bloques admiten
            # colación docente, distinto del "cualquier bloque de clase
            # sirve" que se asumía antes (decisión de equipo, 22-ago-2026).
            ordenes_colacion_docente.add(int(d["Orden"]))
        if tipo_original == "Período lectivo":
            tipo = "clase"
        elif tipo_original == "Recreo":
            tipo = "recreo"
        elif tipo_original == "Actividad especial" and "jefe" in observacion.lower():
            # Bloque 0: "Hora de curso con profesor(a) jefe(a)" — el
            # equivalente real de "Orientación" (RLE.08, ver
            # solverImplementacion.md §2.6). Se modela como su propio tipo
            # ("jefatura", no "clase") para que quede fuera del pool de
            # Nivel 2 (ningún otro docente/asignatura puede ubicarse ahí) —
            # la asignación al jefe es determinística, ver construccion.py.
            tipo = "jefatura"
        else:
            # Cualquier otra "Actividad especial" que NO mencione al
            # profesor jefe — todavía no se modela; se excluye en vez de
            # adivinar de qué se trata.
            avisos.append(
                f"Periodo '{d['Nombre']}' (orden {d['Orden']}, tipo "
                f"'{tipo_original}') no se incluyó — todavía no se modela "
                f"esa actividad."
            )
            continue
        periodos.append(Periodo(
            orden=int(d["Orden"]), tipo=tipo, nombre=d["Nombre"],
            duracion_min=int(d["Duración (min)"]),
        ))
        if str(d.get("Clases viernes", "Sí")).strip().lower() != "sí":
            ordenes_no_viernes.add(int(d["Orden"]))

    ordenes_clase = [p.orden for p in periodos if p.tipo == "clase"]
    # "Bloque N" es la numeración PROPIA del colegio (solo cuenta períodos
    # de clase, ver hoja "Periodos" — columna "Nombre") — DISTINTA del
    # `orden` interno, que también numera Jefatura y los recreos y por eso
    # queda corrido (ej. "Bloque 7" real es orden=10, no orden=7). Cualquier
    # dato de origen que refiera bloques por ese nombre ("Bloques permitidos
    # para colación", etc.) hay que traducirlo con este mapa, nunca usar el
    # número crudo directo como si fuera `orden`.
    orden_por_nombre_bloque = {p.nombre: p.orden for p in periodos if p.tipo == "clase"}

    # ---- Cursos (Fase 1) ----
    headers, filas = bloques["Cursos (curso-paralelo)"]
    cursos_nivel = {}   # codigo -> nivel (texto tal cual, ej "1º medio")
    cursos_nombre = {}  # codigo -> nombre completo
    for row in filas:
        d = dict(zip(headers, row))
        cursos_nivel[d["Código (derivado)"]] = _normalizar(d["Nivel"])
        cursos_nombre[d["Código (derivado)"]] = _normalizar(d["Nombre completo del curso"])

    # ---- Organización del curso por día (Fase 4) — por NIVEL, se replica a cada paralelo ----
    headers, filas = bloques["Organización del curso por día (topes y colación estudiantil)"]
    org_por_nivel = {}  # nivel -> {dia: {"max": int, "requiere_colacion": bool}}
    bloques_colacion_est = set()
    for row in filas:
        d = dict(zip(headers, row))
        nivel = _normalizar(d["Nivel"])
        dia = d["Día"]
        org_por_nivel.setdefault(nivel, {})[dia] = {
            "max": int(d["Máximo de bloques de clases"]),
            "requiere_colacion": str(d["Requiere colación estudiantil"]).strip().lower() == "sí",
        }
        valor_bloques = d.get("Bloques permitidos para colación")
        if valor_bloques not in (None, ""):
            if isinstance(valor_bloques, float) and not valor_bloques.is_integer():
                # Ej. 7.8 casi seguro es "Bloque 7 y Bloque 8" mal capturado
                # por Excel (coma de lista leída como separador decimal).
                entero, frac = str(valor_bloques).split(".")
                numeros_bloque = {int(entero), int(frac)}
                avisos.append(
                    f"'Bloques permitidos para colación' = {valor_bloques} en "
                    f"Organización_cursos ({nivel}, {dia}) se interpretó como "
                    f"'Bloque {entero}' y 'Bloque {frac}' — revisar dato de origen, "
                    f"parece una lista '{entero},{frac}' mal leída como decimal."
                )
            else:
                numeros_bloque = {int(valor_bloques)}
            # BUG REAL corregido acá (agosto 2026): estos números refieren a
            # "Bloque N" (numeración propia del colegio, ver comentario en
            # `orden_por_nombre_bloque` más arriba) — antes se usaban
            # DIRECTO como si fueran `orden`, lo que hacía que RJE.02
            # terminara reservando el Recreo 2 (orden=7) en vez del bloque
            # de almuerzo real ("Bloque 7" = orden=10). Se traduce por
            # nombre acá.
            for n in numeros_bloque:
                orden_real = orden_por_nombre_bloque.get(f"Bloque {n}")
                if orden_real is None:
                    avisos.append(
                        f"'Bloques permitidos para colación' en Organización_cursos "
                        f"({nivel}, {dia}): no existe 'Bloque {n}' entre los "
                        f"períodos de clase — se ignora ese valor."
                    )
                    continue
                bloques_colacion_est.add(orden_real)

    cursos = {}
    for codigo, nivel in cursos_nivel.items():
        org_nivel = org_por_nivel.get(nivel, {})
        max_bloques_dia = {dia: org_nivel.get(dia, {}).get("max", len(ordenes_clase)) for dia in DIAS}
        requiere_colacion_est = {dia: org_nivel.get(dia, {}).get("requiere_colacion", False) for dia in DIAS}
        cursos[codigo] = Curso(codigo, cursos_nombre[codigo], max_bloques_dia, requiere_colacion_est)
        if nivel not in org_por_nivel:
            avisos.append(f"Curso {codigo}: no hay 'Organización_cursos' para el nivel '{nivel}'.")

    # ---- Docentes + Disponibilidad (Fase 1 + Fase 3) ----
    headers, filas = bloques["Docentes"]
    nombres_docentes = _col(headers, filas, "Nombre docente")

    headers, filas = bloques["Disponibilidad docente (ventanas por día)"]
    ventanas_por_docente = {}
    for row in filas:
        d = dict(zip(headers, row))
        ventanas_por_docente.setdefault(d["Docente"], []).append(
            (d["Día"], d["Inicio"], d["Término"])
        )

    # ---- Jornada contractual (Fase 3) — RLD.01/02/05/06 ----
    jornada_por_docente = {}
    no_lectivas_por_docente = {}  # RLD.02/06 — n agregado semanal (jornada_laboral.py)
    if "Jornada contractual docente" in bloques:
        headers, filas = bloques["Jornada contractual docente"]
        for row in filas:
            d = dict(zip(headers, row))
            minutos = d.get("Minutos semanales")
            if minutos not in (None, ""):
                jornada_por_docente[d["Docente"]] = int(minutos)
            # "Total horas equivalentes" = horas cronológicas no lectivas ya
            # reconocidas por rol administrativo (Profesor Jefe + Jefe de
            # Depto.) — mismo criterio de unidad que "Horas semanales
            # (cronológicas)" -> "Minutos semanales" (×60), confirmado por
            # los propios datos (ej. 26h -> 1560min). Ver jornada_laboral.py
            # para cómo se usa (RLD.02/06, antes n=0 siempre).
            horas_equiv = d.get("Total horas equivalentes")
            if horas_equiv not in (None, ""):
                minutos_equiv = round(float(horas_equiv) * 60)
                if minutos_equiv > 0:
                    no_lectivas_por_docente[d["Docente"]] = minutos_equiv

    docentes = {}
    for nombre in nombres_docentes:
        disponibilidad = {}
        for dia, ini, fin in ventanas_por_docente.get(nombre, []):
            ini_m, fin_m = _minutos(ini), _minutos(fin)
            for orden in ordenes_clase:
                if dia == "Viernes" and orden in ordenes_no_viernes:
                    continue
                # El período está disponible si su horario de reloj real
                # (no un offset relativo) cae dentro de la ventana declarada.
                inicio_periodo = inicio_abs_min[orden]
                if ini_m <= inicio_periodo < fin_m:
                    disponibilidad[(dia, orden)] = True
        if not ventanas_por_docente.get(nombre):
            avisos.append(f"Docente '{nombre}': no tiene ninguna ventana de disponibilidad declarada.")
        if nombre not in jornada_por_docente:
            avisos.append(
                f"Docente '{nombre}': sin jornada contractual declarada — RLD.01/02/05/06 "
                f"no se verificarán para este docente."
            )
        docentes[nombre] = Docente(
            nombre, disponibilidad,
            jornada_contractual_min=jornada_por_docente.get(nombre),
            horas_no_lectivas_semanales_min=no_lectivas_por_docente.get(nombre),
        )

    # ---- Habilitaciones (Fase 2) ----
    headers, filas = bloques["Habilitaciones (docente × asignatura × nivel)"]
    habilitados_por_asig_nivel = {}  # (asignatura, nivel) -> [docentes]
    for row in filas:
        d = dict(zip(headers, row))
        nombre_docente = d["Docente"]
        if nombre_docente not in docentes:
            # Un nombre que no calza con ningún docente real de la hoja
            # "Docentes" pasaría igual la asignación en construccion.py (nada
            # ahí lo impide) y quedaría como un docente "fantasma": sin
            # disponibilidad que consultar (RLE.06 sin efecto para él),
            # nunca verificado en jornada laboral (RLD.01-06), e invisible en
            # las vistas/exportes por docente. Se omite y se avisa en vez de
            # dejarlo pasar en silencio.
            avisos.append(
                f"Habilitaciones: docente '{nombre_docente}' (asignatura "
                f"'{d['Asignatura']}', nivel '{d['Nivel autorizado']}') no está en la "
                f"lista de Docentes — se omite esa habilitación."
            )
            continue
        clave = (d["Asignatura"], d["Nivel autorizado"])
        habilitados_por_asig_nivel.setdefault(clave, []).append(nombre_docente)

    # ---- Carga curricular regular (Fase 4) ----
    headers, filas = bloques["Carga curricular — Asignaturas regulares"]
    cargas = []
    codigo_por_nombre_curso = {v: k for k, v in cursos_nombre.items()}
    for row in filas:
        d = dict(zip(headers, row))
        nombre_curso = _normalizar(d["Curso"])
        codigo = codigo_por_nombre_curso.get(nombre_curso)
        if codigo is None:
            avisos.append(f"Carga curricular para curso desconocido '{nombre_curso}' — se omite.")
            continue
        nivel = cursos_nivel[codigo]
        asignatura = d["Asignatura"]
        habilitados = tuple(habilitados_por_asig_nivel.get((asignatura, nivel), []))
        docente_sugerido = d.get("Docente solución inicial")
        if not habilitados:
            # Sin habilitación formal registrada: se usa el docente de la
            # solución inicial como único habilitado, y se avisa — es una
            # suposición, no un dato confirmado.
            if docente_sugerido and docente_sugerido not in docentes:
                avisos.append(
                    f"'{asignatura}' en {nombre_curso}: el docente de la solución inicial "
                    f"('{docente_sugerido}') no está en la lista de Docentes — se ignora, "
                    f"queda SIN docente habilitado ni sugerido."
                )
                docente_sugerido = None
            if docente_sugerido:
                habilitados = (docente_sugerido,)
                avisos.append(
                    f"'{asignatura}' en {nombre_curso}: no hay fila de Habilitaciones para "
                    f"('{asignatura}', '{nivel}'); se usó el docente de la solución inicial "
                    f"('{docente_sugerido}') como único habilitado — revisar."
                )
            else:
                avisos.append(
                    f"'{asignatura}' en {nombre_curso}: SIN docente habilitado ni sugerido — "
                    f"esta carga quedará imposible de cubrir."
                )
        cargas.append(CargaCurricular(
            curso=codigo, asignatura=asignatura,
            bloques_semanales=int(d["Bloques semanales"]),
            habilitados=habilitados,
        ))

    # ---- Jefatura de curso (Fase 2) — RLE.08 ----
    jefatura = {}
    if "Jefatura de curso" in bloques:
        headers, filas = bloques["Jefatura de curso"]
        for row in filas:
            d = dict(zip(headers, row))
            jefatura[d["Curso (código)"]] = d["Docente"]
    for codigo in cursos:
        if codigo not in jefatura:
            avisos.append(f"Curso {codigo}: sin profesor jefe declarado — RLE.08 no aplica para 'Jefatura'/'Orientación' ahí.")

    # RLE.08 real ('Jefatura', Bloque 0, solverImplementacion.md §2.6): la asignación es
    # determinística e INCONDICIONAL (no depende de la disponibilidad
    # declarada del jefe — esa ventana describe horas para clases
    # REGULARES, un concepto distinto de la obligación de Jefatura; ver
    # construccion._asignaciones_jefatura). Solo se avisa si el jefe
    # declarado ni siquiera existe en la lista de Docentes.
    periodos_jef = [p for p in periodos if p.tipo == "jefatura"]
    if periodos_jef:
        for codigo, jefe in jefatura.items():
            if jefe not in docentes:
                avisos.append(
                    f"Curso {codigo}: el jefe declarado ('{jefe}') no está en la lista de "
                    f"Docentes — no se le podrá asignar 'Jefatura'."
                )

    # ---- Agrupamientos + Carga curricular no regular (Fase 5) — RCP.03/04/05 ----
    cursos_por_agrupamiento = {}
    if "Agrupamientos (Optativa / Electiva / Plan diferenciado)" in bloques:
        headers, filas = bloques["Agrupamientos (Optativa / Electiva / Plan diferenciado)"]
        for row in filas:
            d = dict(zip(headers, row))
            codigo_agr = d["Código agrupamiento"]
            nombre_curso_part = _normalizar(d["Curso participante"])
            codigo_curso = codigo_por_nombre_curso.get(nombre_curso_part)
            if codigo_curso is None:
                avisos.append(
                    f"Agrupamiento '{codigo_agr}': curso participante desconocido "
                    f"'{nombre_curso_part}' — se omite esa fila."
                )
                continue
            cursos_por_agrupamiento.setdefault(codigo_agr, []).append(codigo_curso)

    ofertas_no_regulares = []
    if "Carga curricular — Optativa / Electiva / Plan diferenciado" in bloques:
        headers, filas = bloques["Carga curricular — Optativa / Electiva / Plan diferenciado"]
        for row in filas:
            d = dict(zip(headers, row))
            codigo_agr = d["Agrupamiento"]
            modalidad = d["Modalidad"]
            asignatura = d["Asignatura"]
            seccion = d["Sección"]
            docente = d.get("Docente solución inicial")
            bloques_sem = d.get("Bloques semanales")

            cursos_agr = tuple(cursos_por_agrupamiento.get(codigo_agr, ()))
            if not cursos_agr:
                avisos.append(
                    f"Oferta no regular '{asignatura}' ({codigo_agr}, {seccion}): agrupamiento "
                    f"sin cursos participantes conocidos — se omite."
                )
                continue

            # RCP.03/04/05 — el documento formal acota cada modalidad a un
            # rango de niveles: Optativa a 1°/2° medio (RCP.03), Electiva y
            # Plan Diferenciado a 3°/4° medio (RCP.04/05). No hay ninguna
            # restricción documentada para "Electiva en 1°/2° medio" (los
            # "Minor" que trae el Excel real) — por decisión explícita no se
            # inventa una regla nueva para acomodarlos: si la modalidad no
            # corresponde al nivel que el documento le fija, la oferta queda
            # fuera de alcance y se omite (avisando), en vez de colarse como
            # demanda que ninguna restricción valida ni el modelo anticipa.
            niveles_agr = {cursos_nivel[c] for c in cursos_agr if c in cursos_nivel}
            NIVELES_1_2 = {"1° medio", "2° medio"}
            NIVELES_3_4 = {"3° medio", "4° medio"}
            alcance_por_modalidad = {
                "Optativa": ("RCP.03", NIVELES_1_2, "1°/2° medio"),
                "Electiva": ("RCP.04", NIVELES_3_4, "3°/4° medio"),
                "Plan diferenciado": ("RCP.05", NIVELES_3_4, "3°/4° medio"),
            }
            regla = alcance_por_modalidad.get(modalidad)
            if regla is not None:
                codigo_restriccion, niveles_esperados, etiqueta = regla
                if not niveles_agr <= niveles_esperados:
                    avisos.append(
                        f"Oferta no regular '{asignatura}' ({codigo_agr}, {seccion}): modalidad "
                        f"'{modalidad}' aplicada a {sorted(niveles_agr)}, fuera del alcance de "
                        f"{codigo_restriccion} ({etiqueta}) según el documento de restricciones "
                        f"— no está contemplada por ninguna restricción, se omite."
                    )
                    continue

            if not docente:
                avisos.append(
                    f"Oferta no regular '{asignatura}' ({codigo_agr}, {seccion}): sin docente "
                    f"asignado — se omite."
                )
                continue
            if docente not in docentes:
                avisos.append(
                    f"Oferta no regular '{asignatura}' ({codigo_agr}, {seccion}): docente "
                    f"'{docente}' no está en la lista de Docentes — se omite."
                )
                continue
            if bloques_sem in (None, ""):
                avisos.append(
                    f"Oferta no regular '{asignatura}' ({codigo_agr}, {seccion}): sin bloques "
                    f"semanales — se omite."
                )
                continue

            # RLE.07 — habilitación del docente asignado. La hoja
            # "Habilitaciones (docente × asignatura × nivel)" SÍ cubre
            # Optativa/Electiva/Plan Diferenciado (no solo asignaturas
            # regulares) — se cruza acá por cada nivel de los cursos
            # participantes, igual que ya se hace para carga regular.
            # (niveles_agr ya se calculó arriba, al validar alcance RCP.03-05)
            habilitados = tuple(sorted({
                d for nivel in niveles_agr
                for d in habilitados_por_asig_nivel.get((asignatura, nivel), [])
            }))
            if habilitados and docente not in habilitados:
                avisos.append(
                    f"Oferta no regular '{asignatura}' ({codigo_agr}, {seccion}): el docente "
                    f"asignado ('{docente}') no figura en Habilitaciones para "
                    f"{sorted(niveles_agr)} (habilitados: {list(habilitados)}) — revisar."
                )
            elif not habilitados:
                avisos.append(
                    f"Oferta no regular '{asignatura}' ({codigo_agr}, {seccion}): sin fila de "
                    f"Habilitaciones para {sorted(niveles_agr)} — no se puede validar RLE.07 "
                    f"para esta oferta."
                )

            grupo = _grupo_simultaneidad(codigo_agr, asignatura, modalidad)
            ofertas_no_regulares.append(OfertaNoRegular(
                agrupamiento=codigo_agr, grupo_simultaneidad=grupo, modalidad=modalidad,
                cursos=cursos_agr, asignatura=asignatura, seccion=seccion, docente=docente,
                bloques_semanales=int(bloques_sem), habilitados=habilitados,
            ))

    # Todas las secciones de un mismo grupo de simultaneidad deben pedir la
    # misma carga semanal (ocurren en los mismos bloques) — si el Excel trae
    # valores distintos, avisar en vez de que construir_nodos_franja
    # (construccion.py) tome en silencio la mayor y sobre-asigne horas a la
    # sección más liviana.
    cargas_por_grupo: Dict[str, set] = {}
    for oferta in ofertas_no_regulares:
        cargas_por_grupo.setdefault(oferta.grupo_simultaneidad, set()).add(oferta.bloques_semanales)
    for grupo, cargas_declaradas in cargas_por_grupo.items():
        if len(cargas_declaradas) > 1:
            avisos.append(
                f"Grupo de simultaneidad '{grupo}': secciones con bloques semanales "
                f"distintos {sorted(cargas_declaradas)} — revisar 'Carga curricular — "
                f"Optativa / Electiva / Plan diferenciado' en el Excel."
            )

    # ---- Asignaciones fijas exógenas ("Minor") — decisión de equipo/profesor
    # guía, 23-ago-2026: los "Minor" (Electiva aplicada a 1°/2° medio, fuera
    # del alcance que RCP.04 le fija al documento) no se excluyen del todo
    # (eso les quitaría horas curriculares reales — "no se cumplen las horas
    # mínimas") ni se dejan como una franja normal que el solver decida
    # dónde poner. Se fijan exógenamente con el día/bloque/docente real que
    # ya trae la hoja "Horario actual" (la "solución inicial") — mismo
    # patrón que Jefatura, pero con (día,bloque) específicos.
    asignaciones_fijas = []
    hoja_horario_actual = "Horario actual — Enseñanza Media (referencia, no es dato de entrada)"
    if hoja_horario_actual in bloques:
        headers, filas = bloques[hoja_horario_actual]
        for row in filas:
            d = dict(zip(headers, row))
            asignatura_o_actividad = str(d.get("Asignatura o actividad") or "").strip()
            if "Minor" not in asignatura_o_actividad:
                continue
            cursos_agr = tuple(c for c in str(d["Curso o agrupamiento"]).split("-") if c in cursos)
            if not cursos_agr:
                avisos.append(
                    f"Asignación fija 'Minor' ({asignatura_o_actividad}, {d['Día']}, "
                    f"Bloque {d['Bloque']}): '{d['Curso o agrupamiento']}' no matchea "
                    f"ningún curso conocido — se omite."
                )
                continue
            orden_real = orden_por_nombre_bloque.get(f"Bloque {d['Bloque']}")
            if orden_real is None:
                avisos.append(
                    f"Asignación fija 'Minor' ({asignatura_o_actividad}, {d['Día']}): "
                    f"'Bloque {d['Bloque']}' no es un período de clase real — se omite."
                )
                continue
            docente_fijo = d.get("Docente")
            if not docente_fijo or docente_fijo not in docentes:
                avisos.append(
                    f"Asignación fija 'Minor' ({asignatura_o_actividad}, {d['Día']}, "
                    f"Bloque {d['Bloque']}): docente '{docente_fijo}' no está en la lista "
                    f"de Docentes — se omite."
                )
                continue
            asignaciones_fijas.append(AsignacionFija(
                cursos=cursos_agr, dia=d["Día"], orden=orden_real,
                asignatura=asignatura_o_actividad, docente=docente_fijo,
            ))
    else:
        avisos.append(
            "Asignaciones fijas ('Minor'): no se encontró la hoja 'Horario actual' en el "
            "Excel — los Minor no se modelan de ninguna forma (ni fijos, ni como franja)."
        )

    instancia = Instancia(
        dias=DIAS,
        periodos=periodos,
        docentes=docentes,
        cursos=cursos,
        cargas=cargas,
        jefatura=jefatura,
        ofertas_no_regulares=ofertas_no_regulares,
        asignaciones_fijas=tuple(asignaciones_fijas),
        periodos_colacion_doc=tuple(sorted(ordenes_colacion_docente)) if ordenes_colacion_docente else tuple(ordenes_clase),
        periodos_colacion_est=tuple(sorted(bloques_colacion_est)),
    )
    if ordenes_colacion_docente:
        avisos.append(
            f"periodos_colacion_doc: tomado de la Observación 'Posible colación' en "
            f"Periodos (orden {sorted(ordenes_colacion_docente)}) — decisión de equipo, "
            f"22-ago-2026, reemplaza el supuesto anterior de 'cualquier bloque de clase sirve'."
        )
    else:
        avisos.append(
            "periodos_colacion_doc: el Excel de Fases no trae un dato explícito (ninguna "
            "Observación de Periodos menciona 'colación') de qué bloques están habilitados "
            "para colación docente; se asumió 'cualquier bloque de clase sirve'. Ajustar si "
            "el colegio tiene una política distinta."
        )

    return instancia, avisos


# ---------------------------------------------------------------------------
# Paso 3: orquestar
# ---------------------------------------------------------------------------

def main(ruta_excel: str = RUTA_EXCEL_DEFECTO, ruta_salida: str = RUTA_SALIDA_DEFECTO):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    print(f"Leyendo bloques de: {ruta_excel}")
    bloques = leer_bloques(ruta_excel)
    print(f"  {len(bloques)} bloques encontrados: {', '.join(bloques.keys())}\n")

    instancia, avisos = construir_instancia(bloques)

    print("=" * 78)
    print(" Avisos de la conversión (no bloquean el archivo, pero conviene revisarlos)")
    print("=" * 78)
    for a in avisos:
        print(f"  [WARN] {a}")
    if not avisos:
        print("  (ninguno)")

    print("\n" + "=" * 78)
    print(" Chequeo de factibilidad necesaria (pre-vuelo)")
    print("=" * 78)
    chequeo = chequeo_factibilidad_necesaria(instancia)
    if chequeo.ok:
        print("  OK")
    else:
        for p in chequeo.problemas:
            print(f"  [ERROR] {p}")

    guardar_instancia_json(
        instancia, ruta_salida,
        nombre="colegio_real",
        descripcion="Convertido desde '03 - Datos de Entrada por Fases.xlsx'.",
    )
    print(f"\nEscrito: {ruta_salida}")
    print(f"  {len(instancia.cursos)} cursos · {len(instancia.docentes)} docentes · "
          f"{len(instancia.cargas)} cargas · {len(instancia.dias)} días")


if __name__ == "__main__":
    main()
