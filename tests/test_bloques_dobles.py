"""
Test: regla de bloques dobles (adaptaciones_al_modelo.md A-17) y colación
estudiantil dura en construcción (A-18).

Regla acordada con el profesor guía (24-sep-2026):
- Una asignatura de ``asignaturas_en_pares`` con n bloques ocupa ceil(n/2)
  días: floor(n/2) dobles + 1 suelto si n es impar.
- Un doble son dos períodos de clase SEGUIDOS, sin recreo entre medio.
- Ninguna asignatura tiene 2 bloques no seguidos, ni 3, el mismo día.
- Si un doble no cabe, se parte en dos sueltos: penalizado para las
  asignaturas normales, permitido para las comodín.
- RJE.02: nunca se ocupan todos los períodos de colación estudiantil de un
  curso en un día que la requiere.
"""

import collections
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.familia_facil import DIR_INSTANCIAS
from problem.horarios_escolares.instancia import CargaCurricular, Curso, Docente, Instancia, Periodo
from problem.horarios_escolares.io.io_instancias import cargar_instancia_json, dict_a_instancia, instancia_a_dict
from problem.horarios_escolares.nucleo.construccion import (
    _sella_colacion_est,
    asignar_docentes,
    plan_unidades,
)
from problem.horarios_escolares.nucleo.decoder import decodificar, dimension
from problem.horarios_escolares.nucleo.objetivo import PENALIZACION_PAR_PARTIDO


@pytest.fixture(scope="module")
def colegio_real():
    return cargar_instancia_json(os.path.join(DIR_INSTANCIAS, "colegio_real.json"))


@pytest.fixture(scope="module")
def decodificaciones(colegio_real):
    d = dimension(colegio_real)
    return [decodificar(colegio_real, np.random.default_rng(s).random(d)) for s in range(3)]


def _instancia_chica(disponibles, en_pares=("Mat",), comodin=()):
    """Lunes y Martes; B1, B2, recreo, B3 (órdenes 1, 2, 3=recreo, 4). Un
    curso y una asignatura 'Mat' de 2 bloques con un solo docente, disponible
    solo en ``disponibles``."""
    periodos = [
        Periodo(1, "clase", "Bloque 1", 45),
        Periodo(2, "clase", "Bloque 2", 45),
        Periodo(3, "recreo", "Recreo 1", 20),
        Periodo(4, "clase", "Bloque 3", 45),
    ]
    dias = ["Lunes", "Martes"]
    docente = Docente("Ana", {b: True for b in disponibles})
    curso = Curso("1A", "Primero A", max_bloques_dia={d: 3 for d in dias})
    return Instancia(
        dias=dias, periodos=periodos, docentes={"Ana": docente}, cursos={"1A": curso},
        cargas=[CargaCurricular("1A", "Mat", 2, ("Ana",))],
        asignaturas_en_pares=en_pares, asignaturas_comodin_pares=comodin,
    )


class TestPlanUnidades:
    @pytest.mark.parametrize("bloques, esperado", [
        (1, (1,)), (2, (2,)), (3, (2, 1)), (4, (2, 2)), (5, (2, 2, 1)), (6, (2, 2, 2)), (7, (2, 2, 2, 1)),
    ])
    def test_dobles_mas_un_suelto_si_es_impar(self, bloques, esperado):
        assert plan_unidades(bloques) == esperado


class TestParesConsecutivos:
    def test_un_recreo_corta_el_par(self, colegio_real):
        pares = set(colegio_real.pares_consecutivos())
        # Bloque 2 (orden 3) -> Recreo 1 (orden 4) -> Bloque 3 (orden 5)
        assert (3, 5) not in pares
        # Bloque 4 (orden 6) -> Recreo 2 (orden 7) -> Bloque 5 (orden 8)
        assert (6, 8) not in pares
        # Bloque 0 (jefatura) tampoco forma par con Bloque 1
        assert (1, 2) not in pares

    def test_pares_validos_del_colegio(self, colegio_real):
        assert colegio_real.pares_consecutivos() == [(2, 3), (5, 6), (8, 9), (9, 10), (10, 11), (11, 12), (12, 13)]


