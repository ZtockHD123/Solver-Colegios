"""
Test: auditoria.py — con las 31 restricciones implementadas, ya no hay
"NO_IMPLEMENTADA": todo se verifica (OK/VIOLADA) o se informa (INFO, para
las blandas). Este test confirma que el auditor detecta violaciones de
verdad (no solo que "siempre da OK") y que instancia_ejemplo() — que ahora
trae jefatura, jornada contractual y las 3 modalidades no regulares — pasa
limpio.

RLD.02 es dura desde agosto 2026 (ver jornada_laboral.py) y se compara
contra el TECHO contractual completo (no contra lo efectivamente agendado)
— con eso, instancia_ejemplo() pasa limpia sin necesitar datos inventados
para Ana Rivas/Pedro León (jornada completa, sin rol administrativo): sus
180 min lectivos de este seed están cómodos bajo el 65% de su jornada
contractual completa (900-1200 min).
"""

import copy
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.nucleo.auditoria import INFO, OK, VIOLADA, auditar
from problem.horarios_escolares.nucleo.decoder import decodificar, dimension
from problem.horarios_escolares.instancia import instancia_ejemplo


@pytest.fixture
def resultado_sano():
    instancia = instancia_ejemplo()
    rng = np.random.default_rng(1)
    vector = rng.uniform(0, 1, dimension(instancia))
    return instancia, decodificar(instancia, vector)


def test_solucion_sana_no_tiene_violaciones(resultado_sano):
    instancia, r = resultado_sano
    hallazgos = auditar(instancia, r)
    violadas = [h for h in hallazgos if h.estado == VIOLADA]
    assert violadas == [], f"No debería haber violaciones: {violadas}"


def test_rld02_dura_detecta_sobrecarga_lectiva_real(resultado_sano):
    """RLD.02 (dura desde agosto 2026): inyecta un docente cuya carga
    lectiva por sí sola ya excede el 65% de su jornada CONTRACTUAL completa
    — ni un solver exacto podría resolver esto sin bajarle horas lectivas,
    así que el auditor debe marcarlo VIOLADA (no solo INFO)."""
    instancia, r = resultado_sano
    docente_sobrecargado = next(iter(instancia.docentes))
    instancia2 = copy.deepcopy(instancia)
    instancia2.docentes[docente_sobrecargado].jornada_contractual_min = 100  # techo muy bajo
    # ``diagnostico.detalle_jornada`` se calcula una sola vez, al decodificar
    # — hay que re-decodificar contra la instancia modificada, no reusar
    # el diagnóstico de la instancia original.
    r2 = decodificar(instancia2, r.vector_procesado)
    hallazgos = auditar(instancia2, r2)
    rld02 = next(h for h in hallazgos if h.codigo == "RLD.02")
    assert rld02.estado == VIOLADA, rld02.detalle


def test_cubre_las_31_restricciones_del_modelo(resultado_sano):
    """Cada hallazgo debe quedar en OK, VIOLADA o INFO — no debe quedar
    ningún código en un estado ambiguo/desconocido."""
    instancia, r = resultado_sano
    hallazgos = auditar(instancia, r)
    for h in hallazgos:
        assert h.estado in (OK, VIOLADA, INFO)

    codigos = {h.codigo for h in hallazgos}
    esperados = {
        "RLE.01", "RLE.02", "RLE.06", "RLE.07", "RLE.08", "RLE.11",
        "RCP.01", "RCP.03", "RCP.04", "RCP.05",
        "RJE.01", "RJE.02",
        "RLD.01", "RLD.02", "RLD.03", "RLD.05", "RLD.06",
        "RPE.01-05",
    }
    assert esperados <= codigos, f"Faltan códigos: {esperados - codigos}"


