"""
Test: Vistas legibles del horario (por docente / por curso)
===============================================================
Regresión específica: celdas más largas que el ancho de columna no deben
pegarse con la celda siguiente (bug encontrado al mirar la salida real del
demo — ej. "Matemáticas (Juan Pérez)" son 25 caracteres, el ancho de
columna original era 24).
"""

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.nucleo.decoder import decodificar, dimension
from problem.horarios_escolares.instancia import instancia_ejemplo
from problem.horarios_escolares.io.vistas import (
    todas_las_vistas_curso,
    todas_las_vistas_docente,
    vista_curso,
    vista_docente,
)


@pytest.fixture
def resultado():
    instancia = instancia_ejemplo()
    rng = np.random.default_rng(1)
    vector = rng.uniform(0, 1, dimension(instancia))
    return instancia, decodificar(instancia, vector)


def test_vista_docente_incluye_su_nombre(resultado):
    instancia, r = resultado
    texto = vista_docente(instancia, r.grilla, r.grupo_b, "Juan Pérez")
    assert "Juan Pérez" in texto
    assert "Lunes" in texto and "Martes" in texto and "Miércoles" in texto


def test_vista_curso_incluye_su_nombre(resultado):
    instancia, r = resultado
    texto = vista_curso(instancia, r.grilla, r.grupo_b, "1MA")
    assert "1° medio A" in texto


def test_celdas_largas_no_se_pegan(resultado):
    """Regresión: ninguna línea de datos debe tener dos palabras pegadas
    sin espacio donde debería haber una separación de columna, ej.
    '...Pérez)Matemáticas...' (paréntesis seguido inmediatamente de letra)."""
    instancia, r = resultado
    for docente in instancia.docentes:
        texto = vista_docente(instancia, r.grilla, r.grupo_b, docente)
        for linea in texto.splitlines():
            # No debe existir el patrón ')X' pegado (letra inmediatamente
            # después de un paréntesis de cierre, sin espacio de separación).
            for i, ch in enumerate(linea[:-1]):
                if ch == ")" and linea[i + 1].isalpha():
                    pytest.fail(f"Celdas pegadas sin separación en: {linea!r}")


def test_todas_las_vistas_cubren_todos_los_docentes_y_cursos(resultado):
    instancia, r = resultado
    vistas_d = todas_las_vistas_docente(instancia, r.grilla, r.grupo_b)
    vistas_c = todas_las_vistas_curso(instancia, r.grilla, r.grupo_b)
    assert set(vistas_d.keys()) == set(instancia.docentes.keys())
    assert set(vistas_c.keys()) == set(instancia.cursos.keys())
