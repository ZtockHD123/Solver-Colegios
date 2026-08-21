"""
Nivel 2.5 — Completar Grupo B a partir de la grilla ya construida
====================================================================
Con Nivel 1 (docente) y Nivel 2 (bloques) ya fijos (construccion.py), este
módulo deriva/asigna lo que falta según Documentacion_Proyecto.md (Parte III) §6.5:

    1. v_{d,s,p}, u_{c,r,s,p}   — presencia por clase (Grupo C, trivial: ya
                                   está implícito en la grilla).
    2. B_{d,s,p}                — recreo docente, forzado a 1 en recreos
                                   "intermedios" (RLD.04).
    3. Col^Doc_{d,s,p}          — colación docente obligatoria si existe una
                                   ventana continua de actividad ≥ Θ (RLD.03).
    4. n_{d,s,p}                — no lectivo: se deja en 0 por defecto (una
                                   de las simplificaciones explícitamente
                                   habilitadas en §6.5 punto 4).
    5. Col^Est_{c,r,s,p}        — colación estudiantil, un período fijo por
                                   curso/día que la requiera (RJE.02), en un
                                   bloque no ocupado curricularmente.

No decide nada "libre" de más: donde el modelo deja más de una opción válida
(p.ej. qué período exacto de colación docente, si hay varios dentro de la
ventana justificante) se toma el primero disponible — es Grupo B, solo
afecta al objetivo, no a la factibilidad (ver Documentacion_Proyecto.md (Parte III) §3.2).

Nota sobre el punto 3 (RLD.03): dado un bloque de RCP.01 ya fijado por
Nivel 2, este módulo NO puede insertar un hueco donde no lo dejaron — solo
puede colocar la colación en un período que Nivel 2 haya dejado
efectivamente libre. La prevención en sí ocurre ANTES, en
``construccion._candidatos_validos`` (mismo patrón usado para RJE.02):
mientras haya alternativa, Nivel 2 evita sellar una racha continua ≥ Θ para
un docente sin dejarle ningún período libre en ``periodos_colacion_doc``
dentro de esa racha.

**Corrección (agosto 2026)**: la búsqueda del candidato acá debe hacerse
sobre TODO el tramo activo del día (desde el primer hasta el último
período con actividad laboral), no solo dentro de la "racha 100% ocupada"
más larga — un hueco real, por definición, ya interrumpe esa racha en dos
tramos más cortos, así que buscarlo "adentro" de la racha empaquetada era
lógicamente imposible de satisfacer (bug real: 0 colaciones asignadas
nunca, confirmado empíricamente sobre ``colegio_real.json`` — ver
``tests/test_rld03_colacion_docente.py``). ``_colacion_requerida_y_candidato``
corrige esto: mide el tramo [primer activo, último activo] del día (el
mismo rango que define ``Span_{d,s}`` en ``objetivo.py``) y busca CUALQUIER
período libre y habilitado (``periodos_colacion_doc``) dentro de ese rango
más amplio — que es exactamente donde puede vivir el hueco real que
interrumpe la jornada. Si aun así no hay candidato (jornada 100% ocupada de
punta a punta), es porque ya no había forma de evitarlo (p.ej. la
disponibilidad propia del docente ese día es, en sí misma, una racha
empaquetada ≥ Θ) — se registra en ``docentes_sin_colacion_posible``, no se
oculta.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple

from problem.horarios_escolares.nucleo.construccion import ResultadoConstruccion
from problem.horarios_escolares.instancia import Instancia


@dataclass
class GrupoB:
    recreo_docente: Set[Tuple[str, str, int]] = field(default_factory=set)      # (docente,dia,orden)
    colacion_docente: Set[Tuple[str, str, int]] = field(default_factory=set)    # (docente,dia,orden)
    colacion_estudiantil: Set[Tuple[str, str, int]] = field(default_factory=set)  # (curso,dia,orden)
    docentes_sin_colacion_posible: List[Tuple[str, str]] = field(default_factory=list)  # (docente,dia) que la necesitaban y no calzó
    cursos_sin_colacion_posible: List[Tuple[str, str]] = field(default_factory=list)  # (curso,dia) que la necesitaban (RJE.02) y no calzó


def completar_grupo_b(instancia: Instancia, resultado: ResultadoConstruccion) -> GrupoB:
    grupo_b = GrupoB()
    ordenes = [p.orden for p in instancia.periodos]
    ordenes_recreo = [p.orden for p in instancia.periodos_recreo()]

    # ---- 2. Recreo docente intermedio (RLD.04) ----
    ocupado_por_clase = {
        (d, dia, orden) for (d, dia, orden) in resultado.ocupacion_docente
    }
    for docente in instancia.docentes:
        activos = {(dia, o): (docente, dia, o) in ocupado_por_clase for dia in instancia.dias for o in ordenes}
        for dia in instancia.dias:
            for orden_r in ordenes_recreo:
                if instancia.es_intermedio(dia, orden_r, activos, docente):
                    grupo_b.recreo_docente.add((docente, dia, orden_r))

    # ---- 3. Colación docente por continuidad (RLD.03) ----
    for docente in instancia.docentes:
        for dia in instancia.dias:
            necesita, candidato = _colacion_requerida_y_candidato(instancia, docente, dia, resultado, grupo_b)
            if not necesita:
                continue
            if candidato is not None:
                grupo_b.colacion_docente.add((docente, dia, candidato))
            else:
                grupo_b.docentes_sin_colacion_posible.append((docente, dia))

    # ---- 5. Colación estudiantil (RJE.02) ----
    for curso, c in instancia.cursos.items():
        for dia in instancia.dias:
            if not c.requiere_colacion_est.get(dia, False):
                continue
            candidato = next(
                (o for o in instancia.periodos_colacion_est
                 if not resultado.ocupacion_curso.get((curso, dia, o), False)),
                None,
            )
            if candidato is not None:
                grupo_b.colacion_estudiantil.add((curso, dia, candidato))
            else:
                # Antes esto quedaba en silencio: RJE.02 podía incumplirse
                # sin que nadie (ni el fitness) se enterara. Se registra
                # igual que ya se hacía para la colación docente (RLD.03).
                grupo_b.cursos_sin_colacion_posible.append((curso, dia))

    return grupo_b


def _colacion_requerida_y_candidato(instancia, docente, dia, resultado, grupo_b):
    """RLD.03: mide el tramo [primer período activo, último período activo]
    del docente ese día (activo = v/clase ya asignada o B/recreo docente ya
    marcado — la misma definición de "presente" que usa ``Span_{d,s}`` en
    ``objetivo.py``). Si ese tramo completo dura ≥ Θ, la jornada exige una
    interrupción: se busca CUALQUIER período dentro de ese mismo tramo que
    haya quedado libre (sin clase ni recreo) y esté habilitado para
    colación (``periodos_colacion_doc``) — ese es el corte válido, esté
    donde esté dentro del tramo, no necesariamente pegado a un extremo.

    Retorna (necesita_colacion: bool, candidato: Optional[int]). Si el
    tramo no llega a Θ, ``necesita_colacion`` es False (nada que buscar).
    Si llega a Θ y no hay ningún período libre en todo el tramo (jornada
    100% ocupada de punta a punta), ``candidato`` es None — limitación real
    de los datos (disponibilidad del docente ya viene empaquetada), no una
    falla del algoritmo."""
    ordenes = [p.orden for p in instancia.periodos]
    activos = [
        o for o in ordenes
        if (docente, dia, o) in resultado.ocupacion_docente or (docente, dia, o) in grupo_b.recreo_docente
    ]
    if not activos:
        return False, None

    primero, ultimo = min(activos), max(activos)
    rango = [o for o in ordenes if primero <= o <= ultimo]
    duracion_tramo = sum(instancia.periodo_por_orden(o).duracion_min for o in rango)
    if duracion_tramo < instancia.theta_colacion_doc_min:
        return False, None

    activos_set = set(activos)
    candidato = next(
        (o for o in rango if o in instancia.periodos_colacion_doc and o not in activos_set),
        None,
    )
    return True, candidato