def test_franjas_no_regulares_quedan_ok_para_instancia_ejemplo(resultado_sano):
    """instancia_ejemplo() sí trae Optativa/Electiva/Diferenciado — deben
    quedar en OK, no en INFO de 'sin ofertas'."""
    instancia, r = resultado_sano
    hallazgos = auditar(instancia, r)
    for codigo in ("RCP.03", "RCP.04", "RCP.05"):
        h = next(x for x in hallazgos if x.codigo == codigo)
        assert h.estado == OK, f"{codigo}: {h.detalle}"


def test_detecta_solapamiento_docente_inyectado(resultado_sano):
    """RLE.01: si se fuerza a un docente en dos cursos REALES en el mismo
    bloque, el auditor tiene que marcarlo VIOLADA."""
    instancia, r = resultado_sano
    grilla = copy.deepcopy(r.grilla)

    cursos = list(instancia.cursos)
    assert len(cursos) >= 2
    curso_a, curso_b = cursos[0], cursos[1]
    algun_bloque = next(iter(grilla))
    docente_prestado = next(iter(instancia.docentes))

    grilla.setdefault(algun_bloque, {})
    grilla[algun_bloque][f"{docente_prestado}:{curso_a}"] = ("Choque", -1)
    grilla[algun_bloque][f"{docente_prestado}:{curso_b}"] = ("Choque", -2)

    r2 = copy.copy(r)
    r2.grilla = grilla
    hallazgos = auditar(instancia, r2)
    rle01 = next(h for h in hallazgos if h.codigo == "RLE.01")
    assert rle01.estado == VIOLADA


def test_no_confunde_secciones_simultaneas_de_una_franja_con_un_choque(resultado_sano):
    """Dos secciones de LA MISMA franja (mismo nodo_id) compartiendo curso
    en el mismo bloque NO deben marcarse como violación de RLE.02."""
    instancia, r = resultado_sano
    grilla = {
        ("Lunes", 1): {
            "Lucía Tapia:1MA+1MB": ("Optativa - Artes", 99),
            "Montserrat Navia:1MA+1MB": ("Optativa - Música", 99),  # mismo nodo_id = misma franja
        }
    }
    r2 = copy.copy(r)
    r2.grilla = grilla
    hallazgos = auditar(instancia, r2)
    rle02 = next(h for h in hallazgos if h.codigo == "RLE.02")
    assert rle02.estado == OK


def test_detecta_carga_semanal_incompleta(resultado_sano):
    """RCP.01: si a un nodo regular le falta un bloque, debe marcar el desajuste."""
    instancia, r = resultado_sano
    nodos = copy.deepcopy(r.nodos)
    nodo_con_bloques = next(n for n in nodos if n.tipo == "regular" and n.bloques_asignados)
    nodo_con_bloques.bloques_asignados.pop()

    r2 = copy.copy(r)
    r2.nodos = nodos
    hallazgos = auditar(instancia, r2)
    rcp01 = next(h for h in hallazgos if h.codigo == "RCP.01")
    assert rcp01.estado == VIOLADA


def test_detecta_orientacion_dictada_por_alguien_que_no_es_el_jefe(resultado_sano):
    instancia, r = resultado_sano
    nodos = copy.deepcopy(r.nodos)
    nodo_orientacion = next(n for n in nodos if n.etiqueta == "Orientación" and n.bloques_asignados)
    otro_docente = next(d for d in instancia.docentes if d != nodo_orientacion.docentes[0])
    nodo_orientacion.docentes = (otro_docente,)

    r2 = copy.copy(r)
    r2.nodos = nodos
    hallazgos = auditar(instancia, r2)
    rle08 = next(h for h in hallazgos if h.codigo == "RLE.08")
    assert rle08.estado == VIOLADA


def test_rpe_es_siempre_informativa_nunca_violada(resultado_sano):
    instancia, r = resultado_sano
    hallazgos = auditar(instancia, r)
    rpe = next(h for h in hallazgos if h.codigo == "RPE.01-05")
    assert rpe.estado == INFO
