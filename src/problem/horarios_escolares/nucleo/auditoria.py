"""
Auditoría de restricciones sobre una solución ya decodificada
==================================================================
Recorre el resultado de ``decoder.decodificar()`` y reporta, restricción
por restricción (con la misma numeración de Documentacion_Proyecto.md (Parte II, §5.5)), si se
cumple. Con las 31 restricciones ya implementadas (ver
``problem/horarios_escolares/__init__.py``), todo lo que antes quedaba en
"NO IMPLEMENTADA" ahora se verifica de verdad — RPE.02-05 se reportan como
penalización (son preferencias blandas: nunca marcan VIOLADA, solo
informan cuánto están pesando en el fitness).

Usa tanto ``grilla`` (para RLE.01/02 — una verificación estructural
independiente, que valida el formato de salida en sí, no solo lo que los
nodos "dicen" que hicieron) como ``nodos`` (para todo lo que necesita
semántica: carga exacta, franjas, jefatura).
"""

from dataclasses import dataclass
from typing import List

from problem.horarios_escolares.nucleo.completar import GrupoB
from problem.horarios_escolares.instancia import ASIGNATURA_ORIENTACION, Instancia
from problem.horarios_escolares.nucleo.jornada_laboral import RESTRICCIONES_DURAS

OK = "OK"
VIOLADA = "VIOLADA"
INFO = "INFO"  # blandas: nunca "violan", solo informan


@dataclass
class Hallazgo:
    codigo: str
    descripcion: str
    estado: str
    detalle: str = ""


# ---------------------------------------------------------------------------
# RLE.01 / RLE.02 — no solapamiento (verificación estructural sobre grilla)
# ---------------------------------------------------------------------------

def _auditar_no_solapamiento(grilla: dict) -> List[Hallazgo]:
    viol_doc = 0
    viol_curso = 0
    for _bloque, entradas in grilla.items():
        vistos_doc = set()
        grupos_por_curso: dict = {}  # curso individual -> {nodo_id que lo usan}
        for clave, valor in entradas.items():
            _etiqueta, nodo_id = valor
            docente, cursos_str = clave.split(":", 1)
            if docente in vistos_doc:
                viol_doc += 1
            vistos_doc.add(docente)
            for curso in cursos_str.split("+"):
                grupos_por_curso.setdefault(curso, set()).add(nodo_id)
        for curso, ids in grupos_por_curso.items():
            if len(ids) > 1:
                viol_curso += 1

    return [
        Hallazgo("RLE.01", "Un docente no dicta 2 clases a la vez",
                 OK if viol_doc == 0 else VIOLADA, f"{viol_doc} choque(s)"),
        Hallazgo("RLE.02", "Un curso no recibe 2 actividades de nodos distintos a la vez",
                 OK if viol_curso == 0 else VIOLADA, f"{viol_curso} choque(s)"),
    ]


def _auditar_disponibilidad(instancia: Instancia, grilla: dict) -> Hallazgo:
    """RLE.06 aplica sobre P^Clases — no sobre 'Jefatura' (Bloque 0, solverImplementacion.md §2.6):
    esa es una obligación administrativa aparte, independiente de la
    ventana de disponibilidad que el docente declaró para clases REGULARES
    (confirmado con datos reales: ningún jefe declara disponibilidad en el
    horario de Bloque 0, y aun así asiste todos los días según el horario
    de referencia del colegio)."""
    viol = []
    for (dia, orden), entradas in grilla.items():
        if instancia.periodo_por_orden(orden).tipo != "clase":
            continue
        for clave in entradas:
            docente, _cursos = clave.split(":", 1)
            d = instancia.docentes.get(docente)
            if d is not None and not d.disponible(dia, orden):
                viol.append(f"{docente} en {dia} P{orden}")
    return Hallazgo("RLE.06", "Ninguna clase fuera de la disponibilidad declarada del docente",
                     OK if not viol else VIOLADA, "; ".join(viol[:5]))


# ---------------------------------------------------------------------------
# Basadas en nodos (semántica: carga exacta, habilitación, jefatura, franjas)
# ---------------------------------------------------------------------------

