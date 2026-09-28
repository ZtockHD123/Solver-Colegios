"""
Grupo C y función objetivo real (Perm^Fis) — Documentacion_Proyecto.md (Parte III) §3.2, §6.6
====================================================================================
Todo lo de este módulo se CALCULA, no se busca: dado Grupo A (construccion.py)
y Grupo B (completar.py) ya fijos, Span y Perm^Fis quedan unívocamente
determinados (son la cadena Y → f,ℓ → Span → Perm^Fis de Documentacion_Proyecto.md (Parte II) §5.3).

Fitness = Perm^Fis (minutos de permanencia física semanal, a minimizar)
        + penalizaciones DURAS: bloques de RCP.01/RCP.03-05 sin ubicar,
          colación docente (RLD.03) y estudiantil (RJE.02) incumplidas,
          y violaciones de jornada laboral docente (RLD.01/02/05/06)
        + penalizaciones BLANDAS ponderadas (RPE.02-05) — no afectan
          ``factible``, solo la calidad del fitness (ver rpe.py).
        + dobles partidos de asignaturas no comodín (regla de bloques
          dobles, A-17) — fuerte, pero no afecta ``factible``: es el
          respaldo que evita dejar bloques sin ubicar cuando un doble no
          cabe, igual que hace el propio colegio en unos pocos casos.
"""

from dataclasses import dataclass
from typing import Dict, List, Tuple

from problem.horarios_escolares.nucleo.completar import GrupoB
from problem.horarios_escolares.nucleo.construccion import ResultadoConstruccion
from problem.horarios_escolares.instancia import Instancia
from problem.horarios_escolares.nucleo.jornada_laboral import (
    ViolacionJornada,
    detalle_recreo_legal,
    verificar_jornada_laboral,
)
from problem.horarios_escolares.nucleo.rpe import calcular_penalizacion_rpe

PENALIZACION_BLOQUE_SIN_UBICAR = 10_000
PENALIZACION_COLACION_INCUMPLIDA = 2_000
PENALIZACION_JORNADA_LABORAL = 3_000
PENALIZACION_PAR_PARTIDO = 1_000


@dataclass
class Diagnostico:
    perm_fis_min: float
    bloques_sin_ubicar: int
    colaciones_incumplidas: int          # colación DOCENTE (RLD.03) que no calzó
    colaciones_est_incumplidas: int      # colación ESTUDIANTIL (RJE.02) que no calzó
    violaciones_jornada_laboral: int     # RLD.01/02/05/06
    penalizacion_blanda: float           # RPE.02-05, no afecta factible
    fitness: float
    factible: bool
    detalle_jornada: List[ViolacionJornada]
    detalle_recreo_legal: Dict[str, Tuple[float, float]]  # RLD.06 informativo — ver jornada_laboral.py
    pares_partidos: int = 0        # dobles partidos en dos sueltos, asignaturas no comodín (A-17)
    comodines_partidos: int = 0    # ídem, asignaturas comodín — permitido, informativo


def _offsets_minutos(instancia: Instancia) -> Dict[int, Tuple[int, int]]:
    """orden_periodo -> (inicio_min, fin_min) acumulado desde el comienzo del día."""
    offsets = {}
    acumulado = 0
    for p in sorted(instancia.periodos, key=lambda p: p.orden):
        offsets[p.orden] = (acumulado, acumulado + p.duracion_min)
        acumulado += p.duracion_min
    return offsets


def activos_por_docente_dia(instancia: Instancia, resultado: ResultadoConstruccion, grupo_b: GrupoB) -> Dict[Tuple[str, str], list]:
    """{(docente,dia): [ordenes activos]} — v (clase) ∪ B (recreo) ∪ Col^Doc.
    Reutilizado por Perm^Fis (§6.6) y por RLD.05 (tope diario)."""
    activos: Dict[Tuple[str, str], list] = {}
    for (docente, dia, orden) in resultado.ocupacion_docente:
        activos.setdefault((docente, dia), []).append(orden)
    for (docente, dia, orden) in grupo_b.recreo_docente:
        activos.setdefault((docente, dia), []).append(orden)
    for (docente, dia, orden) in grupo_b.colacion_docente:
        activos.setdefault((docente, dia), []).append(orden)
    return activos


def spans_por_docente_dia(instancia: Instancia, resultado: ResultadoConstruccion, grupo_b: GrupoB) -> Dict[Tuple[str, str], float]:
    """{(docente,dia): Span_min} — Span = fin(último activo) - inicio(primer activo)."""
    offsets = _offsets_minutos(instancia)
    activos = activos_por_docente_dia(instancia, resultado, grupo_b)
    spans = {}
    for clave, ordenes in activos.items():
        primero, ultimo = min(ordenes), max(ordenes)
        spans[clave] = offsets[ultimo][1] - offsets[primero][0]
    return spans


def calcular_perm_fis(instancia: Instancia, resultado: ResultadoConstruccion, grupo_b: GrupoB) -> float:
    """Perm^Fis = Σ_d Σ_s Span_{d,s}."""
    return sum(spans_por_docente_dia(instancia, resultado, grupo_b).values())


def evaluar(instancia: Instancia, resultado: ResultadoConstruccion, grupo_b: GrupoB) -> Diagnostico:
    perm_fis = calcular_perm_fis(instancia, resultado, grupo_b)
    n_sin_ubicar = resultado.bloques_sin_ubicar
    n_colaciones_incumplidas = len(grupo_b.docentes_sin_colacion_posible)
    n_colaciones_est_incumplidas = len(grupo_b.cursos_sin_colacion_posible)

    violaciones_jornada = verificar_jornada_laboral(instancia, resultado, grupo_b)
    recreo_legal = detalle_recreo_legal(instancia, resultado, grupo_b)
    violaciones_jornada_duras = [v for v in violaciones_jornada if v.dura]
    violaciones_jornada_blandas = [v for v in violaciones_jornada if not v.dura]
    n_violaciones_jornada = len(violaciones_jornada)  # total, para reportar/mostrar

    penalizacion_blanda = (
        calcular_penalizacion_rpe(instancia, resultado, grupo_b)
        + len(violaciones_jornada_blandas) * (PENALIZACION_JORNADA_LABORAL / 20)
    )

    penalizacion_dura = (
        PENALIZACION_BLOQUE_SIN_UBICAR * n_sin_ubicar
        + PENALIZACION_COLACION_INCUMPLIDA * n_colaciones_incumplidas
        + PENALIZACION_COLACION_INCUMPLIDA * n_colaciones_est_incumplidas
        + PENALIZACION_JORNADA_LABORAL * len(violaciones_jornada_duras)
    )
    penalizacion_pares = PENALIZACION_PAR_PARTIDO * resultado.pares_partidos
    fitness = perm_fis + penalizacion_dura + penalizacion_blanda + penalizacion_pares
    factible = (
        n_sin_ubicar == 0
        and n_colaciones_incumplidas == 0
        and n_colaciones_est_incumplidas == 0
        and not violaciones_jornada_duras
    )

    return Diagnostico(
        perm_fis_min=perm_fis,
        bloques_sin_ubicar=n_sin_ubicar,
        colaciones_incumplidas=n_colaciones_incumplidas,
        colaciones_est_incumplidas=n_colaciones_est_incumplidas,
        violaciones_jornada_laboral=n_violaciones_jornada,
        penalizacion_blanda=penalizacion_blanda,
        fitness=fitness,
        factible=factible,
        detalle_jornada=violaciones_jornada,
        detalle_recreo_legal=recreo_legal,
        pares_partidos=resultado.pares_partidos,
        comodines_partidos=resultado.comodines_partidos,
    )
