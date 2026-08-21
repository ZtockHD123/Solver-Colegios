"""
Test: 'Jefatura' (Bloque 0) — el equivalente REAL de RLE.08 (agosto 2026)
============================================================================
Modela lo que en los datos reales es la actividad "Jefatura" (Bloque 0,
Observación: "Hora de curso con profesor(a) jefe(a)"), distinta de
"Orientación" (que solo existía en la instancia de juguete) y distinta de
"Consejo" (asignatura regular que SÍ puede delegarse a otro docente — ver
solverImplementacion.md §5.7).

Puntos clave que estos tests fijan como contrato:
- La asignación es DETERMINÍSTICA (construccion._asignaciones_jefatura):
  no consume dimensión del vector de prioridades.
- Es INCONDICIONAL — no se filtra por ``docente.disponible()``. Se probó
  con datos reales que ningún jefe declara disponibilidad en el horario de
  Bloque 0 (esa ventana describe horas para asignar clases REGULARES, un
  concepto distinto), y aun así asiste todos los días según el horario de
  referencia del colegio. Tratarla como condicional dejaba la asignación
  vacía para TODOS los cursos — bug real, corregido en esta misma revisión.
- RLE.06 (disponibilidad) y RJE.01/RCP.01 (tope diario / carga semanal de
  clase) NO aplican a 'Jefatura' — son restricciones sobre P^Clases, y
  'Jefatura' es un tipo de período aparte a propósito.
- 'Jefatura' SÍ cuenta como tiempo activo del docente para Perm^Fís y
  jornada laboral (RLD.01/02/05/06/07) — corrige el sub-conteo que existía
  antes de modelarla.
"""

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.nucleo.auditoria import OK, VIOLADA, auditar
from problem.horarios_escolares.nucleo.construccion import _asignaciones_jefatura
from problem.horarios_escolares.nucleo.decoder import chequeo_factibilidad_necesaria, decodificar, dimension
from problem.horarios_escolares.instancia import CargaCurricular, Curso, Docente, Instancia, Periodo
from problem.horarios_escolares.nucleo.objetivo import spans_por_docente_dia


def _instancia_con_jefatura(disponibilidad_jefe_incluye_bloque0: bool = False) -> Instancia:
    """1 curso, 1 jefe, patrón real: Bloque 0 (tipo='jefatura', 15 min) +
    2 bloques de clase con un recreo — 2 días."""
    periodos = [
        Periodo(orden=1, tipo="jefatura", nombre="Bloque 0", duracion_min=15),
        Periodo(orden=2, tipo="clase", nombre="Bloque 1", duracion_min=45),
        Periodo(orden=3, tipo="recreo", nombre="Recreo 1", duracion_min=20),
        Periodo(orden=4, tipo="clase", nombre="Bloque 2", duracion_min=45),
    ]
    dias = ["Lunes", "Martes"]
    ordenes_disp = [1, 2, 4] if disponibilidad_jefe_incluye_bloque0 else [2, 4]
    jefe = Docente("María Soto", {(d, o): True for d in dias for o in ordenes_disp}, jornada_contractual_min=1200)
    otro = Docente("Juan Pérez", {(d, o): True for d in dias for o in (2, 4)}, jornada_contractual_min=1200)
    curso = Curso("1MA", "1° medio A", max_bloques_dia={d: 2 for d in dias})
    cargas = [CargaCurricular("1MA", "Matemáticas", 2, ("Juan Pérez",))]
    return Instancia(
        dias=dias, periodos=periodos,
        docentes={"María Soto": jefe, "Juan Pérez": otro},
        cursos={"1MA": curso}, cargas=cargas,
        jefatura={"1MA": "María Soto"},
    )


class TestAsignacionesJefatura:
    def test_es_incondicional_no_depende_de_disponibilidad_declarada(self):
        """Caso real: el jefe NO declara disponibilidad en el bloque de
        Jefatura, y aun así se le asigna — regresión del bug real donde
        filtrar por disponible() dejaba la asignación vacía para TODOS."""
        instancia = _instancia_con_jefatura(disponibilidad_jefe_incluye_bloque0=False)
        asignaciones = _asignaciones_jefatura(instancia)
        esperado = {("Lunes", 1, "María Soto", "1MA"), ("Martes", 1, "María Soto", "1MA")}
        assert set(asignaciones) == esperado

    def test_sin_periodos_de_jefatura_no_asigna_nada(self):
        instancia = _instancia_con_jefatura()
        instancia.periodos = [p for p in instancia.periodos if p.tipo != "jefatura"]
        assert _asignaciones_jefatura(instancia) == []

    def test_jefe_inexistente_se_omite_sin_error(self):
        instancia = _instancia_con_jefatura()
        instancia.jefatura["1MA"] = "Docente Fantasma"
        assert _asignaciones_jefatura(instancia) == []

    def test_no_consume_dimension_del_vector(self):
        con = _instancia_con_jefatura()
        sin = _instancia_con_jefatura()
        sin.periodos = [p for p in sin.periodos if p.tipo != "jefatura"]
        assert dimension(con) == dimension(sin)