class TestReglaSobreColegioReal:
    def test_ninguna_asignatura_con_dos_bloques_no_seguidos_ni_tres_el_mismo_dia(self, colegio_real, decodificaciones):
        pares = set(colegio_real.pares_consecutivos())
        for r in decodificaciones:
            for nodo in r.nodos:
                if not nodo.unidades:
                    continue
                por_dia = collections.defaultdict(list)
                for dia, orden in nodo.bloques_asignados:
                    por_dia[dia].append(orden)
                for dia, ordenes in por_dia.items():
                    assert len(ordenes) <= 2, (nodo.etiqueta, nodo.cursos, dia, ordenes)
                    if len(ordenes) == 2:
                        assert tuple(sorted(ordenes)) in pares, (nodo.etiqueta, nodo.cursos, dia, ordenes)

    def test_cada_unidad_en_un_dia_distinto(self, decodificaciones):
        for r in decodificaciones:
            for nodo in r.nodos:
                dias = [unidad[0][0] for unidad in nodo.unidades_asignadas]
                assert len(dias) == len(set(dias)), (nodo.etiqueta, nodo.cursos, nodo.unidades_asignadas)

    def test_consejo_fuera_de_la_lista_va_como_sueltos(self, colegio_real):
        nodos = asignar_docentes(colegio_real, {})
        consejo = [n for n in nodos if n.etiqueta == "Consejo"]
        assert consejo and all(n.unidades == (1,) for n in consejo)

    def test_comodines_marcados(self, colegio_real):
        nodos = asignar_docentes(colegio_real, {})
        comodines = {n.etiqueta for n in nodos if n.comodin}
        assert comodines == {"Religión", "Filosofía", "Tecnología"}

    def test_colacion_estudiantil_nunca_queda_sellada(self, decodificaciones):
        for r in decodificaciones:
            assert r.diagnostico.colaciones_est_incumplidas == 0
            assert not r.grupo_b.cursos_sin_colacion_posible


class TestRespaldoCuandoElDobleNoCabe:
    def test_doble_en_bloques_seguidos(self):
        instancia = _instancia_chica([("Lunes", 1), ("Lunes", 2)])
        r = decodificar(instancia, np.full(dimension(instancia), 0.5))
        nodo = r.nodos[0]
        assert sorted(nodo.bloques_asignados) == [("Lunes", 1), ("Lunes", 2)]
        assert r.diagnostico.pares_partidos == 0

    def test_no_cruza_el_recreo_y_se_parte_con_penalizacion(self):
        # Ana solo puede Lunes B2 y Martes B3: ningún par seguido disponible.
        instancia = _instancia_chica([("Lunes", 2), ("Martes", 4)])
        r = decodificar(instancia, np.full(dimension(instancia), 0.5))
        nodo = r.nodos[0]
        assert sorted(nodo.bloques_asignados) == [("Lunes", 2), ("Martes", 4)]
        assert r.diagnostico.pares_partidos == 1
        assert r.diagnostico.bloques_sin_ubicar == 0
        assert r.diagnostico.fitness >= PENALIZACION_PAR_PARTIDO

    def test_los_dos_sueltos_nunca_van_el_mismo_dia(self):
        # B2 y B3 del Lunes cruzan el recreo: no es doble, y tampoco se
        # permiten como dos sueltos el mismo día -> queda 1 bloque sin ubicar.
        instancia = _instancia_chica([("Lunes", 2), ("Lunes", 4)])
        r = decodificar(instancia, np.full(dimension(instancia), 0.5))
        assert len(r.nodos[0].bloques_asignados) == 1
        assert r.diagnostico.bloques_sin_ubicar == 1

    def test_comodin_se_parte_sin_penalizacion_fuerte(self):
        instancia = _instancia_chica([("Lunes", 2), ("Martes", 4)], comodin=("Mat",))
        r = decodificar(instancia, np.full(dimension(instancia), 0.5))
        assert r.diagnostico.pares_partidos == 0
        assert r.diagnostico.comodines_partidos == 1
        assert r.diagnostico.fitness < PENALIZACION_PAR_PARTIDO

    def test_sin_la_regla_no_cambia_nada(self):
        instancia = _instancia_chica([("Lunes", 2), ("Lunes", 4)], en_pares=())
        r = decodificar(instancia, np.full(dimension(instancia), 0.5))
        assert r.nodos[0].unidades == ()
        assert sorted(r.nodos[0].bloques_asignados) == [("Lunes", 2), ("Lunes", 4)]


