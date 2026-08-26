"""
Test: RLD.06 (recreo mínimo semanal) — decisión de equipo, 22-ago-2026
============================================================================
El cumplimiento real de RLD.06 lo gobierna el horario propio del colegio
(recreos fijos de 20/15 min) — lo mismo que ya garantiza RLD.04 por
construcción. La fórmula legal proporcional (Ley 20.903, art. 129 D.S. 453
MINEDUC) NO se eliminó: se sigue calculando en
``jornada_laboral.detalle_recreo_legal()``, pero solo con fines
informativos — no participa de ``verificar_jornada_laboral()`` ni del
fitness, así que nunca bloquea ``factible`` ni penaliza, sin importar qué
tan por debajo del mínimo legal quede un docente.
"""

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.nucleo.auditoria import OK, auditar
from problem.horarios_escolares.nucleo.decoder import decodificar, dimension
from problem.horarios_escolares.nucleo.jornada_laboral import RESTRICCIONES_BLANDAS, RESTRICCIONES_DURAS
from problem.horarios_escolares.instancia import CargaCurricular, Curso, Docente, Instancia, Periodo


def _instancia_docente_carga_liviana(jornada_contractual_min=1200):
    """1 docente con un solo bloque, lejos de cualquier recreo — el caso
    que, con la fórmula proporcional antigua, violaba RLD.06 casi siempre."""
    periodos = [
        Periodo(orden=1, tipo="clase", nombre="B1", duracion_min=45),
        Periodo(orden=2, tipo="recreo", nombre="R1", duracion_min=20),
        Periodo(orden=3, tipo="clase", nombre="B2", duracion_min=45),
    ]
    dias = ["Lunes"]
    docente = Docente("Ana", {(dias[0], 1): True}, jornada_contractual_min=jornada_contractual_min)
    curso = Curso("1MA", "1° medio A", max_bloques_dia={dias[0]: 2})
    cargas = [CargaCurricular("1MA", "Arte", 1, ("Ana",))]
    return Instancia(dias=dias, periodos=periodos, docentes={"Ana": docente},
                      cursos={"1MA": curso}, cargas=cargas)


class TestRLD06YaNoGeneraViolacion:
    def test_no_esta_en_blandas_esta_en_duras(self):
        assert "RLD.06" in RESTRICCIONES_DURAS
        assert "RLD.06" not in RESTRICCIONES_BLANDAS

    def test_docente_de_carga_liviana_lejos_de_un_recreo_no_viola_rld06(self):
        """Antes de la decisión de equipo, este caso (1 bloque, sin cruzar
        recreo, T_R=0) violaba la fórmula proporcional casi siempre. Ahora
        RLD.06 nunca debe aparecer en detalle_jornada, sin importar esto."""
        instancia = _instancia_docente_carga_liviana()
        rng = np.random.default_rng(0)
        vector = rng.uniform(0, 1, dimension(instancia))
        r = decodificar(instancia, vector)
        rld06 = [v for v in r.diagnostico.detalle_jornada if v.codigo == "RLD.06"]
        assert not rld06, f"RLD.06 ya no debería generar violaciones: {rld06}"


class TestDetalleRecreoLegal:
    """``detalle_recreo_legal()`` recibe el ``ResultadoConstruccion`` de
    ``colorear_dsatur`` (mismo nivel que ``evaluar()``, ver objetivo.py) —
    no el ``ResultadoDecodificacion`` de más alto nivel que retorna
    ``decodificar()``. Por eso estos tests leen el valor ya calculado en
    ``diagnostico.detalle_recreo_legal`` (así es como lo consume
    ``auditoria.py`` en la práctica), en vez de llamar la función directo."""

    def test_calcula_para_cada_docente_con_jornada_contractual(self):
        instancia = _instancia_docente_carga_liviana()
        rng = np.random.default_rng(0)
        vector = rng.uniform(0, 1, dimension(instancia))
        r = decodificar(instancia, vector)
        detalle = r.diagnostico.detalle_recreo_legal
        assert "Ana" in detalle
        real, legal = detalle["Ana"]
        assert real >= 0 and legal >= 0

    def test_docente_sin_jornada_contractual_no_aparece(self):
        instancia = _instancia_docente_carga_liviana(jornada_contractual_min=None)
        rng = np.random.default_rng(0)
        vector = rng.uniform(0, 1, dimension(instancia))
        r = decodificar(instancia, vector)
        assert r.diagnostico.detalle_recreo_legal == {}, (
            "sin jornada_contractual_min no se verifica, igual que el resto del modelo"
        )

    def test_formula_legal_coincide_con_r_sobre_t_por_lectivo(self):
        """r=4 min por cada t=45 min lectivos (default de Instancia) — con
        1 bloque de 45 min lectivos, el mínimo legal debe ser exactamente 4 min."""
        instancia = _instancia_docente_carga_liviana()
        assert instancia.recreo_min_por_hora_pedagogica == 4
        assert instancia.minutos_hora_pedagogica == 45
        rng = np.random.default_rng(0)
        vector = rng.uniform(0, 1, dimension(instancia))
        r = decodificar(instancia, vector)
        detalle = r.diagnostico.detalle_recreo_legal
        _real, legal = detalle["Ana"]
        # El mínimo legal debe ser proporcional al lectivo REAL de Ana (no
        # un valor fijo) — se deriva de la grilla en vez de asumir cuántos
        # bloques quedaron colocados (eso depende del vector/construcción).
        bloques_ana = sum(
            1 for entradas in r.grilla.values()
            for clave in entradas
            if clave.startswith("Ana:")
        )
        t_lectivo_esperado = bloques_ana * 45  # todos los períodos "clase" duran 45 min en esta instancia
        assert legal == pytest.approx((4 / 45) * t_lectivo_esperado)


class TestAuditoriaRLD06Informativa:
    def test_siempre_ok_incluso_bajo_el_minimo_legal(self):
        instancia = _instancia_docente_carga_liviana()
        rng = np.random.default_rng(0)
        vector = rng.uniform(0, 1, dimension(instancia))
        r = decodificar(instancia, vector)
        hallazgos = auditar(instancia, r)
        rld06 = next(h for h in hallazgos if h.codigo == "RLD.06")
        assert rld06.estado == OK

    def test_real_colegio_real_rld06_siempre_ok(self):
        ruta = os.path.join(
            os.path.dirname(__file__), "..", "src", "problem", "horarios_escolares",
            "Instances", "colegio_real.json",
        )
        if not os.path.exists(ruta):
            pytest.skip("colegio_real.json no existe")
        from problem.horarios_escolares.io.io_instancias import cargar_instancia_json

        instancia = cargar_instancia_json(ruta)
        rng = np.random.default_rng(0)
        vector = rng.uniform(0, 1, dimension(instancia))
        r = decodificar(instancia, vector)
        hallazgos = auditar(instancia, r)
        rld06 = next(h for h in hallazgos if h.codigo == "RLD.06")
        assert rld06.estado == OK, rld06.detalle
