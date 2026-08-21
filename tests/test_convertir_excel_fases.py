"""
Test: Conversor Excel de Fases -> instancia real
===================================================
No vuelve a correr el conversor (depende del Excel real, que puede no
existir en todos los entornos de test) — carga directamente
``Instances/colegio_real.json`` ya convertido y valida que:

- El chequeo de factibilidad necesaria lo aprueba.
- RLE.01 (no-solape docente) y RLE.02 (no-solape curso) nunca se violan —
  esto es una regresión específica: hasta agosto 2026 ``_reparar_swap``
  dejaba entradas fantasma en ``grilla``/``ocupacion_docente`` cuando movía
  el bloque de un nodo vecino para liberar espacio, produciendo docentes
  duplicados en un mismo bloque en la salida final (aunque el estado
  interno de construcción — bloques_asignados — sí quedaba consistente).
"""

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.nucleo.decoder import chequeo_factibilidad_necesaria, decodificar, dimension
from problem.horarios_escolares.io.io_instancias import cargar_instancia_json

RUTA = os.path.join(
    os.path.dirname(__file__), "..", "src", "problem", "horarios_escolares",
    "Instances", "colegio_real.json",
)


@pytest.fixture(scope="module")
def instancia():
    if not os.path.exists(RUTA):
        pytest.skip(
            "colegio_real.json no existe — correr "
            "'python -m problem.horarios_escolares.convertir_excel_fases' primero."
        )
    return cargar_instancia_json(RUTA)


def test_tiene_tamano_realista(instancia):
    assert len(instancia.cursos) == 8
    assert len(instancia.docentes) >= 25
    assert len(instancia.cargas) >= 80


def test_pasa_chequeo_de_factibilidad_necesaria(instancia):
    chequeo = chequeo_factibilidad_necesaria(instancia)
    assert chequeo.ok, chequeo.problemas


@pytest.mark.parametrize("seed", range(15))
def test_sin_solapamiento_docente_ni_curso(instancia, seed):
    """RLE.01/RLE.02: regresión del bug de grilla desactualizada tras un
    swap. Desde que se agregaron las franjas (RCP.03-05, agosto 2026), una
    clave de grilla puede juntar varios cursos ("1MA+1MB") y el valor es
    (etiqueta, nodo_id) — dos secciones de la MISMA franja (mismo nodo_id)
    compartiendo curso NO es un choque; sí lo es si el nodo_id difiere."""
    rng = np.random.default_rng(seed)
    vector = rng.uniform(0, 1, dimension(instancia))
    resultado = decodificar(instancia, vector)

    for bloque, entradas in resultado.grilla.items():
        docentes_vistos = set()
        grupos_por_curso = {}  # curso individual -> {nodo_id que lo usan}
        for clave, valor in entradas.items():
            _etiqueta, nodo_id = valor
            docente, cursos_str = clave.split(":", 1)
            assert docente not in docentes_vistos, f"RLE.01 violada en {bloque}"
            docentes_vistos.add(docente)
            for curso in cursos_str.split("+"):
                grupos_por_curso.setdefault(curso, set()).add(nodo_id)
        for curso, ids in grupos_por_curso.items():
            assert len(ids) <= 1, f"RLE.02 violada en {bloque}: {curso} en nodos {ids}"


@pytest.mark.parametrize("seed", range(15))
def test_respeta_disponibilidad_docente(instancia, seed):
    """RLE.06 aplica sobre P^Clases — no sobre 'Jefatura' (Bloque 0, §5.7):
    esa es una obligación aparte, independiente de la disponibilidad
    declarada para clases regulares (ver auditoria._auditar_disponibilidad)."""
    rng = np.random.default_rng(seed)
    vector = rng.uniform(0, 1, dimension(instancia))
    resultado = decodificar(instancia, vector)
    for bloque, entradas in resultado.grilla.items():
        dia, orden = bloque
        if instancia.periodo_por_orden(orden).tipo != "clase":
            continue
        for clave in entradas:
            docente_nombre, _cursos = clave.split(":", 1)
            docente = instancia.docentes[docente_nombre]
            assert docente.disponible(dia, orden), (
                f"RLE.06 violada: {docente_nombre} sin disponibilidad en {bloque}"
            )
