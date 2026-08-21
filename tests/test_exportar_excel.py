"""
Test: exportar_excel.py — genera un .xlsx real por docente/curso y lo
vuelve a abrir para chequear que el contenido quedó bien.
"""

import os
import sys

import numpy as np
import openpyxl
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.nucleo.decoder import decodificar, dimension
from problem.horarios_escolares.io.exportar_excel import exportar_curso_excel, exportar_docente_excel
from problem.horarios_escolares.instancia import instancia_ejemplo


@pytest.fixture
def resultado_decodificado():
    instancia = instancia_ejemplo()
    rng = np.random.default_rng(1)
    vector = rng.uniform(0, 1, dimension(instancia))
    return instancia, decodificar(instancia, vector)


def test_exportar_docente_crea_archivo_valido(tmp_path, resultado_decodificado):
    instancia, r = resultado_decodificado
    ruta = str(tmp_path / "docentes" / "1_docente_Juan_Perez.xlsx")

    exportar_docente_excel(instancia, r.grilla, r.grupo_b, "Juan Pérez", ruta)

    assert os.path.exists(ruta)
    wb = openpyxl.load_workbook(ruta)
    ws = wb.active
    assert "Juan Pérez" in ws["A1"].value
    dias_en_hoja = [ws.cell(row=3, column=c).value for c in range(2, 2 + len(instancia.dias))]
    assert dias_en_hoja == instancia.dias


def test_exportar_curso_crea_archivo_valido(tmp_path, resultado_decodificado):
    instancia, r = resultado_decodificado
    ruta = str(tmp_path / "cursos" / "1_curso_1MA.xlsx")

    exportar_curso_excel(instancia, r.grilla, r.grupo_b, "1MA", ruta)

    assert os.path.exists(ruta)
    wb = openpyxl.load_workbook(ruta)
    ws = wb.active
    assert "1° medio A" in ws["A1"].value


def test_exportar_crea_carpetas_intermedias_si_no_existen(tmp_path, resultado_decodificado):
    instancia, r = resultado_decodificado
    ruta = str(tmp_path / "no_existe_todavia" / "otra_mas" / "archivo.xlsx")

    exportar_docente_excel(instancia, r.grilla, r.grupo_b, "María Soto", ruta)

    assert os.path.exists(ruta)


def test_celdas_de_clase_tienen_texto_no_vacio(tmp_path, resultado_decodificado):
    """Al menos una celda de la grilla del docente debe tener contenido
    (si el docente efectivamente dicta algo) — no todo 'Libre'/vacío."""
    instancia, r = resultado_decodificado
    ruta = str(tmp_path / "juan.xlsx")
    exportar_docente_excel(instancia, r.grilla, r.grupo_b, "Juan Pérez", ruta)

    wb = openpyxl.load_workbook(ruta)
    ws = wb.active
    valores = [
        ws.cell(row=row, column=col).value
        for row in range(4, ws.max_row + 1)
        for col in range(2, 2 + len(instancia.dias))
    ]
    assert any(v and "Matemáticas" in v for v in valores)
