"""
Test: RPE.04 (continuidad) mide de verdad la fragmentación
==========================================================
Dos defectos reales encontrados en revisión (septiembre 2026), ambos
corregidos, a raíz de una observación del profesor guía: el solver compacta
bien la grilla del DOCENTE pero deja las clases del CURSO desparramadas —
Matemáticas en cuatro bloques sueltos en vez de dos dobles, y optativos /
plan diferenciado repartidos en días distintos.

1. **``min_run_preferido`` valía 1** — con ese valor la condición
   ``largo < instancia.min_run_preferido`` es IMPOSIBLE de satisfacer (toda
   corrida mide al menos 1), así que la mitad de RPE.04 que penaliza la
   fragmentación era código muerto: solo quedaba viva la que castiga
   corridas demasiado LARGAS. Subirle el peso a RPE.04 no habría servido de
   nada — multiplicaba un término que siempre valía 0. Medido sobre 20
   soluciones de ``colegio_real.json``: RPE.04 promediaba 8.0 (ruido);
   con ``min_run_preferido=2`` promedia 2422 y correlaciona -0.99 con el
   porcentaje real de bloques en corrida >= 2.

2. **Los nodos de franja quedaban fuera** — ``_penalizacion_rpe04`` filtraba
   ``nodo.tipo != "regular"``, así que Optativa y Plan diferenciado nunca se
   revisaban y el solver podía desparramarlos sin costo alguno. En la
   parrilla real del colegio las franjas son justamente el caso mejor
   resuelto (97.7% de sus bloques en corridas de largo >= 2).

Además se recalibró ``dias_min_por_bloques`` (RPE.03) contra la parrilla
real: exigía 2 días para las asignaturas de 2 bloques y 3 días para las de
4, cuando el colegio pone 44 de sus 48 asignaturas de 2 bloques como bloque
doble en UN día y 19 de las 20 de 4 bloques como 2+2 en DOS días. Con los
valores viejos, nuestra FO castigaba 63 de las 88 asignaturas del horario
real — y RPE.03 le peleaba de frente a RPE.04.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.instancia import Instancia, Curso, Docente, Periodo
from problem.horarios_escolares.io.io_instancias import cargar_instancia_json
from problem.horarios_escolares.nucleo.construccion import Nodo, ResultadoConstruccion
from problem.horarios_escolares.nucleo.rpe import (
    PESO_RPE04_CONTINUIDAD,
    _min_dias_exigidos,
    _penalizacion_rpe03,
    _penalizacion_rpe04,
)

RUTA_COLEGIO_REAL = os.path.join(
    os.path.dirname(__file__), "..", "src", "problem", "horarios_escolares",
    "Instances", "colegio_real.json",
)


def _instancia_minima() -> Instancia:
    """4 bloques de clase en un solo día — lo justo para construir corridas
    de largo 1, 2, 3 y 4 a mano."""
    periodos = [
        Periodo(orden=i, tipo="clase", nombre=f"Bloque {i}", duracion_min=45)
        for i in range(1, 5)
    ]
    return Instancia(
        dias=["Lunes"],
        periodos=periodos,
        docentes={"Marta": Docente("Marta", {("Lunes", o): True for o in range(1, 5)})},
        cursos={"1A": Curso("1A", "Primero A")},
        cargas=[],
    )


def _resultado(*nodos: Nodo) -> ResultadoConstruccion:
    return ResultadoConstruccion(
        nodos=list(nodos), grilla={}, ocupacion_curso={},
        ocupacion_docente={}, bloques_sin_ubicar=0,
    )


def _nodo(tipo: str, bloques, demanda=None) -> Nodo:
    return Nodo(
        id=0, tipo=tipo, cursos=("1A",), docentes=("Marta",),
        demanda=demanda if demanda is not None else len(bloques),
        etiqueta="Matemáticas", bloques_asignados=list(bloques),
    )


class TestMinRunPreferidoActivaLaPenalizacion:
    """Con ``min_run_preferido=1`` la fragmentación no cuesta nada; el
    parámetro tiene que ser >= 2 para que RPE.04 exprese una preferencia."""

    def test_min_run_1_no_penaliza_bloques_sueltos(self):
        instancia = _instancia_minima()
        instancia.min_run_preferido = 1
        # dos bloques sueltos (órdenes 1 y 3): lo peor posible en continuidad
        resultado = _resultado(_nodo("regular", [("Lunes", 1), ("Lunes", 3)]))
        assert _penalizacion_rpe04(instancia, resultado) == 0.0

    def test_min_run_2_si_penaliza_bloques_sueltos(self):
        instancia = _instancia_minima()
        instancia.min_run_preferido = 2
        resultado = _resultado(_nodo("regular", [("Lunes", 1), ("Lunes", 3)]))
        # dos corridas de largo 1, cada una a (2-1) * peso
        assert _penalizacion_rpe04(instancia, resultado) == 2 * PESO_RPE04_CONTINUIDAD

    def test_bloque_doble_no_paga_nada(self):
        instancia = _instancia_minima()
        instancia.min_run_preferido = 2
        resultado = _resultado(_nodo("regular", [("Lunes", 1), ("Lunes", 2)]))
        assert _penalizacion_rpe04(instancia, resultado) == 0.0

    def test_corrida_demasiado_larga_sigue_penalizada(self):
        """La mitad que ya funcionaba (largo > max_run) no se rompió."""
        instancia = _instancia_minima()
        instancia.min_run_preferido = 2
        instancia.max_run_preferido = 2
        bloques = [("Lunes", o) for o in range(1, 5)]  # corrida de largo 4
        resultado = _resultado(_nodo("regular", bloques))
        assert _penalizacion_rpe04(instancia, resultado) == 2 * PESO_RPE04_CONTINUIDAD

    def test_el_default_de_la_instancia_deja_viva_la_penalizacion(self):
        """Regresión del defecto original: si alguien vuelve a poner 1, la
        preferencia por continuidad desaparece en silencio."""
        assert Instancia(
            dias=[], periodos=[], docentes={}, cursos={}, cargas=[]
        ).min_run_preferido >= 2


class TestFranjasEntranEnRpe04:
    """Optativa y Plan diferenciado se miden igual que una asignatura
    regular: quedaban fuera y el solver podía desparramarlas gratis."""

    def test_franja_fragmentada_se_penaliza(self):
        instancia = _instancia_minima()
        instancia.min_run_preferido = 2
        resultado = _resultado(_nodo("franja", [("Lunes", 1), ("Lunes", 3)]))
        assert _penalizacion_rpe04(instancia, resultado) == 2 * PESO_RPE04_CONTINUIDAD

    def test_franja_en_bloque_doble_no_paga_nada(self):
        instancia = _instancia_minima()
        instancia.min_run_preferido = 2
        resultado = _resultado(_nodo("franja", [("Lunes", 1), ("Lunes", 2)]))
        assert _penalizacion_rpe04(instancia, resultado) == 0.0

    def test_regular_y_franja_cuestan_lo_mismo(self):
        instancia = _instancia_minima()
        instancia.min_run_preferido = 2
        bloques = [("Lunes", 1), ("Lunes", 3)]
        assert (
            _penalizacion_rpe04(instancia, _resultado(_nodo("regular", bloques)))
            == _penalizacion_rpe04(instancia, _resultado(_nodo("franja", bloques)))
        )


class TestRpe03NoPeleaContraLaContinuidad:
    """``dias_min_por_bloques`` calibrado contra la parrilla real: no puede
    exigir más días de los que el propio colegio usa, o RPE.03 prohíbe justo
    lo que RPE.04 premia."""

    def test_dos_bloques_pueden_ir_en_bloque_doble(self):
        instancia = cargar_instancia_json(RUTA_COLEGIO_REAL)
        assert _min_dias_exigidos(instancia, 2) == 1
        resultado = _resultado(_nodo("regular", [("Lunes", 2), ("Lunes", 3)], demanda=2))
        assert _penalizacion_rpe03(instancia, resultado) == 0.0

    def test_cuatro_bloques_pueden_ir_dos_mas_dos(self):
        """El caso que levantó el profesor: 4 horas repartidas 2 y 2."""
        instancia = cargar_instancia_json(RUTA_COLEGIO_REAL)
        assert _min_dias_exigidos(instancia, 4) == 2
        resultado = _resultado(_nodo(
            "regular",
            [("Lunes", 2), ("Lunes", 3), ("Martes", 2), ("Martes", 3)],
            demanda=4,
        ))
        assert _penalizacion_rpe03(instancia, resultado) == 0.0
        assert _penalizacion_rpe04(instancia, resultado) == 0.0

    def test_cuatro_bloques_todos_sueltos_si_pagan(self):
        instancia = cargar_instancia_json(RUTA_COLEGIO_REAL)
        resultado = _resultado(_nodo(
            "regular",
            [("Lunes", 2), ("Martes", 2), ("Miércoles", 2), ("Jueves", 2)],
            demanda=4,
        ))
        assert _penalizacion_rpe04(instancia, resultado) == 4 * PESO_RPE04_CONTINUIDAD