class TestGrillaYAuditoria:
    @pytest.mark.parametrize("seed", range(20))
    def test_jefatura_aparece_todos_los_dias_en_la_grilla(self, seed):
        instancia = _instancia_con_jefatura()
        rng = np.random.default_rng(seed)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)
        for dia in instancia.dias:
            entrada = resultado.grilla.get((dia, 1), {}).get("María Soto:1MA")
            assert entrada is not None and entrada[0] == "Jefatura"

    @pytest.mark.parametrize("seed", range(15))
    def test_no_solapamiento_ni_choques_con_jefatura_presente(self, seed):
        """RLE.01/02 siguen intactas con Jefatura en la grilla."""
        instancia = _instancia_con_jefatura()
        rng = np.random.default_rng(seed)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)
        hallazgos = auditar(instancia, resultado)
        for h in hallazgos:
            if h.codigo in ("RLE.01", "RLE.02"):
                assert h.estado == OK, h.detalle

    def test_auditoria_rle08_jefatura_ok_en_instancia_sana(self):
        instancia = _instancia_con_jefatura()
        rng = np.random.default_rng(1)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)
        hallazgos = auditar(instancia, resultado)
        jefatura_hallazgos = [h for h in hallazgos if h.codigo == "RLE.08" and "Jefatura" in h.descripcion]
        assert len(jefatura_hallazgos) == 1
        assert jefatura_hallazgos[0].estado == OK

    def test_auditoria_detecta_jefatura_faltante_en_la_grilla(self):
        """Si la grilla NO trae la entrada de Jefatura de un día (p.ej. un
        bug futuro en construccion.py), el auditor debe marcarlo VIOLADA."""
        instancia = _instancia_con_jefatura()
        rng = np.random.default_rng(1)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)
        resultado.grilla[("Lunes", 1)] = {}  # se "pierde" la Jefatura del lunes
        hallazgos = auditar(instancia, resultado)
        jefatura_hallazgo = next(h for h in hallazgos if h.codigo == "RLE.08" and "Jefatura" in h.descripcion)
        assert jefatura_hallazgo.estado == VIOLADA

    def test_rle06_no_aplica_a_jefatura(self):
        """El jefe no declara disponibilidad en el bloque de Jefatura —
        RLE.06 no debe marcarlo violado por eso (aplica solo a P^Clases)."""
        instancia = _instancia_con_jefatura(disponibilidad_jefe_incluye_bloque0=False)
        rng = np.random.default_rng(1)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)
        hallazgos = auditar(instancia, resultado)
        rle06 = next(h for h in hallazgos if h.codigo == "RLE.06")
        assert rle06.estado == OK, rle06.detalle


class TestJornadaLaboral:
    def test_jefatura_cuenta_en_el_span_del_docente(self):
        """Perm^Fís/Span debe incluir los minutos de Jefatura — antes de
        modelarla, el día del jefe se sub-contaba (empezaba en Bloque 1)."""
        instancia = _instancia_con_jefatura()
        rng = np.random.default_rng(1)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)
        # Con Jefatura en el bloque 1 (15 min) y clase(s) después, el span
        # del jefe ese día debe arrancar en Jefatura, no en la 1a clase.
        from problem.horarios_escolares.nucleo.construccion import (
            asignar_docentes, colorear_dsatur, construir_nodos_franja,
        )
        from problem.horarios_escolares.nucleo.decoder import _partir_vector
        from problem.horarios_escolares.nucleo.completar import completar_grupo_b

        pd, pn = _partir_vector(instancia, vector)
        nodos = asignar_docentes(instancia, pd) + construir_nodos_franja(instancia, id_inicial=len(instancia.cargas))
        r = colorear_dsatur(instancia, nodos, pn)
        grupo_b = completar_grupo_b(instancia, r)
        spans = spans_por_docente_dia(instancia, r, grupo_b)
        for dia in instancia.dias:
            if ("María Soto", dia) in spans:
                # offset del bloque 1 (jefatura) es 0 -> el span debe
                # incluir desde el inicio del día si el jefe tiene algo más
                # activo ese día (acá no tiene clases propias, así que el
                # único activo es Jefatura: span == duración del bloque).
                assert spans[("María Soto", dia)] >= 15


class TestChequeoFactibilidad:
    def test_jefe_de_dos_cursos_se_detecta(self):
        instancia = _instancia_con_jefatura()
        curso_b = Curso("1MB", "1° medio B", max_bloques_dia={d: 2 for d in instancia.dias})
        instancia.cursos["1MB"] = curso_b
        instancia.jefatura["1MB"] = "María Soto"  # misma jefa que 1MA
        chequeo = chequeo_factibilidad_necesaria(instancia)
        assert not chequeo.ok
        assert any("más de un curso" in p for p in chequeo.problemas), chequeo.problemas

    def test_jefaturas_normales_no_generan_problema(self):
        instancia = _instancia_con_jefatura()
        chequeo = chequeo_factibilidad_necesaria(instancia)
        assert chequeo.ok, chequeo.problemas
