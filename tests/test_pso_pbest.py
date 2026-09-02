"""
Test: PSO conserva memoria personal (pBest)
===========================================
Bug real encontrado en revisión (septiembre 2026), corregido.

``MetaheuristicAdapter._initialize_pso_state`` sí inicializaba
``pBest = population.copy()``, pero ``update_pbest`` era un stub que
devolvía ``mh_state`` sin tocar nada — un resto de cuando SBOA era la
única metaheurística registrada y ninguna usaba memoria personal.

Consecuencia: el ``pBest`` de PSO quedaba **congelado en la población
inicial aleatoria para toda la corrida**. Como el término cognitivo de PSO
es ``c1 * r1 * (pBest - population)``, cada partícula terminaba siendo
atraída hacia su propio punto de partida al azar en vez de hacia su mejor
posición histórica. PSO quedaba degradado a "gBest + ruido" y habría
rendido mal por el bug, no por el problema.

El arreglo tiene dos partes:
  1. ``update_pbest`` implementa la actualización real (minimización).
  2. ``universal_solver`` la llama una vez tras evaluar la población
     inicial, para sembrar ``pBestScore``; sin esa llamada la memoria
     personal recién tomaría valores después de la iteración 1 y se
     perdería lo mejor del arranque.

Para las MH sin memoria personal (DOA, GWO, SBOA, WOA) ``initialize_state``
deja ``pBest`` en None y ``update_pbest`` sigue siendo un no-op.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from solver.metaheuristic_adapter import MetaheuristicAdapter

DIM = 4
POP = 5


def _adapter(mh_name="PSO"):
    return MetaheuristicAdapter(
        mh_name, POP, DIM, np.zeros(DIM), np.ones(DIM)
    )


class TestSiembraInicial:
    def test_initialize_state_deja_pbestscore_sin_definir(self):
        """No puede sembrarse en initialize_state: ahí todavía no existe
        el fitness de la población inicial."""
        estado = _adapter().initialize_state(np.random.rand(POP, DIM))
        assert estado["pBest"] is not None
        assert estado["pBestScore"] is None

    def test_primera_llamada_siembra_posicion_y_puntaje(self):
        adapter = _adapter()
        poblacion = np.random.rand(POP, DIM)
        estado = adapter.initialize_state(poblacion)

        # `evaluate_and_repair` puede modificar la posición después de que
        # initialize_state guardó pBest: la siembra debe tomar la reparada.
        reparada = np.random.rand(POP, DIM)
        fitness = np.arange(POP, dtype=float)

        estado = adapter.update_pbest(reparada, fitness, estado)

        assert np.array_equal(estado["pBest"], reparada)
        assert np.array_equal(estado["pBestScore"], fitness)


class TestActualizacionPorMinimizacion:
    def _estado_sembrado(self, adapter, poblacion, fitness):
        estado = adapter.initialize_state(poblacion)
        return adapter.update_pbest(poblacion, fitness, estado)

    def test_conserva_la_posicion_si_el_fitness_empeora(self):
        adapter = _adapter()
        inicial = np.zeros((POP, DIM))
        estado = self._estado_sembrado(adapter, inicial, np.full(POP, 10.0))

        peor = np.ones((POP, DIM))
        estado = adapter.update_pbest(peor, np.full(POP, 99.0), estado)

        assert np.array_equal(estado["pBest"], inicial)
        assert np.array_equal(estado["pBestScore"], np.full(POP, 10.0))

    def test_reemplaza_la_posicion_si_el_fitness_mejora(self):
        adapter = _adapter()
        inicial = np.zeros((POP, DIM))
        estado = self._estado_sembrado(adapter, inicial, np.full(POP, 10.0))

        mejor = np.ones((POP, DIM))
        estado = adapter.update_pbest(mejor, np.full(POP, 1.0), estado)

        assert np.array_equal(estado["pBest"], mejor)
        assert np.array_equal(estado["pBestScore"], np.full(POP, 1.0))

    def test_actualiza_particula_por_particula(self):
        """Solo las que mejoraron; las demás quedan intactas."""
        adapter = _adapter()
        inicial = np.zeros((POP, DIM))
        estado = self._estado_sembrado(adapter, inicial, np.full(POP, 10.0))

        nueva = np.ones((POP, DIM))
        fitness = np.array([1.0, 99.0, 1.0, 99.0, 10.0])  # mejora 0 y 2
        estado = adapter.update_pbest(nueva, fitness, estado)

        assert np.array_equal(estado["pBest"][0], np.ones(DIM))
        assert np.array_equal(estado["pBest"][2], np.ones(DIM))
        assert np.array_equal(estado["pBest"][1], np.zeros(DIM))
        assert np.array_equal(estado["pBest"][3], np.zeros(DIM))
        # empate (10.0 == 10.0) no es mejora estricta: se conserva
        assert np.array_equal(estado["pBest"][4], np.zeros(DIM))
        assert np.array_equal(
            estado["pBestScore"], np.array([1.0, 10.0, 1.0, 10.0, 10.0])
        )


class TestMemoriaRealATravesDeVariasIteraciones:
    def test_pbest_termina_siendo_el_mejor_visitado_por_cada_particula(self):
        """Regresión directa del bug: con el stub anterior, pBest quedaba
        igual a la población inicial y esta prueba falla."""
        rng = np.random.default_rng(7)
        adapter = _adapter()

        poblacion = rng.random((POP, DIM))
        fitness = rng.random(POP) + 1.0
        estado = adapter.initialize_state(poblacion)
        estado = adapter.update_pbest(poblacion, fitness, estado)

        mejor_visto = poblacion.copy()
        mejor_puntaje = fitness.copy()

        for _ in range(12):
            poblacion = rng.random((POP, DIM))
            fitness = rng.random(POP) + 1.0
            estado = adapter.update_pbest(poblacion, fitness, estado)

            mejora = fitness < mejor_puntaje
            mejor_visto[mejora] = poblacion[mejora]
            mejor_puntaje[mejora] = fitness[mejora]

        assert np.array_equal(estado["pBest"], mejor_visto)
        assert np.array_equal(estado["pBestScore"], mejor_puntaje)
        # y efectivamente se movió respecto del arranque
        assert not np.array_equal(estado["pBestScore"], fitness)


class TestMhSinMemoriaPersonal:
    def test_update_pbest_es_noop_para_sboa(self):
        adapter = _adapter("SBOA")
        estado = adapter.initialize_state(np.random.rand(POP, DIM))
        assert estado["pBest"] is None

        devuelto = adapter.update_pbest(
            np.random.rand(POP, DIM), np.random.rand(POP), estado
        )
        assert devuelto["pBest"] is None
        assert devuelto["pBestScore"] is None
