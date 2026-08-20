"""
Verificación de jornada laboral docente — RLD.01, RLD.02, RLD.05, RLD.06
============================================================================
"Verificación tardía sobre Grupo C" (Documentacion_Proyecto.md (Parte III) §6.6,
Nivel 4): solo se pueden comprobar DESPUÉS de fijar Grupo A + Grupo B y
derivar los agregados por docente (T_L, J_FxDoc, Span diario, T_R). Si
fallan, la causa siempre es rastreable a una decisión concreta de esos
grupos para ese docente puntual — por eso se listan por docente/día en vez
de solo contar cuántas violaciones hay.

Solo se verifica para docentes con ``jornada_contractual_min`` definido —
si no hay dato, no se inventa: esas restricciones simplemente no aplican
para ese docente (mismo criterio que el resto del modelo).

RLD.02 y RLD.06 quedan marcadas como NO bloqueantes (``dura=False``) por una
razón concreta, no por comodidad: ambas comparan tiempo lectivo contra
tiempo no-lectivo/recreo, y el modelo deja ``n_{d,s,p}`` (no lectivo
programado) en 0 por simplificación explícita (completar.py, §6.5 punto 4).
Sin "n" que rellene la jornada, cualquier docente con carga liviana que no
alcance a cruzar un recreo dentro de su franja activa queda con
T_L == J_FxDoc exactamente — violaría RLD.02 SIEMPRE, pase lo que pase en
el vector de prioridades, porque nada en la construcción reserva ese
tiempo. Bloquear ``factible`` por algo que ninguna búsqueda puede
satisfacer no sirve; se penalizan igual (para preferir soluciones que sí
dejen margen) pero no vetan la solución. RLD.01/RLD.05 no tienen ese
problema — se mantienen duras.
"""

from dataclasses import dataclass
from typing import List

from problem.horarios_escolares.completar import GrupoB
from problem.horarios_escolares.construccion import ResultadoConstruccion
from problem.horarios_escolares.instancia import Instancia

RESTRICCIONES_DURAS = {"RLD.01", "RLD.05"}
RESTRICCIONES_BLANDAS = {"RLD.02", "RLD.06"}


@dataclass
class ViolacionJornada:
    codigo: str  # "RLD.01" | "RLD.02" | "RLD.05" | "RLD.06"
    docente: str
    detalle: str

    @property
    def dura(self) -> bool:
        return self.codigo in RESTRICCIONES_DURAS


def _minutos_por_docente(pares, instancia: Instancia):
    """pares: iterable de (docente,dia,orden) -> {docente: minutos totales}."""
    offsets = {p.orden: p.duracion_min for p in instancia.periodos}
    totales = {}
    for docente, _dia, orden in pares:
        totales[docente] = totales.get(docente, 0) + offsets.get(orden, 0)
    return totales


def verificar_jornada_laboral(
    instancia: Instancia, resultado: ResultadoConstruccion, grupo_b: GrupoB
) -> List[ViolacionJornada]:
    from problem.horarios_escolares.objetivo import spans_por_docente_dia  # evita import circular

    violaciones: List[ViolacionJornada] = []

    t_lectivo = _minutos_por_docente(resultado.ocupacion_docente.keys(), instancia)
    t_recreo = _minutos_por_docente(grupo_b.recreo_docente, instancia)
    t_colacion = _minutos_por_docente(grupo_b.colacion_docente, instancia)
    spans = spans_por_docente_dia(instancia, resultado, grupo_b)

    for nombre, docente in instancia.docentes.items():
        if docente.jornada_contractual_min is None:
            continue  # sin dato -> no se verifica para este docente

        tl = t_lectivo.get(nombre, 0)
        tr = t_recreo.get(nombre, 0)
        tc = t_colacion.get(nombre, 0)
        j_fxdoc = tl + tr + tc  # n=0 siempre (ver completar.py)

        # RLD.01 — jornada máxima semanal (tope contractual, acotado además
        # por el tope legal absoluto de la instancia).
        limite = min(docente.jornada_contractual_min, instancia.jornada_max_legal_min)
        if j_fxdoc > limite:
            violaciones.append(ViolacionJornada(
                "RLD.01", nombre,
                f"jornada efectiva {j_fxdoc} min > límite {limite} min "
                f"(contractual {docente.jornada_contractual_min}, legal {instancia.jornada_max_legal_min})",
            ))

        # RLD.02 — proporción lectiva máxima sobre la jornada efectiva.
        if j_fxdoc > 0 and tl > instancia.psi_proporcion_lectiva * j_fxdoc:
            violaciones.append(ViolacionJornada(
                "RLD.02", nombre,
                f"lectivo {tl} min > {instancia.psi_proporcion_lectiva:.0%} de la jornada "
                f"efectiva ({j_fxdoc} min)",
            ))

        # RLD.05 — tope diario de permanencia laboral.
        for (doc_dia, dia), span in spans.items():
            if doc_dia != nombre:
                continue
            if span > instancia.max_permanencia_diaria_min:
                violaciones.append(ViolacionJornada(
                    "RLD.05", nombre,
                    f"{dia}: permanencia {span:.0f} min > tope diario "
                    f"{instancia.max_permanencia_diaria_min} min",
                ))

        # RLD.06 — recreo mínimo semanal, proporcional a lo lectivo.
        recreo_min_exigido = (
            instancia.recreo_min_por_hora_pedagogica / instancia.minutos_hora_pedagogica
        ) * tl
        if tr < recreo_min_exigido:
            violaciones.append(ViolacionJornada(
                "RLD.06", nombre,
                f"recreo semanal {tr} min < mínimo exigido {recreo_min_exigido:.1f} min "
                f"({instancia.recreo_min_por_hora_pedagogica} min por cada "
                f"{instancia.minutos_hora_pedagogica} min lectivos)",
            ))

    return violaciones