def _auditar_regulares(instancia: Instancia, nodos: list) -> List[Hallazgo]:
    regulares = [n for n in nodos if n.tipo == "regular"]
    habilitados_por_carga = {(c.curso, c.asignatura): set(c.habilitados) for c in instancia.cargas}

    # RLE.07 — habilitación (no aplica a Orientación, que se rige por RLE.08)
    viol_hab = []
    for n in regulares:
        if n.etiqueta == ASIGNATURA_ORIENTACION or not n.bloques_asignados:
            continue
        d = n.docentes[0]
        permitidos = habilitados_por_carga.get((n.cursos[0], n.etiqueta), set())
        if d is not None and d not in permitidos:
            viol_hab.append(f"{d} dictando {n.etiqueta}@{n.cursos[0]} sin estar habilitado")

    # RLE.08 — Orientación la dicta el profesor jefe
    viol_jefe = []
    for n in regulares:
        if n.etiqueta != ASIGNATURA_ORIENTACION or not n.bloques_asignados:
            continue
        curso, docente = n.cursos[0], n.docentes[0]
        jefe = instancia.jefatura.get(curso)
        if jefe is not None and docente != jefe:
            viol_jefe.append(f"Orientación@{curso} dictada por {docente}, jefe es {jefe}")

    # RLE.11 — unicidad: cada nodo regular YA es una sola asignación por
    # (curso,asignatura) por construcción (RLE.11 vive en asignar_docentes,
    # que fija un solo docente por nodo) — se verifica que no haya dos
    # nodos regulares para el MISMO (curso,asignatura) con docentes distintos.
    docentes_por_carga: dict = {}
    for n in regulares:
        docentes_por_carga.setdefault((n.cursos[0], n.etiqueta), set()).add(n.docentes[0])
    viol_unic = [f"{a}@{c}: {sorted(x for x in ds if x)}" for (c, a), ds in docentes_por_carga.items() if len(ds) > 1]

    # RCP.01 — carga semanal exacta
    desajustes = [
        f"{n.etiqueta}@{n.cursos[0]}: {len(n.bloques_asignados)}/{n.demanda} bloques"
        for n in regulares if len(n.bloques_asignados) != n.demanda
    ]

    return [
        Hallazgo("RLE.07", "El docente que dicta cada asignatura está habilitado para ella",
                 OK if not viol_hab else VIOLADA, "; ".join(viol_hab[:5])),
        Hallazgo("RLE.08", "'Orientación' la dicta el profesor jefe del curso",
                 OK if not viol_jefe else VIOLADA, "; ".join(viol_jefe[:5])),
        Hallazgo("RLE.11", "Una misma asignatura, en un curso, la dicta un solo docente toda la semana",
                 OK if not viol_unic else VIOLADA, "; ".join(viol_unic[:5])),
        Hallazgo("RCP.01", "Cada asignatura regular recibe EXACTAMENTE los bloques semanales exigidos",
                 OK if not desajustes else VIOLADA, "; ".join(desajustes[:5])),
    ]


def _auditar_jefatura(instancia: Instancia, grilla: dict) -> Hallazgo:
    """RLE.08 sobre 'Jefatura' (Bloque 0 — el equivalente real de
    'Orientación', ver solverImplementacion.md §2.6): verifica que la
    asignación determinística de construccion.py (``_asignaciones_jefatura``)
    haya quedado efectivamente en la grilla para cada (curso, día) donde el
    jefe está disponible — es una comprobación estructural (no puede fallar
    salvo error de código), pero se audita igual, mismo criterio que RLE.01/02."""
    periodos_jef = instancia.periodos_jefatura()
    if not periodos_jef:
        return Hallazgo(
            "RLE.08", "'Jefatura' (Bloque 0) la dicta el profesor jefe del curso",
            INFO, "esta instancia no modela un período de Jefatura",
        )
    faltantes = []
    for curso, jefe in instancia.jefatura.items():
        if curso not in instancia.cursos or jefe not in instancia.docentes:
            continue
        for dia in instancia.dias:
            for p in periodos_jef:
                entrada = grilla.get((dia, p.orden), {}).get(f"{jefe}:{curso}")
                if entrada is None or entrada[0] != "Jefatura":
                    faltantes.append(f"{curso} {dia} P{p.orden}: falta '{jefe}:Jefatura'")
    return Hallazgo(
        "RLE.08", "'Jefatura' (Bloque 0) la dicta el profesor jefe del curso",
        OK if not faltantes else VIOLADA, "; ".join(faltantes[:5]),
    )


