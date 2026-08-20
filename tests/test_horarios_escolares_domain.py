"""
Test: Dominio Horarios Escolares
==================================
Valida, sobre el "Colegio Ejemplo" (instancia.py — ahora con jefatura,
jornada contractual y las 3 modalidades no regulares), que:
- El decodificador nunca viola RLE.01 (no-solape docente) ni RLE.02
  (no-solape curso, respetando que una franja puede ofrecer más de una
  sección simultánea al mismo curso sin que eso sea un choque) — son
  garantizados por construcción (Dsatur), no por penalización.
- El chequeo de factibilidad necesaria (pre-vuelo) detecta una instancia
  claramente infactible y no objeta el "Colegio Ejemplo" tal cual viene.
- El DomainManager cumple el contrato de BaseDomainManager que exige
  universal_solver.py (dim, initialize_population, evaluate, fo).
"""

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.decoder import (
    chequeo_factibilidad_necesaria,
    decodificar,
    dimension,
)
from problem.horarios_escolares.instancia import CargaCurricular, instancia_ejemplo
from solver.domain_managers.horarios_escolares import HorariosEscolaresDomainManager


@pytest.fixture
def instancia():
    return instancia_ejemplo()


class TestDimension:
    def test_dimension_es_docentes_mas_cargas_mas_franjas(self, instancia):
        n_franjas = len({o.grupo_simultaneidad for o in instancia.ofertas_no_regulares})
        esperado = len(instancia.docentes) + len(instancia.cargas) + n_franjas
        assert dimension(instancia) == esperado
        assert n_franjas > 0, "instancia_ejemplo() debería traer Optativa/Electiva/Diferenciado"


class TestNoSolapamiento:
    """RLE.01/RLE.02 deben cumplirse SIEMPRE — son de construcción, no de penalización."""

    @pytest.mark.parametrize("seed", range(30))
    def test_sin_solape_docente_ni_curso(self, instancia, seed):
        rng = np.random.default_rng(seed)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)

        for bloque, entradas in resultado.grilla.items():
            docentes_vistos = set()
            grupos_por_curso = {}  # curso individual -> {nodo_id}
            for clave, valor in entradas.items():
                _etiqueta, nodo_id = valor
                docente, cursos_str = clave.split(":", 1)
                assert docente not in docentes_vistos, (
                    f"RLE.01 violada: {docente} duplicado en {bloque}"
                )
                docentes_vistos.add(docente)
                for curso in cursos_str.split("+"):
                    grupos_por_curso.setdefault(curso, set()).add(nodo_id)

            for curso, ids in grupos_por_curso.items():
                assert len(ids) <= 1, (
                    f"RLE.02 violada: {curso} en {bloque} pertenece a nodos distintos {ids}"
                )

    @pytest.mark.parametrize("seed", range(10))
    def test_respeta_disponibilidad_docente(self, instancia, seed):
        """RLE.06: ningún bloque se ubica fuera de Disp_{d,s,p}."""
        rng = np.random.default_rng(seed)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)

        for bloque, entradas in resultado.grilla.items():
            dia, orden = bloque
            for clave in entradas:
                docente_nombre, _cursos = clave.split(":", 1)
                docente = instancia.docentes[docente_nombre]
                assert docente.disponible(dia, orden), (
                    f"RLE.06 violada: {docente_nombre} sin disponibilidad en {bloque}"
                )

    @pytest.mark.parametrize("seed", range(10))
    def test_no_excede_carga_semanal_por_asignatura_regular(self, instancia, seed):
        """RCP.01 (cargas regulares): nunca se ubican MÁS bloques que los
        exigidos. Se identifican por nodo regular (etiqueta == asignatura,
        curso único sin '+') para no mezclar con las franjas no regulares,
        que llevan su propia carga en ``ofertas_no_regulares``."""
        rng = np.random.default_rng(seed)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)

        for nodo in resultado.nodos:
            if nodo.tipo != "regular":
                continue
            assert len(nodo.bloques_asignados) <= nodo.demanda, (
                f"RCP.01 violada: {nodo.etiqueta} en {nodo.cursos[0]} tiene "
                f"{len(nodo.bloques_asignados)} bloques, más de los {nodo.demanda} exigidos"
            )


class TestChequeoFactibilidad:
    def test_colegio_ejemplo_pasa_el_chequeo(self, instancia):
        chequeo = chequeo_factibilidad_necesaria(instancia)
        assert chequeo.ok, chequeo.problemas
        assert chequeo.problemas == []

    def test_detecta_asignatura_sin_habilitados(self, instancia):
        instancia.cargas.append(CargaCurricular("1MA", "Filosofía", 2, tuple()))
        chequeo = chequeo_factibilidad_necesaria(instancia)
        assert not chequeo.ok
        assert any("Filosofía" in p for p in chequeo.problemas)

    def test_detecta_demanda_semanal_imposible(self, instancia):
        bloques_por_semana = len(instancia.dias) * len([
            p for p in instancia.periodos if p.tipo == "clase"
        ])
        instancia.cargas.append(
            CargaCurricular("1MA", "Imposible", bloques_por_semana + 5, ("Juan Pérez",))
        )
        chequeo = chequeo_factibilidad_necesaria(instancia)
        assert not chequeo.ok


class TestDomainManagerContrato:
    def test_dim_coincide_con_decoder(self, instancia):
        domain = HorariosEscolaresDomainManager(instancia, pop_size=5)
        assert domain.dim == dimension(instancia)

    def test_initialize_population_shape(self, instancia):
        domain = HorariosEscolaresDomainManager(instancia, pop_size=7)
        poblacion = domain.initialize_population()
        assert poblacion.shape == (7, domain.dim)
        assert np.all(poblacion >= 0.0) and np.all(poblacion <= 1.0)

    def test_evaluate_retorna_float_y_cuenta_nfe(self, instancia):
        domain = HorariosEscolaresDomainManager(instancia, pop_size=3)
        individuo = np.random.default_rng(2).uniform(0, 1, domain.dim)
        fitness = domain.evaluate(individuo)
        assert isinstance(fitness, float)
        assert domain.nfe == 1

    def test_fo_retorna_tupla_vector_fitness(self, instancia):
        domain = HorariosEscolaresDomainManager(instancia, pop_size=3)
        individuo = np.random.default_rng(3).uniform(0, 1, domain.dim)
        vector_procesado, fitness = domain.fo(individuo)
        assert vector_procesado.shape == (domain.dim,)
        assert isinstance(fitness, float)

    def test_label_y_domain_type(self, instancia):
        domain = HorariosEscolaresDomainManager(instancia, pop_size=3)
        assert domain.label == "horarios_escolares"
        assert domain.domain_type == "HORARIOS_ESCOLARES"
