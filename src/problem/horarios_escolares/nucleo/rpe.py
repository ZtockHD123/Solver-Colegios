"""
Preferencias blandas — RPE.02, RPE.03, RPE.04, RPE.05
=========================================================
A diferencia de RLE/RCP/RJE/RLD, estas NUNCA hacen que una solución sea
infactible (Documentacion_Proyecto.md (Parte III) §3.2: "siempre se evalúan sobre
Grupo C y nunca vuelven infactible una solución — solo penalizan su
calidad en la FO"). Se suman al fitness con pesos chicos (mucho menores
que las penalizaciones duras) para no competir con RCP.01/RLD contra la
factibilidad, solo para preferir, entre soluciones igual de factibles, la
que mejor respeta estas preferencias.

RPE.01 (compactación / huecos internos) NO está acá — se cumple gratis al
minimizar Perm^Fis (Span), porque con contenido activo fijo, minimizar el
Span es matemáticamente equivalente a minimizar los huecos internos.
"""

from typing import Dict, List, Tuple

from problem.horarios_escolares.nucleo.completar import GrupoB
from problem.horarios_escolares.nucleo.construccion import ResultadoConstruccion
from problem.horarios_escolares.instancia import Instancia

PESO_RPE02_MANANA = 15       # por bloque de alta carga cognitiva fuera de la mañana
PESO_RPE03_DISTRIBUCION = 25  # por día de menos de los exigidos
PESO_RPE04_CONTINUIDAD = 10   # por bloque fuera de [MinRun, MaxRun]
PESO_RPE05_NO_LECTIVO = 5     # por minuto de hueco docente fragmentado (<90 min)


def _min_dias_exigidos(instancia: Instancia, bloques_semanales: int) -> int:
    if bloques_semanales <= 1:
        return 1
    return instancia.dias_min_por_bloques.get(bloques_semanales, 2)


def _penalizacion_rpe02(instancia: Instancia, resultado: ResultadoConstruccion) -> float:
    if not instancia.asignaturas_alta_carga or not instancia.periodos_manana:
        return 0.0
    penal = 0.0
    for nodo in resultado.nodos:
        if nodo.tipo != "regular" or nodo.etiqueta not in instancia.asignaturas_alta_carga:
            continue
        for _dia, orden in nodo.bloques_asignados:
            if orden not in instancia.periodos_manana:
                penal += PESO_RPE02_MANANA
    return penal


def _penalizacion_rpe03(instancia: Instancia, resultado: ResultadoConstruccion) -> float:
    penal = 0.0
    for nodo in resultado.nodos:
        if nodo.tipo != "regular" or not nodo.bloques_asignados:
            continue
        dias_usados = {dia for dia, _orden in nodo.bloques_asignados}
        exigidos = _min_dias_exigidos(instancia, nodo.demanda)
        if len(dias_usados) < exigidos:
            penal += (exigidos - len(dias_usados)) * PESO_RPE03_DISTRIBUCION
    return penal


def _runs(ordenes_ordenados: List[int]) -> List[int]:
    """Largos de las corridas de enteros consecutivos en una lista ordenada."""
    if not ordenes_ordenados:
        return []
    runs = []
    inicio = ordenes_ordenados[0]
    largo = 1
    for anterior, actual in zip(ordenes_ordenados, ordenes_ordenados[1:]):
        if actual == anterior + 1:
            largo += 1
        else:
            runs.append(largo)
            largo = 1
    runs.append(largo)
    return runs


def _penalizacion_rpe04(instancia: Instancia, resultado: ResultadoConstruccion) -> float:
    """A diferencia de RPE.02/RPE.03, acá SÍ entran los nodos de franja
    (Optativa / Plan diferenciado): la continuidad le importa igual a un
    optativo de 2 bloques que a Matemáticas. En la parrilla real del colegio
    las franjas son el caso mejor resuelto — 97.7% de sus bloques van en
    corridas de largo >= 2 — así que dejarlas fuera de la medición era
    justamente lo que permitía al solver desparramarlas sin costo."""
    penal = 0.0
    for nodo in resultado.nodos:
        if not nodo.bloques_asignados:
            continue
        por_dia: Dict[str, List[int]] = {}
        for dia, orden in nodo.bloques_asignados:
            por_dia.setdefault(dia, []).append(orden)
        for _dia, ordenes in por_dia.items():
            for largo in _runs(sorted(ordenes)):
                if largo < instancia.min_run_preferido:
                    penal += (instancia.min_run_preferido - largo) * PESO_RPE04_CONTINUIDAD
                elif largo > instancia.max_run_preferido:
                    penal += (largo - instancia.max_run_preferido) * PESO_RPE04_CONTINUIDAD
    return penal


def _penalizacion_rpe05(instancia: Instancia, resultado: ResultadoConstruccion, grupo_b: GrupoB) -> float:
    """Penaliza huecos docentes (tiempo sin clase/recreo/colación DENTRO de
    su jornada del día) más cortos que el mínimo preferido — un hueco así
    de corto no alcanza para nada útil, mejor que no exista o que sea más
    largo (ver Documentacion_Proyecto.md (Parte IV), RPE.05)."""
    offsets: Dict[int, Tuple[int, int]] = {}
    acumulado = 0
    for p in sorted(instancia.periodos, key=lambda p: p.orden):
        offsets[p.orden] = (acumulado, acumulado + p.duracion_min)
        acumulado += p.duracion_min

    activos: Dict[Tuple[str, str], List[int]] = {}
    for docente, dia, orden in resultado.ocupacion_docente:
        activos.setdefault((docente, dia), []).append(orden)
    for docente, dia, orden in grupo_b.recreo_docente:
        activos.setdefault((docente, dia), []).append(orden)
    for docente, dia, orden in grupo_b.colacion_docente:
        activos.setdefault((docente, dia), []).append(orden)

    ordenes_dia = [p.orden for p in instancia.periodos]

    penal = 0.0
    for (_docente, _dia), ordenes in activos.items():
        if len(ordenes) < 2:
            continue
        ordenes_activos = sorted(ordenes)
        primero, ultimo = ordenes_activos[0], ordenes_activos[-1]
        activos_set = set(ordenes_activos)
        rango = [o for o in ordenes_dia if primero <= o <= ultimo]

        hueco_actual_min = 0
        for o in rango:
            if o in activos_set:
                if 0 < hueco_actual_min < instancia.no_lectivo_min_preferido:
                    penal += (instancia.no_lectivo_min_preferido - hueco_actual_min) * PESO_RPE05_NO_LECTIVO
                hueco_actual_min = 0
            else:
                hueco_actual_min += offsets[o][1] - offsets[o][0]
        if 0 < hueco_actual_min < instancia.no_lectivo_min_preferido:
            penal += (instancia.no_lectivo_min_preferido - hueco_actual_min) * PESO_RPE05_NO_LECTIVO

    return penal


def calcular_penalizacion_rpe(instancia: Instancia, resultado: ResultadoConstruccion, grupo_b: GrupoB) -> float:
    return (
        _penalizacion_rpe02(instancia, resultado)
        + _penalizacion_rpe03(instancia, resultado)
        + _penalizacion_rpe04(instancia, resultado)
        + _penalizacion_rpe05(instancia, resultado, grupo_b)
    )
