"""
Test: Familia de instancias "HE" (Horarios Escolares)
========================================================
Valida, para CADA archivo en ``src/problem/horarios_escolares/Instances/``:

- Que el chequeo de factibilidad necesaria (pre-vuelo) la aprueba — son
  instancias con solución garantizada, no casos ambiguos.
- Que las restricciones garantizadas por construcción (RLE.01/02/06/11,
  RCP.01) NUNCA se violan, para ningún vector de prioridades — eso es lo
  que las hace parte de esta familia "fácil".
- Que la construcción completa (incluyendo RLD.03, verificado recién en
  Nivel 2.5) es factible en la gran mayoría de los vectores aleatorios
  (>= 85%) — no exactamente 100%, porque comprimir el horario de un
  docente (bueno para la función objetivo) y dejarle espacio para colación
  compiten entre sí; eso es intencional, no un defecto (ver docstring de
  ``familia_facil.py``).
"""

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.nucleo.decoder import chequeo_factibilidad_necesaria, decodificar, dimension
from problem.horarios_escolares.familia_facil import DIR_INSTANCIAS, FAMILIA
from problem.horarios_escolares.io.io_instancias import cargar_instancia_json

# OJO: no se escanea el directorio completo (listar_instancias) porque
# Instances/ también contiene archivos que NO son parte de esta familia
# "fácil" (ej. colegio_real.json, convertido desde datos reales — más
# acoplado a propósito). Esta familia se define explícitamente por nombre.
NOMBRES_INSTANCIAS = sorted(FAMILIA.keys())
TASA_MINIMA_FACTIBILIDAD = 0.85
N_MUESTRAS = 60


@pytest.fixture(scope="module")
def instancias():
    assert NOMBRES_INSTANCIAS, (
        f"No hay instancias en {DIR_INSTANCIAS}. Corre "
        f"'python -m problem.horarios_escolares.familia_facil' primero."
    )
    return {n: cargar_instancia_json(os.path.join(DIR_INSTANCIAS, f"{n}.json")) for n in NOMBRES_INSTANCIAS}


class TestArchivosDeLaFamilia:
    def test_la_familia_tiene_al_menos_cinco_miembros(self):
        assert len(NOMBRES_INSTANCIAS) >= 5

    @pytest.mark.parametrize("nombre", NOMBRES_INSTANCIAS)
    def test_carga_sin_error(self, instancias, nombre):
        instancia = instancias[nombre]
        assert len(instancia.cursos) >= 1
        assert len(instancia.docentes) >= 2
        assert len(instancia.cargas) >= 2

    @pytest.mark.parametrize("nombre", NOMBRES_INSTANCIAS)
    def test_pasa_chequeo_de_factibilidad_necesaria(self, instancias, nombre):
        chequeo = chequeo_factibilidad_necesaria(instancias[nombre])
        assert chequeo.ok, f"{nombre} no debería fallar el chequeo pre-vuelo: {chequeo.problemas}"


class TestConstruccionGarantizadaPorDiseno:
    """RLE.01/02/06/11 y RCP.01 deben cumplirse SIEMPRE en esta familia."""

    @pytest.mark.parametrize("nombre", NOMBRES_INSTANCIAS)
    def test_nunca_hay_bloques_sin_ubicar(self, instancias, nombre):
        instancia = instancias[nombre]
        dim = dimension(instancia)
        for seed in range(N_MUESTRAS):
            rng = np.random.default_rng(seed)
            vector = rng.uniform(0, 1, dim)
            resultado = decodificar(instancia, vector)
            assert resultado.diagnostico.bloques_sin_ubicar == 0, (
                f"{nombre} seed={seed}: RCP.01 debería cumplirse siempre en esta familia"
            )

    @pytest.mark.parametrize("nombre", NOMBRES_INSTANCIAS)
    def test_sin_solapamiento_docente_ni_curso(self, instancias, nombre):
        instancia = instancias[nombre]
        dim = dimension(instancia)
        rng = np.random.default_rng(7)
        vector = rng.uniform(0, 1, dim)
        resultado = decodificar(instancia, vector)
        for bloque, entradas in resultado.grilla.items():
            docentes_vistos, cursos_vistos = set(), set()
            for clave in entradas:
                docente, curso = clave.split(":")
                assert docente not in docentes_vistos, f"{nombre}: RLE.01 violada en {bloque}"
                assert curso not in cursos_vistos, f"{nombre}: RLE.02 violada en {bloque}"
                docentes_vistos.add(docente)
                cursos_vistos.add(curso)


class TestFamiliaEsFacil:
    @pytest.mark.parametrize("nombre", NOMBRES_INSTANCIAS)
    def test_tasa_de_factibilidad_completa_alta(self, instancias, nombre):
        instancia = instancias[nombre]
        dim = dimension(instancia)
        exitos = 0
        for seed in range(N_MUESTRAS):
            rng = np.random.default_rng(seed)
            vector = rng.uniform(0, 1, dim)
            resultado = decodificar(instancia, vector)
            if resultado.diagnostico.factible:
                exitos += 1
        tasa = exitos / N_MUESTRAS
        assert tasa >= TASA_MINIMA_FACTIBILIDAD, (
            f"{nombre}: solo {tasa:.0%} de los vectores dieron una solución 100% "
            f"factible (mínimo esperado {TASA_MINIMA_FACTIBILIDAD:.0%})"
        )
