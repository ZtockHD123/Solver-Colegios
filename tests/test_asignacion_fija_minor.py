"""
Test: 'Minor' como asignación EXÓGENA y FIJA (``AsignacionFija``) — decisión
del profesor guía, 23-ago-2026
============================================================================
Contexto real: el profesor guía indicó que las ofertas "Minor" (modalidad
"Electiva" aplicada a 1°/2° medio, fuera del alcance formal de RCP.04) no
deben EXCLUIRSE del problema (eso rompe las horas mínimas curriculares del
curso), sino tratarse como una asignación exógena y fija a los profesores de
"la solución inicial" — el horario real que el colegio ya tiene funcionando.
Se implementó ``instancia.AsignacionFija`` + ``Instancia.asignaciones_fijas``,
sembrada en ``colorear_dsatur`` igual que 'Jefatura' (ver
test_jefatura_bloque0.py), con una diferencia clave: 'Jefatura' vive en su
propio tipo de período ('jefatura'), nunca puede chocar con un Nodo regular;
'Minor' vive en un período tipo 'clase' REAL, así que sí puede chocar — tanto
en el curso como en el docente — y hace falta excluirlo explícitamente de
Dsatur (``bloques_fijos``/``docentes_fijos`` en ``_candidatos_validos``).

Puntos clave que estos tests fijan como contrato:
- No consume dimensión del vector de prioridades (igual que Jefatura).
- Aparece en la grilla todos los (día, orden) que declara, con nodo_id=-2
  (sentinel, distinto de Jefatura=-1).
- Dsatur NUNCA le asigna a un nodo regular/franja ni el mismo curso ni el
  mismo docente en ese (día, orden) — regresión de un bug real encontrado
  al regenerar `colegio_real.json`: el docente de un "Minor" (ej. Vicente
  García) también dicta clases regulares a OTROS cursos, y sin la exclusión
  explícita por docente, Dsatur lo doble-reservaba en el mismo bloque.
- ``chequeo_factibilidad_necesaria`` cuenta la demanda semanal por (curso,
  día, orden) DISTINTO, no por fila: varias ofertas "Minor" (G1/G2/G3) son
  secciones PARALELAS simultáneas en el mismo bloque, no bloques adicionales
  — regresión de un bug propio (doble conteo) encontrado y corregido antes
  de que este test existiera.
"""

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.nucleo.auditoria import OK, auditar
from problem.horarios_escolares.nucleo.construccion import colorear_dsatur, construir_nodos_franja, asignar_docentes
from problem.horarios_escolares.nucleo.decoder import chequeo_factibilidad_necesaria, decodificar, dimension, _partir_vector
from problem.horarios_escolares.instancia import (
    AsignacionFija, CargaCurricular, Curso, Docente, Instancia, Periodo,
)


def _instancia_con_minor(docente_minor_tambien_dicta_regular: bool = True) -> Instancia:
    """2 cursos (1MA, 1MB), patrón real simplificado: 4 bloques de clase por
    día, 2 días. "Minor" ocupa (Jueves, orden=2) para ambos cursos a la vez,
    con un docente que —si el flag está activo— TAMBIÉN dicta una carga
    regular a OTRO curso (2MA), para poder reproducir el bug real de
    doble-reserva de docente."""
    periodos = [
        Periodo(orden=1, tipo="clase", nombre="Bloque 1", duracion_min=45),
        Periodo(orden=2, tipo="clase", nombre="Bloque 2", duracion_min=45),
        Periodo(orden=3, tipo="recreo", nombre="Recreo 1", duracion_min=20),
        Periodo(orden=4, tipo="clase", nombre="Bloque 3", duracion_min=45),
    ]
    dias = ["Lunes", "Jueves"]
    ordenes_clase = [1, 2, 4]

    profe_minor = Docente(
        "Vicente García", {(d, o): True for d in dias for o in ordenes_clase}, jornada_contractual_min=1200,
    )
    profe_regular_1ma = Docente(
        "Ana Ruiz", {(d, o): True for d in dias for o in ordenes_clase}, jornada_contractual_min=1200,
    )
    profe_regular_2ma = Docente(
        "Bruno Soto", {(d, o): True for d in dias for o in ordenes_clase}, jornada_contractual_min=1200,
    )

    docentes = {
        "Vicente García": profe_minor,
        "Ana Ruiz": profe_regular_1ma,
        "Bruno Soto": profe_regular_2ma,
    }

    curso_1ma = Curso("1MA", "1° medio A", max_bloques_dia={d: 3 for d in dias})
    curso_1mb = Curso("1MB", "1° medio B", max_bloques_dia={d: 3 for d in dias})
    curso_2ma = Curso("2MA", "2° medio A", max_bloques_dia={d: 3 for d in dias})

    cargas = [
        CargaCurricular("1MA", "Matemáticas", 4, ("Ana Ruiz",)),
        CargaCurricular("1MB", "Matemáticas", 4, ("Ana Ruiz",)),
    ]
    if docente_minor_tambien_dicta_regular:
        # Vicente García (el mismo docente del "Minor") también dicta una
        # carga regular a 2MA — con demanda 2/2 días, Dsatur necesita
        # colocarlo en ambos días, y sin la exclusión por docente podría
        # caerle justo en (Jueves, 2), donde 'Minor' ya lo ocupa.
        cargas.append(CargaCurricular("2MA", "Historia", 2, ("Vicente García",)))

    asignaciones_fijas = (
        AsignacionFija(cursos=("1MA", "1MB"), dia="Jueves", orden=2, asignatura="Minor - G1", docente="Vicente García"),
    )

    return Instancia(
        dias=dias, periodos=periodos, docentes=docentes,
        cursos={"1MA": curso_1ma, "1MB": curso_1mb, "2MA": curso_2ma},
        cargas=cargas,
        asignaciones_fijas=asignaciones_fijas,
    )


