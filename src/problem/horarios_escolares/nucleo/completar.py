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
    # Colación que le CORRESPONDE al docente (racha ≥ Θ) pero no es
    # obligatoria porque su jornada termina antes o durante Bloque 7/8
    # (A-19). Solo se muestra en vistas/exportes: no suma a Perm^Fis, a la
    # jornada ni a RPE.05 — el docente ya no está en el colegio.
    colacion_docente_opcional: Set[Tuple[str, str, int]] = field(default_factory=set)  # (docente,dia,orden)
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
            estado, candidato = _estado_colacion_docente(instancia, docente, dia, resultado, grupo_b)
            if estado == "obligatoria":
                if candidato is not None:
                    grupo_b.colacion_docente.add((docente, dia, candidato))
                else:
                    grupo_b.docentes_sin_colacion_posible.append((docente, dia))
            elif estado == "opcional" and candidato is not None:
                grupo_b.colacion_docente_opcional.add((docente, dia, candidato))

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
    """(necesita, candidato) de la colación OBLIGATORIA — ver
    ``_estado_colacion_docente``. Si la colación es solo opcional,
    ``necesita`` es False."""
    estado, candidato = _estado_colacion_docente(instancia, docente, dia, resultado, grupo_b)
    if estado != "obligatoria":
        return False, None
    return True, candidato


def _estado_colacion_docente(instancia, docente, dia, resultado, grupo_b):
    """Retorna (estado, candidato) con estado en "no" | "obligatoria" |
    "opcional".

    RLD.03 — decisión del usuario, 24-sep-2026 (adaptaciones_al_modelo.md
    A-19), alineada con la regla dada por el profesor guía en la reunión del
    25-ago ("si tienen clases antes y después de un bloque específico, se
    les asigna colación"): la colación le CORRESPONDE a un docente con una
    racha continua ≥ Θ, pero solo es OBLIGATORIA si sigue trabajando
    después de la ventana de colación (``max(periodos_colacion_doc)``,
    Bloque 8). Si su jornada termina antes o durante la ventana, la
    colación es "opcional": se marca igual en el primer período de la
    ventana que tenga libre (ej. Bloque 7 para quien sale a las 13:00),
    sin exigirla ni penalizarla. Motivo medido: con la regla de bloques
    dobles, 90 de 98 fallas de RLD.03 eran docentes que hacen B1–B6 seguidos
    (305 min) y se van a las 13:00 — el código les exigía colación dentro de
    una jornada que ya había terminado.

    RLD.03 — decisión de equipo, 22-ago-2026: ``necesita_colacion`` se
    determina sobre ventanas GENUINAMENTE continuas de actividad laboral
    docente (``v`` + ``B``/recreo intermedio), cortando en cualquier
    período realmente libre — no sobre el span completo
    [primer activo, último activo] del día (que puede contener varios
    huecos reales y de hecho varias rachas separadas más cortas). Ver
    Documentacion_Proyecto.md, definición de $I_{p,q}$: "no opera sobre el
    total diario acumulado". Bug real corregido: la versión anterior media
    el span completo (mismo criterio que ``Span_{d,s}``), lo que exigía
    colación en días donde ninguna racha individual llegaba a Θ=300 min —
    confirmado con datos reales de ``colegio_real.json`` (ej. Alonso
    Tapia, huecos genuinos dentro de su span que antes se ignoraban).

    La búsqueda del CANDIDATO sigue sin estar acotada a la racha
    específica que disparó la exigencia — el documento define
    ``P^{Col-Doc}`` (Bloque 7/8) como el conjunto de períodos elegibles
    para TODO el día, no por ventana — así que se busca en todo el tramo
    [primer activo, último activo], igual que antes.

    Si ninguna racha llega a Θ, el estado es "no". Si la colación es
    obligatoria y ninguno de los ``periodos_colacion_doc`` está libre dentro
    de la jornada, ``candidato`` es None (RLD.03 incumplida).

    ``periodos_colacion_doc`` (Bloque 7/Bloque 8) es ESTRICTO, sin
    fallback — decisión de equipo, 25-ago-2026, corrigiendo la de
    22-ago-2026 (que caía a cualquier otro período de clase libre si el
    docente estaba ocupado en ambos): confirmado contra el horario real
    completo (``00 - Programación Cursos...xlsm``, hoja ``PARRILLA SEMANAL
    POR CURSO``) que la colación docente SIEMPRE cae en Bloque 7/8, en los
    8 cursos, todos los días que aplica, sin una sola excepción — igual que
    la colación estudiantil (RJE.02). Si ``candidato`` sale ``None`` acá,
    es porque Nivel 2 (``construccion._candidatos_validos``) no logró
    dejar ninguno de los dos libre — un defecto real de la heurística de
    construcción a corregir ahí, no algo que este fallback deba disimular
    usando un bloque que el colegio nunca usaría para colación."""
    ordenes = [p.orden for p in instancia.periodos]
    ocupados_clase = {o for o in ordenes if (docente, dia, o) in resultado.ocupacion_docente}
    if not ocupados_clase:
        return "no", None

    # activo[o]: mismo criterio que construccion._tramo_si_se_agrega — un
    # recreo cuenta como actividad laboral solo si el docente ya tiene
    # clase ANTES Y DESPUÉS (RLD.04/es_intermedio); cualquier otro período
    # (libre, jefatura, recreo no intermedio) corta la racha.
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

    rachas: List[List[int]] = []
    i = 0
    while i < len(ordenes):
        if not activo[ordenes[i]]:
            i += 1
            continue
        j = i
        while j + 1 < len(ordenes) and activo[ordenes[j + 1]]:
            j += 1
        rachas.append(ordenes[i:j + 1])
        i = j + 1

    necesita = any(
        sum(instancia.periodo_por_orden(o).duracion_min for o in racha) >= instancia.theta_colacion_doc_min
        for racha in rachas
    )
    if not necesita:
        return "no", None

    activos = [
        o for o in ordenes
        if (docente, dia, o) in resultado.ocupacion_docente or (docente, dia, o) in grupo_b.recreo_docente
    ]
    primero, ultimo = min(activos), max(activos)

    if instancia.periodos_colacion_doc and ultimo <= max(instancia.periodos_colacion_doc):
        # Su jornada termina antes o durante la ventana: le corresponde, pero
        # no es obligatoria. Se marca en el primer período libre de la ventana.
        opcional = next(
            (o for o in instancia.periodos_colacion_doc if (docente, dia, o) not in resultado.ocupacion_docente),
            None,
        )
        return "opcional", opcional
    rango = [o for o in ordenes if primero <= o <= ultimo]
    activos_set = set(activos)
    candidato = next(
        (o for o in rango if o in instancia.periodos_colacion_doc and o not in activos_set),
        None,
    )
    # SIN fallback fuera de periodos_colacion_doc (Bloque 7/8) — decisión de
    # equipo, 25-ago-2026, corrigiendo la de 22-ago-2026: confirmado contra
    # el horario real que la colación docente SIEMPRE cae en Bloque 7/8, sin
    # excepción (mismo bloque que la colación estudiantil, nunca otro). Si
    # ninguno de los dos está libre acá, es porque Nivel 2 (construccion.py,
    # `_candidatos_validos`) no logró prevenirlo — un defecto real de la
    # heurística de construcción, no algo que este fallback deba disimular
    # colocando la colación en un bloque que el colegio nunca usaría para
    # eso. `candidato=None` es la señal honesta de ese caso.
    return "obligatoria", candidato
