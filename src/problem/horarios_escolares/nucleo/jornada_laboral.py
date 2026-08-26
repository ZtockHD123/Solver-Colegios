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

- **RLD.06 (recreo mínimo semanal) — RESUELTA por decisión de equipo
  (22-ago-2026): la gobierna el horario propio del colegio, no la fórmula.**
  La investigación original (dejada documentada más abajo, sigue siendo
  correcta como diagnóstico) había encontrado que forzar dura la fórmula
  proporcional (``r/t × T_L``) era inviable: ``T_R`` (recreo REALMENTE
  acreditado, ver RLD.04/``completar.py``) depende de la TOPOLOGÍA del
  horario construido (que el docente quede "intermedio" a un recreo), no de
  ningún dato de entrada — un docente de carga liviana cuyos 1-2 bloques no
  caigan junto a un recreo saca ``T_R=0`` sin importar nada más.

  Decisión: el colegio se rige exclusivamente por su propio horario de
  recreos, fijo (20 y 15 minutos, ver ``Periodo`` con ``tipo="recreo"``) —
  la pregunta relevante deja de ser "¿alcanza el mínimo legal?" y pasa a
  ser "¿el docente recibió el recreo real que el horario del colegio ya
  define?", que es exactamente lo que RLD.04 garantiza por construcción.
  Con eso, RLD.06 pasa a `RESTRICCIONES_DURAS` (nunca falla, mismo
  mecanismo que RLD.04) y ``verificar_jornada_laboral`` ya NO genera
  ``ViolacionJornada`` con este código.

  **La fórmula legal NO se eliminó** — a pedido explícito, se sigue
  calculando (``recreo_min_exigido``) porque tiene valor informativo real:
  permite mostrar, por docente, cuántos minutos exigiría la ley (Ley
  20.903, art. 129 D.S. 453 MINEDUC) contra los minutos reales que el
  horario del colegio efectivamente le da — sin que esa comparación
  bloquee ni penalice nada. Ver ``detalle_recreo_legal()`` más abajo: es
  una función aparte, informativa, que no participa de
  ``verificar_jornada_laboral`` ni del fitness.

  Antigua investigación (contexto, ya no determina el resultado): se probó
  forzarla dura sobre ``colegio_real.json`` comparando contra la fórmula —
  la mayoría de los docentes de carga liviana (las franjas Optativa/
  Electiva/Diferenciado tienen 20 de esas) quedaban con ``T_R=0`` según
  cómo cayera su horario en cada vector, volviendo la instancia
  prácticamente infactible siempre, sin que la metaheurística pudiera
  hacer nada al respecto.
"""

from dataclasses import dataclass
from typing import Dict, List, Tuple

from problem.horarios_escolares.nucleo.completar import GrupoB
from problem.horarios_escolares.nucleo.construccion import ResultadoConstruccion
from problem.horarios_escolares.instancia import Instancia

RESTRICCIONES_DURAS = {"RLD.01", "RLD.02", "RLD.05", "RLD.06"}
RESTRICCIONES_BLANDAS = set()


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

        # RLD.06 — resuelta por decisión de equipo (ver docstring del
        # módulo): el recreo real del horario del colegio ya la satisface
        # por construcción (mismo mecanismo que RLD.04), así que no hay
        # ninguna fórmula que evaluar acá — nunca se agrega una
        # ViolacionJornada con este código. La fórmula legal se sigue
        # calculando, pero solo con fines informativos: ver
        # ``detalle_recreo_legal()``.

    return violaciones


def detalle_recreo_legal(
    instancia: Instancia, resultado: ResultadoConstruccion, grupo_b: GrupoB
) -> Dict[str, Tuple[float, float]]:
    """RLD.06, con fines informativos únicamente (decisión de equipo,
    22-ago-2026) — NO participa de ``verificar_jornada_laboral`` ni del
    fitness: el cumplimiento real de RLD.06 lo gobierna el horario propio
    del colegio (RLD.04), no esta fórmula.

    Para cada docente con ``jornada_contractual_min`` definido, retorna
    ``{docente: (recreo_real_min, recreo_minimo_legal_min)}``:

    - ``recreo_real_min``: minutos de recreo que el horario del colegio
      efectivamente le dio esa semana (``T_R``, igual que en RLD.04).
    - ``recreo_minimo_legal_min``: lo que la fórmula legal exigiría
      (Ley 20.903, art. 129 D.S. 453 MINEDUC — ``r`` minutos de recreo por
      cada ``t`` minutos lectivos), calculado sobre el mismo ``T_L`` que usa
      RLD.02, solo para poder comparar cuánto exigiría la ley contra lo que
      el colegio realmente entrega.
    """
    t_lectivo = _minutos_por_docente(resultado.ocupacion_docente.keys(), instancia)
    t_recreo = _minutos_por_docente(grupo_b.recreo_docente, instancia)

    detalle: Dict[str, Tuple[float, float]] = {}
    for nombre, docente in instancia.docentes.items():
        if docente.jornada_contractual_min is None:
            continue  # sin dato -> no se verifica para este docente (mismo criterio que el resto)
        tl = t_lectivo.get(nombre, 0)
        tr = t_recreo.get(nombre, 0)
        recreo_min_exigido = (
            instancia.recreo_min_por_hora_pedagogica / instancia.minutos_hora_pedagogica
        ) * tl
        detalle[nombre] = (tr, recreo_min_exigido)
    return detalle
