"""
Test: chequeo_factibilidad_necesaria detecta periodos_colacion_est/doc
mal apuntados a un recreo o jefatura (RLE.05)
==========================================================================
Regresión de un bug real (agosto 2026, ver sugerencias_y_cambios.md §1.4):
convertir_excel_fases.py confundió la numeración "Bloque N" propia del
colegio (solo cuenta períodos de clase) con el `orden` interno (que también
numera Jefatura y los recreos) — el resultado fue `periodos_colacion_est`
apuntando a un Recreo real en vez del bloque de almuerzo real.

Esto pasó desapercibido en su momento porque un recreo nunca tiene clase
asignada, así que `completar.completar_grupo_b` lo encontraba "libre"
siempre — RJE.02 nunca fallaba, pero por la razón equivocada. Este test
verifica que ahora `chequeo_factibilidad_necesaria` (que corre ANTES de
construir nada) atrapa esta clase de error de entrada, sin importar de
qué conversor/instancia haya venido el dato mal.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.instancia import CargaCurricular, Curso, Docente, Instancia, Periodo
from problem.horarios_escolares.nucleo.decoder import chequeo_factibilidad_necesaria

PLAN = ["clase", "clase", "recreo", "clase", "clase", "clase", "recreo", "clase", "clase"]


def _periodos():
    periodos = []
    for i, tipo in enumerate(PLAN, start=1):
        dur = 45 if tipo == "clase" else 20
        periodos.append(Periodo(orden=i, tipo=tipo, nombre=f"{tipo}{i}", duracion_min=dur))
    return periodos


def _instancia_base(periodos_colacion_est=(), periodos_colacion_doc=()):
    periodos = _periodos()
    ordenes_clase = [p.orden for p in periodos if p.tipo == "clase"]
    docente = Docente("Ana", {("Lunes", o): True for o in ordenes_clase})
    curso = Curso("1A", "Primero A", max_bloques_dia={"Lunes": 7}, requiere_colacion_est={"Lunes": True})
    cargas = [CargaCurricular("1A", "Matemáticas", 3, ("Ana",))]
    return Instancia(
        dias=["Lunes"], periodos=periodos, docentes={"Ana": docente}, cursos={"1A": curso}, cargas=cargas,
        periodos_colacion_est=periodos_colacion_est, periodos_colacion_doc=periodos_colacion_doc,
    )


def test_periodos_colacion_est_apuntando_a_un_recreo_es_detectado():
    """orden=3 es 'recreo' en PLAN — mismo tipo de error que el bug real."""
    instancia = _instancia_base(periodos_colacion_est=(3,))
    chequeo = chequeo_factibilidad_necesaria(instancia)
    assert not chequeo.ok
    assert any("periodos_colacion_est" in p and "recreo" in p for p in chequeo.problemas)


def test_periodos_colacion_doc_apuntando_a_un_recreo_es_detectado():
    instancia = _instancia_base(periodos_colacion_doc=(7,))
    chequeo = chequeo_factibilidad_necesaria(instancia)
    assert not chequeo.ok
    assert any("periodos_colacion_doc" in p and "recreo" in p for p in chequeo.problemas)


def test_periodos_colacion_est_con_orden_inexistente_es_detectado():
    instancia = _instancia_base(periodos_colacion_est=(99,))
    chequeo = chequeo_factibilidad_necesaria(instancia)
    assert not chequeo.ok
    assert any("periodos_colacion_est" in p and "no existe" in p for p in chequeo.problemas)


def test_periodos_colacion_est_apuntando_a_clase_pasa_limpio():
    """Bloques de clase reales (1, 2) — el caso correcto, sin problemas."""
    instancia = _instancia_base(periodos_colacion_est=(1, 2))
    chequeo = chequeo_factibilidad_necesaria(instancia)
    assert chequeo.ok, chequeo.problemas
