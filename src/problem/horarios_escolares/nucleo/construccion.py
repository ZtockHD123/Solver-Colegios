"""
Construcción de una grilla horaria — Nivel 1 (matching) + Nivel 2 (Dsatur)
============================================================================
Implementa la mecánica descrita en Documentacion_Proyecto.md (Parte III) §6.1, §6.3, §6.4:

    Nivel 1 — "¿quién dicta qué?": asignación tipo GAP, más restringido primero
              (menos docentes habilitados = se resuelve antes), con desempate
              por prioridad y balance de carga. RLE.08 fuerza el docente a
              el profesor jefe cuando la asignatura es "Orientación".
    Nivel 2 — "¿cuándo?": coloreo de grafos por grado de saturación (Dsatur).
              Nodo = una unidad curricular a ubicar en el tiempo — puede ser
              "regular" (un docente, un curso) o "franja" (RCP.03/04/05:
              varios docentes dictando secciones simultáneas, bloqueando a
              varios cursos-paralelo a la vez). Color = (día, período).
              Dos nodos comparten arista si comparten CUALQUIER docente
              (RLE.01) o CUALQUIER curso (RLE.02).

El vector de prioridades es genérico: un flotante en [0,1] por docente
(Nivel 1, solo para cargas regulares — las secciones no regulares ya traen
su docente fijado desde el dato de origen) seguido de un flotante en [0,1]
por nodo de Nivel 2 (tanto regulares como franjas). Ver ``decoder.py`` para
cómo se arma ese vector y se invoca este módulo.

Representación de la grilla de salida: cada entrada es
``grilla[(dia,orden)][f"{docente}:{curso}"] = (etiqueta, nodo_id)``. El
``nodo_id`` (no solo el texto) es lo que le permite a un auditor externo
(auditoria.py) distinguir "dos secciones de la MISMA franja, coexistiendo
a propósito" de "dos actividades de nodos distintos pisándose" — sin eso,
un curso con 2 secciones optativas simultáneas se vería como si tuviera
2 clases a la vez (falso positivo de RLE.02).

``_candidatos_validos`` además evita, mientras haya alternativa, colocar un
bloque que dejaría a un docente (RLD.03) o a un curso (RJE.02) sin ningún
hueco para colación — Nivel 2.5 (completar.py) no puede reparar eso
después sin romper RCP.01. Ver el docstring de ``_candidatos_validos`` para
el detalle.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from problem.horarios_escolares.instancia import (
    ASIGNATURA_ORIENTACION,
    CargaCurricular,
    Instancia,
)


@dataclass
class Nodo:
    """Una unidad curricular a ubicar en el tiempo.

    - Regular: ``cursos`` y ``docentes`` son 1-tuplas.
    - Franja (Optativa/Electiva/Diferenciado): ``cursos`` son todos los
      curso-paralelo que bloquea el agrupamiento; ``docentes`` son todos
      los docentes de todas las secciones simultáneas; ``secciones`` trae
      el detalle (asignatura, sección, docente) para poder reconstruir la
      grilla con la sección real de cada uno.
    """

    id: int
    tipo: str  # "regular" | "franja"
    cursos: Tuple[str, ...]
    docentes: Tuple[Optional[str], ...]
    demanda: int
    etiqueta: str
    secciones: Tuple[Tuple[str, str, str], ...] = ()  # (asignatura, seccion, docente) — solo franjas
    bloques_asignados: List[Tuple[str, int]] = field(default_factory=list)

    def satisfecho(self) -> bool:
        return len(self.bloques_asignados) >= self.demanda


@dataclass
class ResultadoConstruccion:
    nodos: List[Nodo]
    grilla: dict                                          # (dia,orden) -> {"docente:curso": (etiqueta, nodo_id)}
    ocupacion_curso: Dict[Tuple[str, str, int], bool]      # (curso,dia,orden) -> ocupado
    ocupacion_docente: Dict[Tuple[str, str, int], str]     # (docente,dia,orden) -> etiqueta
    bloques_sin_ubicar: int


# ---------------------------------------------------------------------------
# Nivel 1 — Asignación docente (GAP greedy, más restringido primero)
# ---------------------------------------------------------------------------

def asignar_docentes(instancia: Instancia, prioridad_docente: Dict[str, float]) -> List[Nodo]:
    """
    Resuelve "¿quién dicta qué?" para las asignaturas REGULARES (RLE.07,
    RLE.11; RLE.08 para "Orientación"). Las secciones no regulares
    (Optativa/Electiva/Diferenciado) ya traen su docente fijado desde el
    dato de origen — ver ``construir_nodos_franja``.

    RLD.02 (proporción lectiva ≤ psi × jornada contractual, hoy 65%) —
    hallazgo real, 26-ago-2026: un docente de dedicación parcial con una
    sección de franja fija pesada respecto a su propia jornada (ej. Camilo
    Aguilera, jornada_contractual_min=720, con 6 bloques/semana ya fijos en
    "Plan diferenciado G3 - Filosofía Política") puede terminar recibiendo,
    además, MÁS carga regular (ej. Filosofía) de la que su jornada permite
    — confirmado en una corrida real de SBOA: quedó en 540 min lectivos
    contra un tope de 468 min (65% de su contrato), RLD.02 violada. El
    balance por cantidad de bloques (``carga_actual`` más abajo) NO evita
    esto por sí solo: pondera bloques crudos, no proporción de jornada, así
    que a un docente de dedicación parcial y a uno de jornada completa con
    la MISMA franja fija (ej. Camilo y Daisy Aguirre, ambos con 6 bloques
    en la misma "Filosofía Política") el balance los trata como
    igualmente "cargados", aunque para Camilo esos 6 bloques sean una
    fracción de su jornada mucho mayor que para Daisy
    (jornada_contractual_min=1920). Por eso, ANTES del balance por
    bloques, se descartan los candidatos para los que esta carga haría
    superar psi × jornada_contractual_min — a menos que ninguno la cumpla
    (ahí se deja la lista completa: es una limitación real de dotación
    docente, no algo que Nivel 1 pueda arreglar solo)."""
    minutos_por_bloque = instancia.minutos_hora_pedagogica or 45
    lectivo_comprometido_min: Dict[str, float] = {}
    for oferta in instancia.ofertas_no_regulares:
        lectivo_comprometido_min[oferta.docente] = (
            lectivo_comprometido_min.get(oferta.docente, 0) + oferta.bloques_semanales * minutos_por_bloque
        )
    for af in instancia.asignaciones_fijas:
        lectivo_comprometido_min[af.docente] = lectivo_comprometido_min.get(af.docente, 0) + minutos_por_bloque

    def _cabe_en_jornada(d: str, bloques_nuevos: int) -> bool:
        docente_obj = instancia.docentes.get(d)
        contractual = docente_obj.jornada_contractual_min if docente_obj else None
        if not contractual:
            return True  # sin dato contractual, no hay contra qué filtrar
        proyectado = lectivo_comprometido_min.get(d, 0) + bloques_nuevos * minutos_por_bloque
        return proyectado <= instancia.psi_proporcion_lectiva * contractual

    carga_actual: Dict[str, int] = {d: 0 for d in instancia.docentes}
    orden_cargas = sorted(
        enumerate(instancia.cargas),
        key=lambda t: (len(t[1].habilitados), t[0]),
    )

    nodos: List[Nodo] = []
    for idx, carga in orden_cargas:
        candidatos = carga.habilitados
        if carga.asignatura == ASIGNATURA_ORIENTACION and carga.curso in instancia.jefatura:
            # RLE.08: la dicta el profesor jefe del curso, sin excepción.
            candidatos = (instancia.jefatura[carga.curso],)
        else:
            # RLD.02: descarta candidatos que esta carga haría superar su
            # 65% de jornada — salvo que ninguno la cumpla (limitación real
            # de dotación, no algo que Nivel 1 pueda resolver por su cuenta).
            candidatos_que_caben = tuple(d for d in candidatos if _cabe_en_jornada(d, carga.bloques_semanales))
            if candidatos_que_caben:
                candidatos = candidatos_que_caben

        mejor_docente, mejor_score = None, float("-inf")
        for d in candidatos:
            score = prioridad_docente.get(d, 0.5) - 0.15 * carga_actual.get(d, 0)
            if score > mejor_score:
                mejor_docente, mejor_score = d, score

        if mejor_docente is not None:
            carga_actual[mejor_docente] += carga.bloques_semanales
            lectivo_comprometido_min[mejor_docente] = (
                lectivo_comprometido_min.get(mejor_docente, 0) + carga.bloques_semanales * minutos_por_bloque
            )

        nodos.append(Nodo(
            id=idx, tipo="regular",
            cursos=(carga.curso,), docentes=(mejor_docente,),
            demanda=carga.bloques_semanales, etiqueta=carga.asignatura,
        ))

    nodos.sort(key=lambda n: n.id)
    return nodos


# ---------------------------------------------------------------------------
# Nivel 1.5 — Nodos de franja (RCP.03/04/05): agrupar ofertas no regulares
# ---------------------------------------------------------------------------

def construir_nodos_franja(instancia: Instancia, id_inicial: int) -> List[Nodo]:
    """Agrupa ``instancia.ofertas_no_regulares`` por ``grupo_simultaneidad``:
    todas las secciones del mismo grupo comparten UNA sola franja horaria
    (RCP.03 punto 2 / RCP.04 / RCP.05). Grupos distintos del mismo
    agrupamiento "crudo" (ej. Plan Diferenciado G1 vs G2) NO tienen por qué
    coincidir en el tiempo — quedan como nodos independientes."""
    por_grupo: Dict[str, List] = {}
    for oferta in instancia.ofertas_no_regulares:
        por_grupo.setdefault(oferta.grupo_simultaneidad, []).append(oferta)

    nodos = []
    siguiente_id = id_inicial
    for grupo, ofertas in por_grupo.items():
        cursos = ofertas[0].cursos
        modalidad = ofertas[0].modalidad
        demandas = {o.bloques_semanales for o in ofertas}
        demanda = max(demandas)  # todas deberían coincidir; si no, se toma la mayor (ver aviso en el conversor)
        docentes = tuple(o.docente for o in ofertas)
        secciones = tuple((o.asignatura, o.seccion, o.docente) for o in ofertas)
        etiqueta = f"{modalidad} ({grupo})"

        nodos.append(Nodo(
            id=siguiente_id, tipo="franja",
            cursos=cursos, docentes=docentes,
            demanda=demanda, etiqueta=etiqueta, secciones=secciones,
        ))
        siguiente_id += 1

    return nodos


# ---------------------------------------------------------------------------
# Nivel 2 — Coloreo Dsatur con codificación por prioridades
# ---------------------------------------------------------------------------

def _construir_adyacencias(nodos: List[Nodo]) -> Dict[int, set]:
    """Dos nodos conflictúan si comparten CUALQUIER docente (RLE.01) o
    CUALQUIER curso (RLE.02) — generaliza tanto para nodos regulares
    (1 docente, 1 curso) como para franjas (N docentes, N cursos)."""
    adj: Dict[int, set] = {n.id: set() for n in nodos}
    for i, a in enumerate(nodos):
        docentes_a = set(d for d in a.docentes if d is not None)
        cursos_a = set(a.cursos)
        for b in nodos[i + 1:]:
            docentes_b = set(d for d in b.docentes if d is not None)
            cursos_b = set(b.cursos)
            if (docentes_a & docentes_b) or (cursos_a & cursos_b):
                adj[a.id].add(b.id)
                adj[b.id].add(a.id)
    return adj


def _bloques_ocupados_por_vecinos(nodo: Nodo, nodos_por_id: Dict[int, Nodo], adj: Dict[int, set]) -> set:
    ocupados = set()
    for vid in adj[nodo.id]:
        ocupados.update(nodos_por_id[vid].bloques_asignados)
    return ocupados


def _tramo_si_se_agrega(
    instancia: Instancia,
    docente: str,
    dia: str,
    orden_nuevo: int,
    ocupacion_docente: Dict[Tuple[str, str, int], str],
) -> Tuple[float, List[int], set]:
    """Si se agregara ``(docente,dia,orden_nuevo)`` a lo que ``docente`` ya
    tiene ocupado ese día, retorna (duración_min, órdenes, ocupados_clase)
    del tramo CONTINUO de actividad que contendría a ``orden_nuevo`` —
    contando un recreo como activo si AMBOS bloques de clase que lo rodean
    quedarían ocupados (misma regla que RLD.04 / ``Instancia.es_intermedio``,
    aplicada aquí de forma anticipada sobre el estado parcial de construcción)."""
    ordenes = [p.orden for p in instancia.periodos]
    ocupados_clase = {o for o in ordenes if (docente, dia, o) in ocupacion_docente}
    ocupados_clase.add(orden_nuevo)

    activo: Dict[int, bool] = {}
    for idx, o in enumerate(ordenes):
        if instancia.periodo_por_orden(o).tipo == "clase":
            activo[o] = o in ocupados_clase
        else:
            antes = ordenes[idx - 1] if idx > 0 else None
            despues = ordenes[idx + 1] if idx < len(ordenes) - 1 else None
            activo[o] = bool(
                antes is not None and despues is not None
                and antes in ocupados_clase and despues in ocupados_clase
            )

    idx0 = ordenes.index(orden_nuevo)
    i = idx0
    while i > 0 and activo[ordenes[i - 1]]:
        i -= 1
    j = idx0
    while j < len(ordenes) - 1 and activo[ordenes[j + 1]]:
        j += 1
    tramo = ordenes[i:j + 1]
    duracion = sum(instancia.periodo_por_orden(o).duracion_min for o in tramo)
    return duracion, tramo, ocupados_clase


def _sellaria_racha_sin_colacion(
    instancia: Instancia,
    docente: str,
    dia: str,
    orden_nuevo: int,
    ocupacion_docente: Dict[Tuple[str, str, int], str],
) -> bool:
    """RLD.03: True si agregar este bloque dejaría a ``docente`` en una
    racha continua de actividad ≥ Θ (``theta_colacion_doc_min``) sin ningún
    período de esa racha todavía libre en ``periodos_colacion_doc`` — es
    decir, sin ningún hueco donde Nivel 2.5 (completar.py) pueda insertar
    la colación docente después. Evitar esto (mientras haya alternativa) es
    lo único que permite que la colación docente sea alcanzable en la
    práctica: una vez que una racha queda 100% ocupada, ya no hay bloque
    libre que 'liberar' para la colación (ver Documentacion_Proyecto.md (Parte II, §5.5), RLD.03,
    fórmula 1: una ventana con TODOS sus períodos activos exige que uno de
    ellos sea colación; un período naturalmente libre en la ventana ya
    interrumpe la continuidad y no exige nada)."""
    duracion, tramo, ocupados_clase = _tramo_si_se_agrega(instancia, docente, dia, orden_nuevo, ocupacion_docente)
    if duracion < instancia.theta_colacion_doc_min:
        return False
    docente_obj = instancia.docentes.get(docente)
    hay_hueco = any(
        o in instancia.periodos_colacion_doc
        and o not in ocupados_clase
        and (docente_obj is None or docente_obj.disponible(dia, o))
        for o in tramo
    )
    return not hay_hueco


def _candidatos_validos(
    instancia: Instancia,
    nodo: Nodo,
    ocupados_por_conflicto: set,
    ocupacion_curso_dia: Dict[Tuple[str, str], int],
    ocupacion_docente: Dict[Tuple[str, str, int], str],
    bloques_fijos: set = frozenset(),
    docentes_fijos: set = frozenset(),
) -> List[Tuple[str, int]]:
    """Bloques (dia,periodo) válidos para el próximo período de este nodo:
    no chocan con un vecino, TODOS sus docentes están disponibles (RLE.06),
    NINGUNO de sus cursos excede su tope diario (RJE.01), ninguno de sus
    cursos tiene ya una asignación FIJA exógena ahí, y ninguno de sus
    docentes está ocupado por esa misma asignación fija (``AsignacionFija`` —
    ej. "Minor", decisión de equipo 23-ago-2026: vive en un período tipo
    "clase" real, así que sí puede chocar con un nodo regular/franja — tanto
    en el curso como en el docente — a diferencia de Jefatura que vive en su
    propio tipo de período aparte).

    ``bloques_fijos``: set de ``(curso, dia, orden)`` ya ocupados por una
    asignación fija. ``docentes_fijos``: set de ``(docente, dia, orden)`` ya
    ocupados por una asignación fija (un docente de "Minor" puede además
    dictar clases regulares a OTROS cursos, así que hace falta bloquearlo
    explícitamente aparte del choque de curso). Ambos precomputados una vez
    en ``colorear_dsatur``.

    Entre los que sí son válidos, ordena por preferencia en 3 niveles (0 =
    mejor) según dos riesgos que Nivel 2.5 (completar.py) no puede reparar
    después sin romper RCP.01 — solo se caen a un nivel peor si no queda
    ningún candidato en uno mejor:

    - RJE.02: el período está reservado para colación ESTUDIANTIL de algún
      curso del nodo ese día (``periodos_colacion_est`` + ``requiere_colacion_est``).
    - RLD.03: colocar este bloque dejaría a alguno de los docentes del nodo
      en una racha continua ≥ Θ sin ningún hueco para colación DOCENTE
      (``_sellaria_racha_sin_colacion``).

    Un candidato puede caer en ambos riesgos a la vez (nivel 2).

    NOTA (25-ago-2026): se probó (y se revirtió) subir el peso de estos dos
    riesgos a ×10 más una tercera señal "agotaría TODOS los periodos de
    colación estudiantil del curso ese día", con la intención de que la
    construcción reservara Bloque 7/8 de forma casi dura. Empíricamente
    empeoró: sobre `colegio_real.json` (20 semillas), RJE.02 pasó de 18/20 a
    20/20 y RCP.01 de 9/20 (solo Filosofía) a 20/20 con 7-11 asignaturas
    sin ubicar por semilla — 1°/2° medio tiene demanda EXACTAMENTE igual al
    tope físico (42=42, ver sugerencias_y_cambios.md §1.11), así que no hay
    ninguna holgura real para que una preferencia más agresiva "gane" en
    algún lado sin "perder" en otro: evitar Bloque 7/8 con más fuerza
    empuja el problema a otras asignaturas en vez de resolverlo. Ver
    sugerencias_y_cambios.md §1.12 para el detalle completo — la conclusión
    fue que esto necesita presión de optimización real (SBOA con
    iteraciones, no vectores aleatorios) o un rediseño mayor de la
    heurística (backtracking/lookahead), no un ajuste de pesos."""
    docentes_nombres = [d for d in nodo.docentes if d is not None]
    docentes = [instancia.docentes.get(d) for d in docentes_nombres]
    cursos_obj = [instancia.cursos[c] for c in nodo.cursos]

    niveles: Dict[int, List[Tuple[str, int]]] = {0: [], 1: [], 2: []}
    for dia, orden in instancia.bloques_clase():
        bloque = (dia, orden)
        if bloque in ocupados_por_conflicto:
            continue
        if bloque in nodo.bloques_asignados:
            continue
        if any(not doc.disponible(dia, orden) for doc in docentes if doc is not None):
            continue
        if any(
            ocupacion_curso_dia.get((c.codigo, dia), 0) >= c.max_bloques_dia.get(dia, len(instancia.periodos_clase()))
            for c in cursos_obj
        ):
            continue
        if any((c.codigo, dia, orden) in bloques_fijos for c in cursos_obj):
            continue
        if any((d, dia, orden) in docentes_fijos for d in docentes_nombres):
            continue

        reservado_colacion_est = any(
            orden in instancia.periodos_colacion_est and c.requiere_colacion_est.get(dia, False)
            for c in cursos_obj
        )
        riesgo_colacion_doc = any(
            _sellaria_racha_sin_colacion(instancia, d, dia, orden, ocupacion_docente)
            for d in docentes_nombres
        )
        nivel = int(reservado_colacion_est) + int(riesgo_colacion_doc)
        niveles[nivel].append(bloque)

    for nivel in (0, 1, 2):
        if niveles[nivel]:
            return niveles[nivel]
    return []


def _elegir_color(
    candidatos: List[Tuple[str, int]],
    docentes: Tuple[Optional[str], ...],
    ocupacion_docente: Dict[Tuple[str, str, int], str],
    prioridad: float,
) -> Tuple[str, int]:
    """Ordena candidatos por compactación (cercanía a bloques ya asignados
    de sus docentes ese día — promedio si es una franja con varios) y usa
    la prioridad para escoger entre los mejores (permite exploración)."""
    docentes_validos = [d for d in docentes if d is not None]

    def distancia_min_para(docente, bloque):
        dia, orden = bloque
        ocupados = [o for (dd, dia2, o) in ocupacion_docente if dd == docente and dia2 == dia]
        if not ocupados:
            return 99
        return min(abs(orden - o) for o in ocupados)

    def score(bloque):
        if not docentes_validos:
            return 99
        return sum(distancia_min_para(d, bloque) for d in docentes_validos) / len(docentes_validos)

    candidatos_ordenados = sorted(candidatos, key=lambda b: (score(b), b[0], b[1]))
    n = len(candidatos_ordenados)
    idx = min(n - 1, int(prioridad * n))
    return candidatos_ordenados[idx]


def _asignaciones_jefatura(instancia: Instancia) -> List[Tuple[str, int, str, str]]:
    """RLE.08 sobre 'Jefatura' (Bloque 0 — el equivalente real de
    'Orientación', ver solverImplementacion.md §2.6): asignación
    DETERMINÍSTICA, no hay nada que decidir — el profesor jefe de cada
    curso dicta Jefatura todos los días en el/los período(s) tipo=
    'jefatura'. No consume dimensión del vector de prioridades.

    NO se condiciona a ``docente.disponible()``: la disponibilidad declarada
    describe ventanas para asignar clases REGULARES (Fase 3, "Disponibilidad
    docente"), un concepto distinto de la obligación de Jefatura — el
    horario real de referencia confirma que el jefe está en Bloque 0 los
    5 días, independiente de esas ventanas (comprobado: ninguna ventana
    declarada en los datos reales cubre el horario de Bloque 0). Tratarla
    como condicional dejaba la asignación vacía para TODOS los cursos.

    Retorna [(dia, orden, jefe, curso), ...]."""
    periodos_jef = instancia.periodos_jefatura()
    if not periodos_jef:
        return []
    asignaciones = []
    for curso, jefe in instancia.jefatura.items():
        if curso not in instancia.cursos:
            continue
        if jefe not in instancia.docentes:
            continue
        for dia in instancia.dias:
            for p in periodos_jef:
                asignaciones.append((dia, p.orden, jefe, curso))
    return asignaciones


def colorear_dsatur(
    instancia: Instancia,
    nodos: List[Nodo],
    prioridad_nodo: Dict[int, float],
) -> ResultadoConstruccion:
    """
    Coloca los bloques de cada nodo respetando RLE.01/02/06 y RJE.01.

    Orden de colocación (§6.4): grado de saturación descendente, desempatando
    con la prioridad del vector. Si un nodo se queda sin candidatos para
    alguno de sus bloques, se intenta un swap local con un bloque ya
    colocado de alguno de sus docentes; si tampoco funciona, ese bloque
    queda sin ubicar (penalizado en el objetivo, no descartado).

    Antes de empezar, ``ocupacion_docente`` se siembra con 'Jefatura' (RLE.08
    real, solverImplementacion.md §2.6) — así la compactación (``_elegir_color``) y la prevención de
    RLD.03 (``_sellaria_racha_sin_colacion``) ya ven, desde el primer bloque
    que se coloca, que el profesor jefe empieza su día ahí. Jefatura no es
    un ``Nodo`` (no hay nada que Dsatur deba decidir para ella: ni bloque ni
    docente), así que nunca participa de ``adj``/``_reparar_swap`` — es
    inmune a que la reparación local la mueva.
    """
    nodos_por_id = {n.id: n for n in nodos}
    adj = _construir_adyacencias(nodos)
    asignaciones_jefatura = _asignaciones_jefatura(instancia)

    ocupacion_docente: Dict[Tuple[str, str, int], str] = {
        (jefe, dia, orden): "Jefatura" for dia, orden, jefe, _curso in asignaciones_jefatura
    }
    ocupacion_curso_dia: Dict[Tuple[str, str], int] = {}

    # Asignaciones fijas exógenas (ej. "Minor", decisión de equipo 23-ago-2026,
    # ver instancia.AsignacionFija): a diferencia de Jefatura, viven en un
    # período tipo "clase" real — sí pueden chocar con un nodo regular/franja,
    # así que se siembran en ocupacion_docente/ocupacion_curso_dia desde el
    # inicio Y se pasan a _candidatos_validos/_reparar_swap como exclusión
    # explícita (bloques_fijos), no solo como "ya ocupado" implícito.
    bloques_fijos = {
        (curso, af.dia, af.orden) for af in instancia.asignaciones_fijas for curso in af.cursos
    }
    # Un docente de "Minor" puede además dictar clases regulares a otros
    # cursos — bloquearlo aparte del choque de curso, para que Dsatur no lo
    # doble-reserve en el mismo (dia,orden) para un nodo regular/franja.
    docentes_fijos = {(af.docente, af.dia, af.orden) for af in instancia.asignaciones_fijas}
    for af in instancia.asignaciones_fijas:
        ocupacion_docente[(af.docente, af.dia, af.orden)] = af.asignatura
    # ocupacion_curso_dia cuenta bloques por (curso,dia) para el tope
    # RJE.01/max_bloques_dia — hay que sumar por (curso,dia,ORDEN) distinto,
    # no por fila de asignaciones_fijas: varias ofertas (ej. "Minor" G1/G2/G3)
    # son secciones PARALELAS en el MISMO (dia,orden) para el mismo curso, no
    # bloques adicionales. Bug real, 26-ago-2026: sumar por fila triplicaba
    # el conteo (3 secciones paralelas por bloque) y le restaba a 1MA/1MB 4
    # bloques Jueves y a 2MA/2MB 4 bloques Viernes que en realidad SÍ estaban
    # libres — causa exacta de los "siempre 4 bloques libres" en 1°/2° medio
    # (ver sugerencias_y_cambios.md §1.17).
    ordenes_fijos_por_curso_dia: Dict[Tuple[str, str], set] = {}
    for curso, dia, orden in bloques_fijos:
        ordenes_fijos_por_curso_dia.setdefault((curso, dia), set()).add(orden)
    for (curso, dia), ordenes in ordenes_fijos_por_curso_dia.items():
        ocupacion_curso_dia[(curso, dia)] = ocupacion_curso_dia.get((curso, dia), 0) + len(ordenes)

    bloques_sin_ubicar = 0

    pendientes = {n.id for n in nodos if n.demanda > 0}

    while pendientes:
        def saturacion(nid):
            nodo = nodos_por_id[nid]
            usados = _bloques_ocupados_por_vecinos(nodo, nodos_por_id, adj)
            return len(usados)

        nid = max(
            pendientes,
            key=lambda i: (saturacion(i), prioridad_nodo.get(i, 0.5)),
        )
        nodo = nodos_por_id[nid]

        while len(nodo.bloques_asignados) < nodo.demanda:
            ocupados_conflicto = _bloques_ocupados_por_vecinos(nodo, nodos_por_id, adj)
            candidatos = _candidatos_validos(instancia, nodo, ocupados_conflicto, ocupacion_curso_dia, ocupacion_docente, bloques_fijos, docentes_fijos)

            if not candidatos:
                candidatos = _reparar_swap(instancia, nodo, nodos_por_id, adj, ocupacion_curso_dia, ocupacion_docente, bloques_fijos, docentes_fijos)

            if not candidatos:
                bloques_sin_ubicar += 1
                break

            bloque = _elegir_color(candidatos, nodo.docentes, ocupacion_docente, prioridad_nodo.get(nid, 0.5))
            nodo.bloques_asignados.append(bloque)
            dia, orden = bloque
            for d in nodo.docentes:
                if d is not None:
                    ocupacion_docente[(d, dia, orden)] = nodo.etiqueta
            for c in nodo.cursos:
                ocupacion_curso_dia[(c, dia)] = ocupacion_curso_dia.get((c, dia), 0) + 1

        pendientes.discard(nid)

    # _reparar_swap muta bloques_asignados de OTROS nodos para liberar un
    # color (§6.4 punto 4), pero no mantiene grilla/ocupacion_docente/
    # ocupacion_curso al día en cada swap — se reconstruyen acá, una sola
    # vez, a partir de bloques_asignados (la fuente de verdad), para que
    # nunca queden entradas fantasma de un bloque que ya se movió.
    grilla: dict = {}
    ocupacion_docente = {}
    ocupacion_curso: Dict[Tuple[str, str, int], bool] = {}
    for nodo in nodos:
        for bloque in nodo.bloques_asignados:
            dia, orden = bloque
            for c in nodo.cursos:
                ocupacion_curso[(c, dia, orden)] = True

            if nodo.tipo == "regular":
                docente = nodo.docentes[0]
                if docente is not None:
                    ocupacion_docente[(docente, dia, orden)] = nodo.etiqueta
                    curso = nodo.cursos[0]
                    grilla.setdefault(bloque, {})[f"{docente}:{curso}"] = (nodo.etiqueta, nodo.id)
            else:
                cursos_combinados = "+".join(nodo.cursos)
                for asignatura, seccion, docente in nodo.secciones:
                    ocupacion_docente[(docente, dia, orden)] = f"{nodo.etiqueta}: {asignatura}"
                    etiqueta_grilla = f"{asignatura} ({seccion})"
                    grilla.setdefault(bloque, {})[f"{docente}:{cursos_combinados}"] = (etiqueta_grilla, nodo.id)

    # Jefatura (RLE.08 real, solverImplementacion.md §2.6) no es un Nodo — se reinyecta acá aparte.
    # nodo_id=-1 (sentinel, nunca colisiona con un id real: esos son >= 0) es
    # seguro porque Jefatura vive exclusivamente en períodos tipo='jefatura',
    # fuera del dominio de bloques_clase() — ningún nodo regular/franja
    # puede terminar jamás en el mismo (dia,orden).
    for dia, orden, jefe, curso in asignaciones_jefatura:
        ocupacion_docente[(jefe, dia, orden)] = "Jefatura"
        ocupacion_curso[(curso, dia, orden)] = True
        grilla.setdefault((dia, orden), {})[f"{jefe}:{curso}"] = ("Jefatura", -1)

    # Asignaciones fijas exógenas ("Minor", etc.) — tampoco son un Nodo, se
    # reinyectan acá igual que Jefatura. nodo_id=-2 (sentinel, distinto de
    # Jefatura=-1) para poder distinguirlas si hace falta en auditoría.
    for af in instancia.asignaciones_fijas:
        ocupacion_docente[(af.docente, af.dia, af.orden)] = af.asignatura
        cursos_combinados = "+".join(af.cursos)
        for curso in af.cursos:
            ocupacion_curso[(curso, af.dia, af.orden)] = True
        grilla.setdefault((af.dia, af.orden), {})[f"{af.docente}:{cursos_combinados}"] = (af.asignatura, -2)

    return ResultadoConstruccion(
        nodos=nodos,
        grilla=grilla,
        ocupacion_curso=ocupacion_curso,
        ocupacion_docente=ocupacion_docente,
        bloques_sin_ubicar=bloques_sin_ubicar,
    )


def _reparar_swap(instancia, nodo, nodos_por_id, adj, ocupacion_curso_dia, ocupacion_docente, bloques_fijos=frozenset(), docentes_fijos=frozenset()):
    """Intenta liberar UN bloque válido moviendo un bloque ya asignado de
    algún nodo VECINO (adyacente en el grafo de conflictos: comparte docente
    -RLE.01- o comparte curso -RLE.02- con ``nodo``, ver
    ``_construir_adyacencias``) a otro horario libre (analogía simplificada
    de una Kempe-chain move, §6.4 punto 4). Devuelve la lista de candidatos
    que quedaron disponibles tras el swap (puede ser vacía).

    Antes solo se probaba con vecinos que compartían DOCENTE — si el cuello
    de botella de ``nodo`` era un choque de CURSO (p.ej. un curso sin más
    días disponibles ese día), la reparación nunca lo intentaba aunque el
    vecino causante sí tuviera margen para moverse. Como ``adj`` ya sólo
    contiene vecinos con un conflicto real (docente o curso), no hace falta
    filtrar de nuevo acá — se prueba con todos."""
    for otro_id in list(adj[nodo.id]):
        otro = nodos_por_id[otro_id]
        for bloque in list(otro.bloques_asignados):
            ocupados_otro = _bloques_ocupados_por_vecinos(otro, nodos_por_id, adj)
            alternativos = _candidatos_validos(instancia, otro, ocupados_otro, ocupacion_curso_dia, ocupacion_docente, bloques_fijos, docentes_fijos)
            alternativos = [b for b in alternativos if b != bloque]
            if alternativos:
                otro.bloques_asignados.remove(bloque)
                nuevo = alternativos[0]
                otro.bloques_asignados.append(nuevo)
                for c in otro.cursos:
                    ocupacion_curso_dia[(c, bloque[0])] -= 1
                    ocupacion_curso_dia[(c, nuevo[0])] = ocupacion_curso_dia.get((c, nuevo[0]), 0) + 1
                ocupados_conflicto = _bloques_ocupados_por_vecinos(nodo, nodos_por_id, adj)
                candidatos = _candidatos_validos(instancia, nodo, ocupados_conflicto, ocupacion_curso_dia, ocupacion_docente, bloques_fijos, docentes_fijos)
                if candidatos:
                    return candidatos
    return []