class TestAsignacionFijaEnGrilla:
    def test_no_consume_dimension_del_vector(self):
        con = _instancia_con_minor()
        sin = _instancia_con_minor()
        sin.asignaciones_fijas = ()
        assert dimension(con) == dimension(sin)

    @pytest.mark.parametrize("seed", range(10))
    def test_aparece_en_la_grilla_con_nodo_id_sentinel(self, seed):
        instancia = _instancia_con_minor()
        rng = np.random.default_rng(seed)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)
        entrada = resultado.grilla.get(("Jueves", 2), {}).get("Vicente García:1MA+1MB")
        assert entrada is not None
        etiqueta, nodo_id = entrada
        assert etiqueta == "Minor - G1"
        assert nodo_id == -2  # sentinel: distinto de Jefatura (-1) y de nodos regulares (>=0)


class TestSinDobleReservaDeDocenteNiCurso:
    @pytest.mark.parametrize("seed", range(20))
    def test_docente_de_minor_no_es_doble_reservado_en_su_propio_bloque(self, seed):
        """Regresión del bug real: Vicente García dicta 'Minor' en (Jueves,2)
        Y una carga regular a 2MA — Dsatur no debe asignarle 2MA ahí."""
        instancia = _instancia_con_minor(docente_minor_tambien_dicta_regular=True)
        rng = np.random.default_rng(seed)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)
        entradas = resultado.grilla.get(("Jueves", 2), {})
        docentes_vistos = [clave.split(":", 1)[0] for clave in entradas]
        assert docentes_vistos.count("Vicente García") == 1, entradas

    @pytest.mark.parametrize("seed", range(20))
    def test_curso_de_minor_no_recibe_otra_clase_en_su_propio_bloque(self, seed):
        instancia = _instancia_con_minor()
        rng = np.random.default_rng(seed)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)
        entradas = resultado.grilla.get(("Jueves", 2), {})
        cursos_vistos = []
        for clave in entradas:
            _docente, cursos_str = clave.split(":", 1)
            cursos_vistos.extend(cursos_str.split("+"))
        assert cursos_vistos.count("1MA") == 1, entradas
        assert cursos_vistos.count("1MB") == 1, entradas

    @pytest.mark.parametrize("seed", range(15))
    def test_auditoria_rle01_rle02_ok_con_asignacion_fija_presente(self, seed):
        instancia = _instancia_con_minor()
        rng = np.random.default_rng(seed)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)
        hallazgos = auditar(instancia, resultado)
        for h in hallazgos:
            if h.codigo in ("RLE.01", "RLE.02"):
                assert h.estado == OK, h.detalle


class TestChequeoFactibilidad:
    def test_secciones_paralelas_simultaneas_no_se_duplican_en_la_demanda(self):
        """3 ofertas 'Minor' (G1/G2/G3) alternativas en el MISMO (día,orden)
        para el mismo par de cursos cuentan como 1 bloque semanal, no 3."""
        instancia = _instancia_con_minor(docente_minor_tambien_dicta_regular=False)
        instancia.asignaciones_fijas = (
            AsignacionFija(("1MA", "1MB"), "Jueves", 2, "Minor - G1", "Vicente García"),
            AsignacionFija(("1MA", "1MB"), "Jueves", 2, "Minor - G2", "Bruno Soto"),
            AsignacionFija(("1MA", "1MB"), "Jueves", 2, "Minor - G3", "Ana Ruiz"),
        )
        chequeo = chequeo_factibilidad_necesaria(instancia)
        # 1MA: 4 (regular) + 1 (un solo bloque real ocupado, pese a 3 filas) = 5 <= 6 (tope semanal físico)
        assert chequeo.ok, chequeo.problemas