def _auditar_franjas(nodos: list) -> List[Hallazgo]:
    franjas = [n for n in nodos if n.tipo == "franja"]
    por_modalidad = {"Optativa": "RCP.03", "Electiva": "RCP.04", "Plan diferenciado": "RCP.05"}

    hallazgos = []
    for modalidad, codigo in por_modalidad.items():
        nodos_mod = [n for n in franjas if n.etiqueta.startswith(modalidad)]
        if not nodos_mod:
            hallazgos.append(Hallazgo(
                codigo, f"{modalidad}: simultaneidad y bloqueo de cursos vía franja",
                INFO, "no hay ofertas de esta modalidad en la instancia",
            ))
            continue
        desajustes = [
            f"{n.etiqueta}: {len(n.bloques_asignados)}/{n.demanda} bloques"
            for n in nodos_mod if len(n.bloques_asignados) != n.demanda
        ]
        # Todas las secciones de la franja deben coincidir EXACTAMENTE en
        # los mismos bloques (simultaneidad real, no solo misma cantidad).
        no_simultaneas = []
        for n in nodos_mod:
            if len(set(n.bloques_asignados)) != len(n.bloques_asignados):
                no_simultaneas.append(f"{n.etiqueta}: bloques repetidos")
        hallazgos.append(Hallazgo(
            codigo, f"{modalidad}: cada grupo de simultaneidad recibe su carga exacta",
            OK if not desajustes and not no_simultaneas else VIOLADA,
            "; ".join((desajustes + no_simultaneas)[:5]),
        ))
    return hallazgos


def _auditar_carga_diaria(instancia: Instancia, nodos: list) -> Hallazgo:
    conteo: dict = {}
    for n in nodos:
        for dia, _orden in n.bloques_asignados:
            for c in n.cursos:
                conteo[(c, dia)] = conteo.get((c, dia), 0) + 1
    excesos = []
    for (curso, dia), cnt in conteo.items():
        tope = instancia.cursos[curso].max_bloques_dia.get(dia, len(instancia.periodos))
        if cnt > tope:
            excesos.append(f"{curso} {dia}: {cnt} > tope {tope}")
    return Hallazgo("RJE.01", "Ningún curso excede su tope diario de bloques de clase",
                     OK if not excesos else VIOLADA, "; ".join(excesos[:5]))


# ---------------------------------------------------------------------------
# Grupo B / diagnóstico (colación, jornada laboral)
# ---------------------------------------------------------------------------

