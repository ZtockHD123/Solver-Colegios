"""
Test: Scripts/poblarDB.py — regresión de DS_actions vacío
=============================================================
Bug real encontrado en producción: con "horarios_escolares": true pero
"DS_actions": [] (correcto para un dominio continuo, que no binariza nada),
``insertar_experimentos`` iteraba directamente sobre esa lista vacía y no
insertaba NI UN experimento — sin ningún error, solo "0 insertados" en el
resumen. La causa: el `for binarizacion in binarizaciones:` nunca corre si
`binarizaciones == []`.

Este test fija el comportamiento correcto: con DS_actions vacío, debe
insertarse igual UN experimento por combinación (instancia × dim × mh),
con binarizacion=None (mostrado como "N/A" en el resumen).
"""

import os
import sys

import pytest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# Inserción incondicional (a propósito): si pytest ya puso PROJECT_ROOT en
# sys.path por su cuenta, un "if PROJECT_ROOT not in sys.path" se salta
# también el insert de PROJECT_ROOT/src — exactamente el bug que este
# archivo está testeando, pero en la config de import del propio test.
sys.path.insert(0, PROJECT_ROOT)
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))


@pytest.fixture
def poblar_db_modulo():
    import Scripts.poblarDB as p

    # insertar_experimentos() usa 'global cantidad, log_resumen,
    # _batch_valores' — solo se inicializan dentro de 'if __name__ ==
    # "__main__"', así que al importar el módulo (no ejecutarlo como
    # script) hay que prepararlos a mano antes de llamar la función.
    p.cantidad = 0
    p.log_resumen = []
    p._batch_valores = []
    return p


def test_ds_actions_vacio_igual_inserta_un_experimento_por_combinacion(poblar_db_modulo):
    p = poblar_db_modulo
    p.config["DS_actions"] = []

    p.insertar_experimentos(
        instancias=[(1, "he01")],
        dimensiones=[1],
        mhs=["SBOA"],
        num_experimentos=1,
        iteraciones=100,
        poblacion=20,
        problemaActual="HORARIOS_ESCOLARES",
    )

    assert p.cantidad == 1, "DS_actions vacío no debería producir 0 experimentos"
    assert len(p._batch_valores) == 1
    fila = p._batch_valores[0]
    # (experimento, MH, binarizacion, paramMH, ML, paramML, ML_FS, paramML_FS, estado, fk_id_instancia, ...)
    assert fila[2] == "N/A"  # binarizacion mostrado como N/A cuando no aplica


def test_ds_actions_con_valores_mantiene_comportamiento_previo(poblar_db_modulo):
    p = poblar_db_modulo
    p.config["DS_actions"] = ["V3-ELIT", "S1-STD"]

    p.insertar_experimentos(
        instancias=[(1, "he01")],
        dimensiones=[1],
        mhs=["SBOA"],
        num_experimentos=1,
        iteraciones=100,
        poblacion=20,
        problemaActual="HORARIOS_ESCOLARES",
    )

    assert p.cantidad == 2  # una fila por cada binarización
