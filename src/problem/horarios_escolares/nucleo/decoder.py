"""
Decodificador — vector de prioridades → horario factible → fitness
=====================================================================
Une construccion.py + completar.py + objetivo.py en el ciclo de
Documentacion_Proyecto.md (Parte III) §6.12:

    1. Se interpreta el vector de prioridades (Nivel 1 + Nivel 2).
    2. Nivel 1 — matching de docentes (regulares; RLE.08 fuerza jefatura).
    3. Nivel 1.5 — se arman los nodos de franja (Optativa/Electiva/Dif.).
    4. Nivel 2 — Dsatur con esas prioridades (regulares + franjas juntos).
    5. Nivel 2.5 — completar Grupo B.
    6. Grupo C + FO real (+ blandas RPE) → fitness.

``dimension(instancia)`` dice cuántos números necesita el vector para una
instancia dada — lo usa el DomainManager para fijar ``dim``.
"""

from dataclasses import dataclass
from typing import Dict

import numpy as np

from problem.horarios_escolares.nucleo.completar import completar_grupo_b
from problem.horarios_escolares.nucleo.construccion import asignar_docentes, colorear_dsatur, construir_nodos_franja
from problem.horarios_escolares.instancia import ASIGNATURA_ORIENTACION, Instancia
from problem.horarios_escolares.nucleo.objetivo import Diagnostico, evaluar


def _n_franjas(instancia: Instancia) -> int:
    return len({o.grupo_simultaneidad for o in instancia.ofertas_no_regulares})


def dimension(instancia: Instancia) -> int:
    """dim = 1 prioridad por docente (Nivel 1, cargas regulares) + 1 por
    carga regular (Nivel 2) + 1 por grupo de simultaneidad no regular
    (Nivel 2 — Optativa/Electiva/Plan Diferenciado)."""
    return len(instancia.docentes) + len(instancia.cargas) + _n_franjas(instancia)


def _partir_vector(instancia: Instancia, vector: np.ndarray):
    n_doc = len(instancia.docentes)
    n_cargas = len(instancia.cargas)
    n_franjas = _n_franjas(instancia)
    vector = np.clip(vector, 0.0, 1.0)

    nombres_docentes = sorted(instancia.docentes.keys())
    prioridad_docente = {nombres_docentes[i]: float(vector[i]) for i in range(n_doc)}

    prioridad_nodo = {i: float(vector[n_doc + i]) for i in range(n_cargas)}
    for i in range(n_franjas):
        prioridad_nodo[n_cargas + i] = float(vector[n_doc + n_cargas + i])

    return prioridad_docente, prioridad_nodo


@dataclass
class ResultadoDecodificacion:
    diagnostico: Diagnostico
    grilla: dict
    grupo_b: object  # GrupoB (recreo/colación docente y estudiantil) — ver completar.py
    nodos: list      # List[Nodo] (construccion.py) — regulares + franjas, con bloques_asignados
    vector_procesado: np.ndarray


def decodificar(instancia: Instancia, vector: np.ndarray) -> ResultadoDecodificacion:
    vector = np.asarray(vector, dtype=float)
    prioridad_docente, prioridad_nodo = _partir_vector(instancia, vector)

    nodos_regulares = asignar_docentes(instancia, prioridad_docente)
    nodos_franja = construir_nodos_franja(instancia, id_inicial=len(instancia.cargas))
    nodos = nodos_regulares + nodos_franja

    resultado = colorear_dsatur(instancia, nodos, prioridad_nodo)
    grupo_b = completar_grupo_b(instancia, resultado)
    diagnostico = evaluar(instancia, resultado, grupo_b)

    return ResultadoDecodificacion(
        diagnostico=diagnostico,
        grilla=resultado.grilla,
        grupo_b=grupo_b,
        nodos=resultado.nodos,
        vector_procesado=np.clip(vector, 0.0, 1.0),
    )


# ---------------------------------------------------------------------------
# Chequeo de factibilidad necesaria (pre-vuelo) — Documentacion_Proyecto.md (Parte III) §6.2
# ---------------------------------------------------------------------------

@dataclass
class ChequeoFactibilidad:
    ok: bool
    problemas: list


