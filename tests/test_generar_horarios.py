"""
Test: generar_horarios.py — lee un resultado YA guardado en la BD y arma
las vistas por docente/curso, sin correr el solver.
"""

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


@pytest.fixture
def bd_con_resultado(tmp_path, monkeypatch):
    """BD temporal con UN experimento 'terminado' y su resultado, igual a
    como quedaría después de correr main.py de verdad sobre 'he01'."""
    db_path = str(tmp_path / "resultados_test.db")
    monkeypatch.setenv("OII_DB_PATH", db_path)

    for mod in list(sys.modules):
        if mod.startswith("bd."):
            del sys.modules[mod]

    from bd.sqlite import BD
    from solver.domain_managers import ensure_registered

    ensure_registered()
    bd = BD()
    bd.construirTablas()

    instancias = bd.obtenerInstancias(["he01"])
    id_instancia = instancias[0][0]

    data = {
        "experimento": "he01", "MH": "SBOA", "binarizacion": "N/A",
        "paramMH": "iter:5,pop:5", "ML": "", "paramML": "", "ML_FS": "",
        "paramML_FS": "", "estado": "pendiente",
    }
    bd.insertarExperimentos(data, 1, id_instancia)

    from solver.runner import procesar_experimento
    with bd:
        fila = bd.obtenerExperimento()
        procesar_experimento(fila, bd)

    yield db_path


def test_buscar_resultados_por_instancia(bd_con_resultado):
    from problem.horarios_escolares.generar_horarios import buscar_resultados

    id_exp, nombre_instancia, fitness, vector = buscar_resultados(instancia_nombre="he01")[0]
    assert nombre_instancia == "he01"
    assert isinstance(vector, np.ndarray)
    assert vector.ndim == 1
    assert fitness is not None


def test_buscar_resultados_por_id(bd_con_resultado):
    from problem.horarios_escolares.generar_horarios import buscar_resultados

    id_exp, nombre_instancia, _fitness, _vector = buscar_resultados(instancia_nombre="he01")[0]
    id_exp2, nombre_instancia2, _f2, _v2 = buscar_resultados(id_experimento=id_exp)[0]
    assert id_exp2 == id_exp
    assert nombre_instancia2 == nombre_instancia


def test_buscar_resultados_instancia_inexistente_falla_con_mensaje_claro(bd_con_resultado):
    from problem.horarios_escolares.generar_horarios import buscar_resultados

    with pytest.raises(SystemExit, match="No encontr"):
        buscar_resultados(instancia_nombre="instancia_que_no_existe")


def test_buscar_resultados_sin_todos_retorna_solo_el_ultimo(bd_con_resultado):
    from problem.horarios_escolares.generar_horarios import buscar_resultados

    assert len(buscar_resultados(instancia_nombre="he01")) == 1


def test_buscar_resultados_todos_retorna_lista_ordenada(bd_con_resultado):
    from problem.horarios_escolares.generar_horarios import buscar_resultados

    resultados = buscar_resultados(todos=True)
    assert resultados
    ids = [r[0] for r in resultados]
    assert ids == sorted(ids)
    for _id, _nombre, _fitness, vector in resultados:
        assert isinstance(vector, np.ndarray)


def test_vector_recuperado_decodifica_a_una_grilla_valida(bd_con_resultado):
    from problem.horarios_escolares.nucleo.decoder import decodificar
    from problem.horarios_escolares.generar_horarios import buscar_resultados
    from problem.horarios_escolares.instancia import instancia_ejemplo
    from problem.horarios_escolares.io.io_instancias import cargar_instancia_json
    from problem.horarios_escolares.familia_facil import DIR_INSTANCIAS

    _id, nombre_instancia, _fitness, vector = buscar_resultados(instancia_nombre="he01")[0]
    instancia = cargar_instancia_json(os.path.join(DIR_INSTANCIAS, f"{nombre_instancia}.json"))

    resultado = decodificar(instancia, vector)
    assert resultado.grilla  # al menos un bloque asignado
    assert resultado.diagnostico is not None


def test_vista_docente_y_curso_no_estan_vacias(bd_con_resultado):
    from problem.horarios_escolares.nucleo.decoder import decodificar
    from problem.horarios_escolares.generar_horarios import buscar_resultados
    from problem.horarios_escolares.io.io_instancias import cargar_instancia_json
    from problem.horarios_escolares.familia_facil import DIR_INSTANCIAS
    from problem.horarios_escolares.io.vistas import vista_curso, vista_docente

    _id, nombre_instancia, _fitness, vector = buscar_resultados(instancia_nombre="he01")[0]
    instancia = cargar_instancia_json(os.path.join(DIR_INSTANCIAS, f"{nombre_instancia}.json"))
    resultado = decodificar(instancia, vector)

    algun_docente = next(iter(instancia.docentes))
    algun_curso = next(iter(instancia.cursos))
    texto_docente = vista_docente(instancia, resultado.grilla, resultado.grupo_b, algun_docente)
    texto_curso = vista_curso(instancia, resultado.grilla, resultado.grupo_b, algun_curso)

    assert algun_docente in texto_docente
    assert "Lunes" in texto_docente
    assert texto_curso  # no vacío