class TestAsignacionRespetaDiasDisponibles:
    """Nivel 1 no le da una asignatura a un docente con menos días
    disponibles que unidades (caso real: Andrés Hernández, disponible 3
    días, con Matemáticas de 7 bloques = 4 días)."""

    def test_andres_nunca_recibe_matematicas_aunque_el_vector_lo_prefiera(self, colegio_real):
        prioridad = {d: 0.0 for d in colegio_real.docentes}
        prioridad["Andrés Hernández"] = 1.0
        nodos = asignar_docentes(colegio_real, prioridad)
        mat = [n for n in nodos if n.etiqueta == "Matemáticas" and n.cursos[0] in ("1MA", "1MB", "2MA", "2MB")]
        assert mat and all(n.docentes[0] != "Andrés Hernández" for n in mat)

    def test_si_nadie_tiene_los_dias_se_asigna_igual(self):
        # Ana es la única habilitada y solo tiene el Lunes: 'Mat' 4 bloques
        # (2 dobles = 2 días) no le cabe, pero no hay alternativa.
        instancia = _instancia_chica([("Lunes", 1), ("Lunes", 2)])
        instancia.cargas[0] = CargaCurricular("1A", "Mat", 4, ("Ana",))
        nodos = asignar_docentes(instancia, {})
        assert nodos[0].docentes == ("Ana",)

    def test_prefiere_al_que_tiene_los_dias(self):
        instancia = _instancia_chica([("Lunes", 1), ("Lunes", 2)])
        instancia.docentes["Beto"] = Docente("Beto", {(d, o): True for d in ("Lunes", "Martes") for o in (1, 2, 4)})
        instancia.cargas[0] = CargaCurricular("1A", "Mat", 4, ("Ana", "Beto"))
        nodos = asignar_docentes(instancia, {"Ana": 1.0, "Beto": 0.0})
        assert nodos[0].docentes == ("Beto",)


class TestColacionEstudiantilDura:
    def _curso(self):
        return Curso("1A", "Primero A", requiere_colacion_est={"Lunes": True, "Martes": False})

    def _instancia(self):
        periodos = [Periodo(o, "clase", f"Bloque {o}", 45) for o in (1, 2, 3)]
        return Instancia(dias=["Lunes", "Martes"], periodos=periodos, docentes={}, cursos={"1A": self._curso()},
                         cargas=[], periodos_colacion_est=(2, 3))

    def test_no_se_puede_ocupar_el_ultimo_periodo_de_colacion(self):
        inst = self._instancia()
        ocupados = {("1A", "Lunes", 2)}
        assert _sella_colacion_est(inst, [inst.cursos["1A"]], "Lunes", (3,), ocupados)
        assert not _sella_colacion_est(inst, [inst.cursos["1A"]], "Lunes", (1,), ocupados)

    def test_un_doble_sobre_ambos_periodos_de_colacion_tambien_se_prohibe(self):
        inst = self._instancia()
        assert _sella_colacion_est(inst, [inst.cursos["1A"]], "Lunes", (2, 3), set())

    def test_dia_sin_colacion_no_restringe(self):
        inst = self._instancia()
        assert not _sella_colacion_est(inst, [inst.cursos["1A"]], "Martes", (2, 3), set())

    def test_sin_ocupacion_no_aplica(self):
        inst = self._instancia()
        assert not _sella_colacion_est(inst, [inst.cursos["1A"]], "Lunes", (2, 3), None)


class TestIoInstancias:
    def test_ida_y_vuelta_de_los_parametros_nuevos(self, colegio_real):
        otra = dict_a_instancia(instancia_a_dict(colegio_real))
        assert otra.asignaturas_en_pares == colegio_real.asignaturas_en_pares
        assert otra.asignaturas_comodin_pares == ("Religión", "Filosofía", "Tecnología")
        assert otra.franjas_en_pares is True

    def test_instancia_sin_los_campos_queda_con_la_regla_apagada(self):
        inst = cargar_instancia_json(os.path.join(DIR_INSTANCIAS, "he01.json"))
        assert inst.asignaturas_en_pares == ()
        assert inst.franjas_en_pares is False
