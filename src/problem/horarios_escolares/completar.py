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
efectivamente libre dentro de la ventana. Por eso la prevención real ocurre
ANTES, en ``construccion._candidatos_validos`` (mismo patrón usado para
RJE.02): mientras haya alternativa, Nivel 2 evita sellar una racha continua
≥ Θ para un docente sin dejarle ningún período libre en
``periodos_colacion_doc`` dentro de esa racha. Si aun así este bucle no
encuentra candidato, es porque ya no había forma de evitarlo (p.ej. la
disponibilidad propia del docente ese día es, en sí misma, una racha
empaquetada ≥ Θ) — se registra en ``docentes_sin_colacion_posible``, no se
oculta.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple

from problem.horarios_escolares.construccion import ResultadoConstruccion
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
            ventanas = _ventanas_continuas(instancia, docente, dia, resultado, grupo_b)
            for duracion, ordenes_ventana in ventanas:
                if duracion < instancia.theta_colacion_doc_min:
                    continue
                candidato = next(
                    (o for o in ordenes_ventana if o in instancia.periodos_colacion_doc
                     and (docente, dia, o) not in ocupado_por_clase
                     and (docente, dia, o) not in grupo_b.recreo_docente),
                    None,
                )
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


def _ventanas_continuas(instancia, docente, dia, resultado, grupo_b):
    """Corridas maximales de períodos consecutivos donde el docente está
    'presente' (v o B ya asignados) ese día — recreo NO corta la ventana
    (Y = max(v,B,n,Col^Doc)); solo la corta la ausencia real."""
    ordenes = [p.orden for p in instancia.periodos]
    presente = []
    for o in ordenes:
        p = instancia.periodo_por_orden(o)
        es_clase_ocupada = (docente, dia, o) in resultado.ocupacion_docente
        es_recreo_activo = (docente, dia, o) in grupo_b.recreo_docente
        presente.append(es_clase_ocupada or es_recreo_activo)

    ventanas = []
    i = 0
    while i < len(ordenes):
        if not presente[i]:
            i += 1
            continue
        j = i
        while j < len(ordenes) and presente[j]:
            j += 1
        tramo_ordenes = ordenes[i:j]
        duracion = sum(instancia.periodo_por_orden(o).duracion_min for o in tramo_ordenes)
        ventanas.append((duracion, tramo_ordenes))
        i = j
    return ventanas
