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

**RLD.02 y RLD.06 — Documentacion cruda de restricciones ("Restricciones a
detalle") las lista a ambas explícitamente "Tipo: Dura". Se investigó cada
una por separado en agosto 2026, con resultado DISTINTO para cada una — no
es la misma causa raíz, así que no se resuelven igual:

- **RLD.02 (proporción lectiva ≤ 65%) — pasó a DURA, en dos pasos.**
  Primer intento (insuficiente por sí solo, quedó documentado en el
  historial): sumar a J_FxDoc las "Horas equiv. Prof. Jefe"/"Jefe Depto."
  ("Jornada contractual docente" → "Total horas equivalentes",
  ``Docente.horas_no_lectivas_semanales_min``) — dato real, antes
  ignorado por ``convertir_excel_fases.py``, pero insuficiente: probado
  contra ``colegio_real.json`` completo, 29 de 30 docentes seguían
  violando RLD.02 incluso con ese dato sumado, porque la mayoría de las
  cargas lectivas reales (450-1080 min/semana) son demasiado grandes para
  que 30-75 min de crédito administrativo alcancen a compensar.

  La causa real: el modelo original deja ``n_{d,s,p}`` (no lectivo) como
  variable LIBRE del solver, acotada solo por ``J_FxDoc ≤ J_Contr``
  (RLD.01) y por la disponibilidad del docente (RLE.06) — un solver EXACTO
  simplemente "rellena" con n todo lo que haga falta, hasta el techo de la
  jornada contractual, para satisfacer RLD.02 sin costo (nada en la FO
  penaliza usar n). Es decir: el J_FxDoc "correcto" para este chequeo NO es
  la suma de lo efectivamente agendado (T_L+T_recreo+T_colación+n_admin) —
  es cuánto ese total PODRÍA llegar a ser si el colegio reconoce como no
  lectivo todo lo que le sobra del contrato. Por eso, ``J_FxDoc`` para
  RLD.02 específicamente usa el TECHO contractual completo
  (``min(jornada_contractual_min, jornada_max_legal_min)``) en vez del
  agregado real — RLD.01 sigue usando el agregado real (T_L+T_recreo+
  T_colación+n_admin) sin cambios, para seguir detectando sobre-agendamiento
  de verdad. Confirmado: con este techo, colegio_real pasa de 29/30
  violaciones a un puñado real y explicable (ver
  ``docs/documentacion colegios/sugerencias_y_cambios.md``).

  Advertencia honesta que se mantiene: un docente cuya carga lectiva por sí
  sola YA excede el 65% de su jornada CONTRACTUAL completa (no solo de lo
  agendado) sigue quedando correctamente marcado — eso ya no es un
  artefacto del modelo, es una sobre-carga real que ni un solver exacto
  podría resolver sin bajarle horas lectivas a ese docente.

- **RLD.06 (recreo mínimo semanal) — SIGUE BLANDA.** A diferencia de
  RLD.02, acá "n" no ayuda en nada: RLD.06 compara ``T_R`` (recreo
  REALMENTE acreditado, ver RLD.04/``completar.py``) contra un mínimo
  proporcional a lo lectivo — y ``T_R`` depende exclusivamente de que el
  horario del docente quede pegado a un recreo "intermedio" (activo antes
  Y después). Un docente de carga liviana cuyos 1-2 bloques no caigan junto
  a un recreo saca ``T_R=0`` sin importar cuántas horas no lectivas
  administrativas tenga — no hay ningún dato de entrada que arregle esto,
  es la TOPOLOGÍA del horario construido. Forzarla dura volvería
  "infactible" (sin ninguna solución posible) cualquier instancia real con
  docentes de carga liviana — que es prácticamente todas (ver franjas
  Optativa/Electiva/Diferenciado en ``colegio_real.json``). Queda como
  sugerencia documentada en
  ``docs/documentacion colegios/sugerencias_y_cambios.md`` — el camino real
  sería que Nivel 2 (``construccion.py``) prefiera activamente ubicar la
  carga de estos docentes pegada a un recreo cuando sea gratis hacerlo, no
  un cambio de dato.
"""

from dataclasses import dataclass
from typing import List

from problem.horarios_escolares.nucleo.completar import GrupoB
from problem.horarios_escolares.nucleo.construccion import ResultadoConstruccion
from problem.horarios_escolares.instancia import Instancia

RESTRICCIONES_DURAS = {"RLD.01", "RLD.02", "RLD.05"}
RESTRICCIONES_BLANDAS = {"RLD.06"}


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
    from problem.horarios_escolares.nucleo.objetivo import spans_por_docente_dia  # evita import circular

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
        n = docente.horas_no_lectivas_semanales_min or 0
        j_fxdoc = tl + tr + tc + n

        # RLD.01 — jornada máxima semanal (tope contractual, acotado además
        # por el tope legal absoluto de la instancia).
        limite = min(docente.jornada_contractual_min, instancia.jornada_max_legal_min)
        if j_fxdoc > limite:
            violaciones.append(ViolacionJornada(
                "RLD.01", nombre,
                f"jornada efectiva {j_fxdoc} min > límite {limite} min "
                f"(contractual {docente.jornada_contractual_min}, legal {instancia.jornada_max_legal_min})",
            ))

        # RLD.02 — proporción lectiva máxima. Usa el TECHO contractual
        # completo, no el agregado realmente agendado (j_fxdoc de RLD.01):
        # n_{d,s,p} es variable libre del solver en el modelo original,
        # acotada solo por la jornada contractual — un solver exacto la
        # rellena sin costo hasta ese techo para satisfacer esto (ver
        # docstring del módulo). Si ni siquiera el techo alcanza, es una
        # sobre-carga lectiva real, no un artefacto de no modelar "n".
        techo_rld02 = limite
        if techo_rld02 > 0 and tl > instancia.psi_proporcion_lectiva * techo_rld02:
            violaciones.append(ViolacionJornada(
                "RLD.02", nombre,
                f"lectivo {tl} min > {instancia.psi_proporcion_lectiva:.0%} de la jornada "
                f"contractual ({techo_rld02} min)",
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