class TestSeccionesParalelasNoAgotanElTopeDiario:
    """Regresión de un bug real, 26-ago-2026: ``colorear_dsatur`` sembraba
    ``ocupacion_curso_dia`` (el contador que usa RJE.01/``max_bloques_dia``
    para saber cuánto le queda disponible a un curso ese día) sumando +1
    por cada FILA de ``asignaciones_fijas``, no por (curso,día,orden)
    DISTINTO — así que 3 secciones paralelas de "Minor" (G1/G2/G3) en el
    MISMO bloque triplicaban el gasto real contra el tope diario. Efecto
    real medido sobre `colegio_real.json`: 1°/2° medio (con Minor en 3
    secciones paralelas) quedaba SIEMPRE con exactamente 4 bloques sin
    poder ubicar, en el 100% de 15 semillas probadas — no por mala suerte
    del heurístico, sino porque el conteo le restaba 4 bloques de sobra a
    cada curso, todos los días, sin importar el vector. Corregido: se
    cuenta por (curso,día,orden) distinto (mismo criterio que
    ``bloques_fijos``, que ya estaba bien)."""

    def _instancia_con_minor_g1_g2_g3(self):
        """1 curso, 1 día con 4 bloques de clase. 3 secciones paralelas de
        "Minor" (G1/G2/G3, un docente distinto cada una) ocupan el MISMO
        (Lunes, orden=1) — 1 bloque real de los 4 disponibles ese día. Una
        carga regular de 3 bloques debe poder ubicarse COMPLETA en los 3
        bloques restantes (orden 2,3,4) — con el bug, el contador arrancaba
        en 3 (una fila de Minor por sección) en vez de 1, dejando solo
        1 bloque libre real en vez de 3."""
        periodos = [
            Periodo(orden=1, tipo="clase", nombre="Bloque 1", duracion_min=45),
            Periodo(orden=2, tipo="clase", nombre="Bloque 2", duracion_min=45),
            Periodo(orden=3, tipo="clase", nombre="Bloque 3", duracion_min=45),
            Periodo(orden=4, tipo="clase", nombre="Bloque 4", duracion_min=45),
        ]
        dias = ["Lunes"]
        ordenes_clase = [1, 2, 3, 4]
        docentes = {
            nombre: Docente(nombre, {("Lunes", o): True for o in ordenes_clase}, jornada_contractual_min=1200)
            for nombre in ("Minor G1", "Minor G2", "Minor G3", "Profe Regular")
        }
        curso = Curso("1MA", "1° medio A", max_bloques_dia={"Lunes": 4})
        cargas = [CargaCurricular("1MA", "Matemáticas", 3, ("Profe Regular",))]
        asignaciones_fijas = tuple(
            AsignacionFija(cursos=("1MA",), dia="Lunes", orden=1, asignatura=f"Minor - {g}", docente=f"Minor {g}")
            for g in ("G1", "G2", "G3")
        )
        return Instancia(
            dias=dias, periodos=periodos, docentes=docentes,
            cursos={"1MA": curso}, cargas=cargas, asignaciones_fijas=asignaciones_fijas,
        )

    @pytest.mark.parametrize("seed", range(10))
    def test_curso_usa_los_3_bloques_restantes_pese_a_3_secciones_paralelas(self, seed):
        instancia = self._instancia_con_minor_g1_g2_g3()
        rng = np.random.default_rng(seed)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)
        nodo = next(n for n in resultado.nodos if n.etiqueta == "Matemáticas")
        assert len(nodo.bloques_asignados) == 3, (
            f"seed={seed}: la carga regular debía ubicarse completa (3/3) — "
            f"quedó en {len(nodo.bloques_asignados)}/3, señal de que las 3 secciones "
            f"paralelas de Minor siguen agotando de más el tope diario"
        )


class TestChequeoFactibilidad:
    def test_sobrecupo_real_si_la_demanda_fija_excede_el_tope(self):
        """Si el 'Minor' sí agrega demanda genuina que excede el tope
        semanal del curso, chequeo_factibilidad_necesaria debe reportarlo
        (RCP.01) — no debe quedar tapado por el mecanismo de deduplicación."""
        instancia = _instancia_con_minor(docente_minor_tambien_dicta_regular=False)
        instancia.cursos["1MA"].max_bloques_dia = {"Lunes": 3, "Jueves": 3}  # tope semanal = 6
        # 4 regulares + 3 bloques fijos genuinamente distintos (no simultáneos) = 7 > 6.
        instancia.asignaciones_fijas = (
            AsignacionFija(("1MA", "1MB"), "Lunes", 1, "Minor - A", "Vicente García"),
            AsignacionFija(("1MA", "1MB"), "Lunes", 2, "Minor - B", "Bruno Soto"),
            AsignacionFija(("1MA", "1MB"), "Jueves", 1, "Minor - C", "Ana Ruiz"),
        )
        chequeo = chequeo_factibilidad_necesaria(instancia)
        assert not chequeo.ok
        assert any("1MA" in p and "excede" in p for p in chequeo.problemas), chequeo.problemas
