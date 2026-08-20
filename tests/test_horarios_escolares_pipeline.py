"""
Test de integración: HORARIOS_ESCOLARES a través del Domain Registry + BD
============================================================================
A diferencia de ``test_horarios_escolares_domain.py`` (que usa el dominio de
forma standalone), este test corre el camino REAL que usa ``main.py`` en
producción: registrar el dominio, crear tablas, poblar instancias, insertar
un experimento en la cola, y dejar que ``runner.procesar_experimento``
lo resuelva vía ``universal_solver`` — contra una base de datos SQLite
temporal (``OII_DB_PATH``), nunca la real (``data/database/resultados.db``).

Usa la instancia ``he01`` (la más chica de la familia) con pocas
iteraciones, para que el test sea rápido.
"""

import os
import shutil
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


@pytest.fixture
def bd_temporal(tmp_path, monkeypatch):
    """Apunta OII_DB_PATH a una BD SQLite temporal y limpia outputs/ al salir."""
    db_path = str(tmp_path / "resultados_test.db")
    monkeypatch.setenv("OII_DB_PATH", db_path)

    # Reimportar bd.sqlite/connection con la variable de entorno ya seteada,
    # por si otro test anterior en el mismo proceso ya las importó.
    for mod in list(sys.modules):
        if mod.startswith("bd."):
            del sys.modules[mod]

    yield db_path

    outputs_transitorio = os.path.join("outputs", "results", "transitorio")
    if os.path.isdir(outputs_transitorio):
        shutil.rmtree(outputs_transitorio, ignore_errors=True)


def test_dominio_queda_registrado():
    from solver.domain_managers import ensure_registered
    from solver.domain_managers.registry import get as get_domain

    ensure_registered()
    entry = get_domain("HORARIOS_ESCOLARES")
    assert entry.config_key == "horarios_escolares"
    assert entry.insert_instances is not None
    assert entry.execute_experiment is not None


def test_analysis_meta_tiene_todas_las_claves_que_pide_scripts_analisis():
    """Regresión: Scripts/analisis_pkg/processing.py lee cfg['sub'],
    cfg['inst_key'], cfg['uses_bin'], cfg['title_prefix'] y
    cfg['obtenerArchivos_kwargs'] directo (sin .get()) — si falta una,
    analizar_problema() revienta con KeyError en cuanto alguien corra
    Scripts/analisis.py. Bug real: al registrar el dominio originalmente
    solo se pusieron 'sub' y 'uses_bin'."""
    from solver.domain_managers import ensure_registered
    from solver.domain_managers.registry import get as get_domain

    ensure_registered()
    meta = get_domain("HORARIOS_ESCOLARES").analysis_meta

    for clave in ("sub", "inst_key", "uses_bin", "title_prefix", "obtenerArchivos_kwargs"):
        assert clave in meta, f"analysis_meta le falta '{clave}'"


def test_pipeline_completo_end_to_end(bd_temporal):
    from bd.sqlite import BD
    from solver.domain_managers import ensure_registered
    from solver.runner import procesar_experimento

    ensure_registered()
    bd = BD()

    # 1) Crear tablas + poblar instancias (equivalente a Scripts/crearBD.py)
    bd.construirTablas()

    instancias = bd.obtenerInstancias(["he01"])
    assert len(instancias) == 1, "insertar_instancias() debería haber cargado he01"
    id_instancia = instancias[0][0]

    # 2) Insertar UN experimento en la cola (equivalente a Scripts/poblarDB.py)
    data_experimento = {
        "experimento": "he01",
        "MH": "SBOA",
        "binarizacion": "N/A",
        "paramMH": "iter:5,pop:5",
        "ML": "",
        "paramML": "",
        "ML_FS": "",
        "paramML_FS": "",
        "estado": "pendiente",
    }
    bd.insertarExperimentos(data_experimento, 1, id_instancia)

    # 3) Ejecutar el experimento pendiente (equivalente a main.py, una vuelta)
    with bd:
        fila = bd.obtenerExperimento()
        assert fila is not None, "Debería haber un experimento pendiente"
        procesar_experimento(fila, bd)

        cursor = bd.getCursor()
        cursor.execute(
            "SELECT estado FROM experimentos WHERE id_experimento = ?",
            (fila[0][0],),
        )
        estado_final = cursor.fetchone()[0]
        assert estado_final == "terminado", f"El experimento terminó en estado '{estado_final}'"

        cursor.execute(
            "SELECT fitness FROM resultados WHERE fk_id_experimento = ?",
            (fila[0][0],),
        )
        resultado = cursor.fetchone()
        assert resultado is not None, "Debería existir una fila en 'resultados'"
        assert resultado[0] is not None