def chequeo_factibilidad_necesaria(instancia: Instancia) -> ChequeoFactibilidad:
    """
    Condiciones NECESARIAS (no suficientes) para que exista una solución
    factible — baratas de calcular, se corren ANTES de construir nada.
    Fallarlas prueba que la instancia no tiene solución; pasarlas no lo
    garantiza (§4.1, §6.2).
    """
    problemas = []
    bloques_clase_por_dia = len([p for p in instancia.periodos if p.tipo == "clase"])
    total_bloques_semana = bloques_clase_por_dia * len(instancia.dias)

    # 1) Toda carga regular tiene al menos un docente habilitado (RLE.07).
    for carga in instancia.cargas:
        if carga.asignatura == ASIGNATURA_ORIENTACION and carga.curso in instancia.jefatura:
            continue  # RLE.08: el candidato real es el jefe, no la lista de habilitados
        if not carga.habilitados:
            problemas.append(
                f"'{carga.asignatura}' en {carga.curso} no tiene ningún docente habilitado."
            )

    # 1c) Todo nombre en ``habilitados`` debe existir en ``instancia.docentes``
    # — si no, asignar_docentes (construccion.py) igual lo puede elegir (nada
    # lo impide ahí) y el resultado es un docente "fantasma": no tiene
    # disponibilidad que consultar (RLE.06 queda sin efecto para él, tratado
    # como siempre disponible), nunca se le verifica jornada laboral
    # (RLD.01-06 solo iteran ``instancia.docentes``), y desaparece de las
    # vistas/exportes por docente (que también iteran ``instancia.docentes``)
    # aunque su bloque sí quede visible en la vista por curso.
    for carga in instancia.cargas:
        for nombre in carga.habilitados:
            if nombre not in instancia.docentes:
                problemas.append(
                    f"'{carga.asignatura}' en {carga.curso}: el docente habilitado "
                    f"'{nombre}' no existe en Docentes."
                )

    # 1b) RLE.08 — toda carga de Orientación debe tener jefatura definida y válida.
    for carga in instancia.cargas:
        if carga.asignatura != ASIGNATURA_ORIENTACION:
            continue
        jefe = instancia.jefatura.get(carga.curso)
        if jefe is None:
            problemas.append(f"Curso {carga.curso}: tiene carga de Orientación pero no tiene jefatura definida.")
        elif jefe not in instancia.docentes:
            problemas.append(f"Curso {carga.curso}: el jefe declarado ('{jefe}') no existe en Docentes.")

    # 1d) RLE.08 sobre 'Jefatura' (Bloque 0, solverImplementacion.md §2.6) — un mismo docente no
    # puede ser jefe de 2+ cursos (chocaría consigo mismo en el mismo
    # bloque, todos los días: RLE.01). La asignación en sí es
    # determinística (construccion._asignaciones_jefatura) y simplemente
    # OMITE un (curso,día) si el jefe no está disponible ahí — eso no vuelve
    # infactible la instancia (nada penaliza que falte 'Jefatura' un día
    # puntual), así que NO se reporta acá como problema bloqueante; lo
    # avisa el conversor (convertir_excel_fases.py) para que se revise.
    if instancia.periodos_jefatura():
        docente_de_jefaturas: Dict[str, list] = {}
        for curso, jefe in instancia.jefatura.items():
            docente_de_jefaturas.setdefault(jefe, []).append(curso)
        for jefe, cursos_a_cargo in docente_de_jefaturas.items():
            if len(cursos_a_cargo) > 1:
                problemas.append(
                    f"'{jefe}' es profesor jefe de más de un curso {sorted(cursos_a_cargo)} — "
                    f"no puede dictar 'Jefatura' de ambos a la vez (mismo bloque, todos los días)."
                )

    # 2) Ningún curso exige, en un día, más bloques que los físicamente disponibles.
    for codigo, curso in instancia.cursos.items():
        for dia in instancia.dias:
            tope = curso.max_bloques_dia.get(dia, bloques_clase_por_dia)
            if tope > bloques_clase_por_dia:
                problemas.append(
                    f"Curso {codigo}: el tope diario de {dia} ({tope}) supera los "
                    f"{bloques_clase_por_dia} bloques de clase físicamente disponibles."
                )

    # 2b) RLE.05 — periodos_colacion_est / periodos_colacion_doc deben
    # apuntar a períodos de CLASE, nunca a un recreo o jefatura. Esto es lo
    # que hubiera atajado, en el momento de construir la instancia (antes
    # de que Nivel 2.5 asigne un solo bloque), el bug real de
    # convertir_excel_fases.py corregido en agosto 2026 (ver
    # sugerencias_y_cambios.md §1.4): un recreo nunca tiene clase asignada,
    # así que `completar.completar_grupo_b` lo encuentra "libre" siempre —
    # eso tapa fallas reales de RJE.02/RLD.03 en vez de reportarlas, no
    # importa qué conversor o instancia haya cargado el dato mal.
    ordenes_por_periodo = {p.orden: p for p in instancia.periodos}
    for o in instancia.periodos_colacion_est:
        p = ordenes_por_periodo.get(o)
        if p is None:
            problemas.append(f"periodos_colacion_est incluye orden={o}, que no existe en 'periodos'.")
        elif p.tipo != "clase":
            problemas.append(
                f"periodos_colacion_est incluye orden={o} ('{p.nombre}', tipo='{p.tipo}') — "
                f"debe ser un período de clase (RLE.05); un recreo/jefatura ahí queda "
                f"siempre 'libre' y esconde fallas reales de RJE.02 en vez de reportarlas."
            )
    for o in instancia.periodos_colacion_doc:
        p = ordenes_por_periodo.get(o)
        if p is None:
            problemas.append(f"periodos_colacion_doc incluye orden={o}, que no existe en 'periodos'.")
        elif p.tipo != "clase":
            problemas.append(
                f"periodos_colacion_doc incluye orden={o} ('{p.nombre}', tipo='{p.tipo}') — "
                f"debe ser un período de clase (RLE.05); un recreo/jefatura ahí queda "
                f"siempre 'libre' y esconde fallas reales de RLD.03 en vez de reportarlas."
            )

    # 3) Carga semanal total de cada curso (regular + franjas que lo bloquean)
    #    no excede los bloques disponibles en la semana.
    demanda_por_curso: Dict[str, int] = {}
    for carga in instancia.cargas:
        demanda_por_curso[carga.curso] = demanda_por_curso.get(carga.curso, 0) + carga.bloques_semanales
    demanda_franja_por_grupo: Dict[str, int] = {}
    cursos_por_grupo: Dict[str, tuple] = {}
    for oferta in instancia.ofertas_no_regulares:
        demanda_franja_por_grupo[oferta.grupo_simultaneidad] = max(
            demanda_franja_por_grupo.get(oferta.grupo_simultaneidad, 0), oferta.bloques_semanales
        )
        cursos_por_grupo[oferta.grupo_simultaneidad] = oferta.cursos
    for grupo, demanda in demanda_franja_por_grupo.items():
        for c in cursos_por_grupo[grupo]:
            demanda_por_curso[c] = demanda_por_curso.get(c, 0) + demanda

    # 3b) Asignaciones fijas exógenas ("Minor", etc.) — cuentan contra el
    # tope semanal del curso por (día, orden) DISTINTO ocupado, no por
    # cantidad de filas: varias ofertas (ej. "Minor G1/G2/G3") pueden ser
    # alternativas simultáneas en el MISMO (día, orden) para el mismo par de
    # cursos — son secciones paralelas, no bloques adicionales — así que se
    # deduplican igual que ``bloques_fijos`` en ``construccion.py``.
    bloques_fijos_por_curso: Dict[str, set] = {}
    for af in instancia.asignaciones_fijas:
        for c in af.cursos:
            bloques_fijos_por_curso.setdefault(c, set()).add((af.dia, af.orden))
    for c, bloques in bloques_fijos_por_curso.items():
        demanda_por_curso[c] = demanda_por_curso.get(c, 0) + len(bloques)

    for codigo, demanda in demanda_por_curso.items():
        if demanda > total_bloques_semana:
            problemas.append(
                f"Curso {codigo}: demanda semanal ({demanda} bloques) excede los "
                f"{total_bloques_semana} bloques de clase disponibles en la semana."
            )

    # 4) Déficit agregado de horas-docente (cargas regulares).
    for carga in instancia.cargas:
        candidatos = carga.habilitados
        if carga.asignatura == ASIGNATURA_ORIENTACION and carga.curso in instancia.jefatura:
            candidatos = (instancia.jefatura[carga.curso],)
        disponibilidad_max = 0
        for d in candidatos:
            docente = instancia.docentes.get(d)
            if docente is None:
                continue
            disponibilidad_max += sum(
                1 for dia in instancia.dias for p in instancia.periodos if p.tipo == "clase"
                and docente.disponible(dia, p.orden)
            )
        if candidatos and disponibilidad_max < carga.bloques_semanales:
            problemas.append(
                f"'{carga.asignatura}' en {carga.curso}: la disponibilidad combinada de sus "
                f"docentes elegibles ({disponibilidad_max} bloques) no alcanza para cubrir "
                f"los {carga.bloques_semanales} bloques semanales exigidos."
            )

    # 5) RCP.03/04/05 — déficit de disponibilidad COMBINADA (intersección) de
    #    los docentes de una franja: todos deben coincidir libres a la vez.
    por_grupo: Dict[str, list] = {}
    for oferta in instancia.ofertas_no_regulares:
        por_grupo.setdefault(oferta.grupo_simultaneidad, []).append(oferta)

    # 5b) RCP.03 punto 3 / RCP.04 / RCP.05 exigen carga semanal IGUAL para
    # todas las secciones abiertas de un mismo grupo de simultaneidad (todas
    # ocurren en los mismos bloques, así que no pueden pedir cantidades
    # distintas de esos bloques). Si el dato de origen trae valores
    # distintos, construir_nodos_franja (construccion.py) usaría la mayor
    # como demanda del nodo — lo que sobre-asignaría horas a la(s) sección(es)
    # más liviana(s) sin que nadie se entere. Se avisa acá en vez de eso.
    for grupo, ofertas in por_grupo.items():
        cargas_declaradas = {o.bloques_semanales for o in ofertas}
        if len(cargas_declaradas) > 1:
            problemas.append(
                f"Grupo '{grupo}': las secciones declaran cargas semanales distintas "
                f"{sorted(cargas_declaradas)} — todas las secciones de un mismo grupo de "
                f"simultaneidad deben pedir la misma cantidad de bloques semanales "
                f"(ocurren en los mismos bloques). Corrige el dato de origen."
            )

    # 5c) RLE.07 sobre las 3 modalidades no regulares — el docente de cada
    # oferta viene FIJO desde el dato de origen (no lo elige el solver), así
    # que acá solo se VALIDA que esté habilitado, igual que ya se hace para
    # cargas regulares. Si ``habilitados`` viene vacío (instancia sin ese
    # dato — ej. armada a mano), no se valida: no se inventa un chequeo que
    # el dato no puede respaldar.
    for oferta in instancia.ofertas_no_regulares:
        if not oferta.habilitados:
            continue
        if oferta.docente not in oferta.habilitados:
            problemas.append(
                f"Oferta no regular '{oferta.asignatura}' ({oferta.agrupamiento}, {oferta.seccion}): "
                f"el docente asignado ('{oferta.docente}') no figura entre los habilitados "
                f"{sorted(oferta.habilitados)} — revisar 'Habilitaciones' en el dato de origen."
            )

    for grupo, ofertas in por_grupo.items():
        demanda = max(o.bloques_semanales for o in ofertas)
        docentes_grupo = [instancia.docentes.get(o.docente) for o in ofertas]
        if any(d is None for d in docentes_grupo):
            faltantes = [o.docente for o in ofertas if instancia.docentes.get(o.docente) is None]
            problemas.append(f"Grupo '{grupo}': docente(s) inexistente(s) en Docentes: {faltantes}")
            continue
        bloques_comunes = sum(
            1 for dia in instancia.dias for p in instancia.periodos if p.tipo == "clase"
            and all(d.disponible(dia, p.orden) for d in docentes_grupo)
        )
        if bloques_comunes < demanda:
            problemas.append(
                f"Grupo '{grupo}': la disponibilidad EN COMÚN de sus docentes "
                f"({bloques_comunes} bloques) no alcanza para los {demanda} bloques semanales exigidos."
            )

    return ChequeoFactibilidad(ok=(len(problemas) == 0), problemas=problemas)