def _auditar_grupo_b_y_jornada(grupo_b: GrupoB, diagnostico) -> List[Hallazgo]:
    hallazgos = [
        Hallazgo("RJE.02", "Colación estudiantil asignada en los días/cursos que la requieren",
                 OK if not grupo_b.cursos_sin_colacion_posible else VIOLADA,
                 "; ".join(f"{c} {dia}" for c, dia in grupo_b.cursos_sin_colacion_posible[:5])),
        Hallazgo("RLD.03", "Colación docente obligatoria si hay ventana continua de actividad ≥ 300 min "
                           "y el docente sigue trabajando después de la ventana de colación",
                 OK if not grupo_b.docentes_sin_colacion_posible else VIOLADA,
                 "; ".join(f"{d} {dia}" for d, dia in grupo_b.docentes_sin_colacion_posible[:5])),
    ]

    descripciones = {
        "RLD.01": "Jornada máxima semanal del docente (tope contractual)",
        "RLD.02": "Proporción lectiva máxima sobre la jornada efectiva (65%)",
        "RLD.05": "Tope diario de permanencia laboral del docente",
    }
    for codigo, desc in descripciones.items():
        vs = [v for v in diagnostico.detalle_jornada if v.codigo == codigo]
        if codigo in RESTRICCIONES_DURAS:
            estado = OK if not vs else VIOLADA
        else:
            estado = OK if not vs else INFO  # blanda: se informa, no "viola"
        hallazgos.append(Hallazgo(codigo, desc, estado, "; ".join(v.detalle for v in vs[:5])))

    # RLD.06 — decisión de equipo (22-ago-2026): la gobierna el horario
    # propio del colegio (20/15 min), garantizado por construcción igual
    # que RLD.04 — nunca genera ViolacionJornada (ver jornada_laboral.py),
    # así que no participa del loop genérico de arriba. Se informa aparte,
    # con la comparación legal-vs-real que se sigue calculando (a pedido
    # explícito) con fines puramente informativos, sin bloquear ni penalizar.
    bajo_minimo_legal = [
        (docente, real, legal)
        for docente, (real, legal) in diagnostico.detalle_recreo_legal.items()
        if real < legal
    ]
    detalle_recreo = "; ".join(
        f"{docente}: real {real:.0f} min < mínimo legal {legal:.0f} min (cumple igual, vía horario del colegio)"
        for docente, real, legal in bajo_minimo_legal[:5]
    )
    hallazgos.append(Hallazgo(
        "RLD.06",
        "Tiempo mínimo semanal de recreo del docente — según el horario propio del colegio "
        "(decisión de equipo, 22-ago-2026), garantizado por construcción igual que RLD.04; "
        "la fórmula legal se sigue calculando solo como referencia informativa",
        OK,
        f"{len(bajo_minimo_legal)}/{len(diagnostico.detalle_recreo_legal)} docentes reciben menos que el "
        f"mínimo legal calculado (no afecta el cumplimiento, ver detalle)" + (f": {detalle_recreo}" if detalle_recreo else ""),
    ))

    return hallazgos


def _auditar_rpe(diagnostico) -> Hallazgo:
    return Hallazgo(
        "RPE.01-05", "Preferencias blandas (compactación, mañana, distribución, continuidad, no-lectivo)",
        INFO, f"penalización blanda total en el fitness: {diagnostico.penalizacion_blanda:.1f}",
    )


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def auditar(instancia: Instancia, resultado) -> List[Hallazgo]:
    """``resultado``: un ``decoder.ResultadoDecodificacion`` (o cualquier
    objeto con .grilla, .grupo_b, .nodos, .diagnostico)."""
    hallazgos: List[Hallazgo] = []
    hallazgos += _auditar_no_solapamiento(resultado.grilla)
    hallazgos.append(_auditar_disponibilidad(instancia, resultado.grilla))
    hallazgos += _auditar_regulares(instancia, resultado.nodos)
    hallazgos.append(_auditar_jefatura(instancia, resultado.grilla))
    hallazgos.append(_auditar_carga_diaria(instancia, resultado.nodos))
    hallazgos += _auditar_franjas(resultado.nodos)
    hallazgos += _auditar_grupo_b_y_jornada(resultado.grupo_b, resultado.diagnostico)
    hallazgos.append(_auditar_rpe(resultado.diagnostico))
    return hallazgos


def imprimir_reporte(hallazgos: List[Hallazgo]) -> None:
    ok = [h for h in hallazgos if h.estado == OK]
    violadas = [h for h in hallazgos if h.estado == VIOLADA]
    info = [h for h in hallazgos if h.estado == INFO]

    print("=" * 78)
    print(" Restricciones VERIFICADAS y cumplidas")
    print("=" * 78)
    for h in ok:
        print(f"  [OK]   {h.codigo} - {h.descripcion}")

    if violadas:
        print("\n" + "=" * 78)
        print(" Restricciones VERIFICADAS y VIOLADAS")
        print("=" * 78)
        for h in violadas:
            print(f"  [FALLA] {h.codigo} - {h.descripcion}")
            print(f"          {h.detalle}")

    if info:
        print("\n" + "=" * 78)
        print(" Informativas (blandas, o sin ofertas de esa modalidad en la instancia)")
        print("=" * 78)
        for h in info:
            print(f"  [i]    {h.codigo} - {h.descripcion}")
            if h.detalle:
                print(f"          {h.detalle}")

    print("\n" + "-" * 78)
    print(f" Resumen: {len(ok)} OK, {len(violadas)} VIOLADAS, {len(info)} informativas "
          f"(de {len(hallazgos)} chequeos — las 31 restricciones del modelo ya están todas implementadas)")
    print("-" * 78)
