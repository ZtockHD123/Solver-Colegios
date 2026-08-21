"""
Test: RLD.03 (colación docente) es alcanzable en la práctica
================================================================
Dos bugs reales encontrados en revisión (agosto 2026), ambos corregidos:

1. **Prevención en Nivel 2** (``construccion.py``): ``_candidatos_validos``
   evita, mientras haya alternativa, colocar un bloque que dejaría a algún
   docente del nodo en una racha continua ≥ Θ sin NINGÚN período libre en
   ``periodos_colacion_doc`` dentro de esa racha — mismo patrón usado para
   RJE.02 (evitar sellar bloques reservados para colación estudiantil).

2. **Búsqueda del candidato en Nivel 2.5** (``completar.py``, corregido
   agosto 2026 — segunda revisión): la búsqueda original buscaba el período
   libre *dentro* de la "ventana continua" ya construida — pero, por
   construcción, todo período de esa ventana estaba ocupado (por definición
   de "continua"), así que esa búsqueda nunca podía tener éxito.
   Confirmado empíricamente: 0 colaciones docentes ubicadas NUNCA (ni una
   sola vez) en ninguna corrida, incluida ``colegio_real.json`` con datos
   reales. La corrección (``_colacion_requerida_y_candidato``) busca en
   cambio dentro de TODO el tramo [primer período activo, último período
   activo] del día — el mismo rango que define ``Span_{d,s}`` — donde sí
   puede vivir un hueco real sin dejar de estar contenido en la jornada
   activa del docente.

Con ambos arreglos: cuando existe holgura real (más disponibilidad que
demanda), la construcción evita sellar una racha ≥ Θ y, si aun así se
sella, la búsqueda en Nivel 2.5 ahora SÍ encuentra el hueco. Cuando NO
existe holgura real (la disponibilidad propia del docente ya es, en sí
misma, una racha empaquetada ≥ Θ, ej. Camilo Aguilera/Andrés Hernández en
``colegio_real.json``), sigue sin ser alcanzable — eso no es un bug, es una
limitación real de los datos (ver ``solverImplementacion.md`` §5.2).
"""

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.nucleo.completar import GrupoB, _colacion_requerida_y_candidato, completar_grupo_b
from problem.horarios_escolares.nucleo.construccion import ResultadoConstruccion, _sellaria_racha_sin_colacion, _tramo_si_se_agrega
from problem.horarios_escolares.nucleo.decoder import decodificar, dimension
from problem.horarios_escolares.instancia import CargaCurricular, Curso, Docente, Instancia, Periodo

PLAN = ["clase", "clase", "recreo", "clase", "clase", "clase", "recreo", "clase", "clase"]


def _periodos():
    periodos = []
    for i, tipo in enumerate(PLAN, start=1):
        dur = 45 if tipo == "clase" else 20
        periodos.append(Periodo(orden=i, tipo=tipo, nombre=f"{tipo}{i}", duracion_min=dur))
    return periodos


def _instancia_un_docente(demanda: int) -> Instancia:
    """1 docente, 1 curso, 7 bloques de clase disponibles ese día
    (patrón de 'Colegio Ejemplo'/he03). ``demanda`` bloques semanales
    de una sola asignatura, dictada íntegramente por el mismo docente
    en el mismo día — el escenario donde RLD.03 puede llegar a exigirse."""
    periodos = _periodos()
    ordenes_clase = [p.orden for p in periodos if p.tipo == "clase"]  # 7 bloques
    dias = ["Lunes"]
    docente = Docente("Marta", {("Lunes", o): True for o in ordenes_clase}, jornada_contractual_min=1200)
    curso = Curso("1A", "Primero A", max_bloques_dia={"Lunes": 7}, requiere_colacion_est={"Lunes": False})
    cargas = [CargaCurricular("1A", "Matemáticas", demanda, ("Marta",))]
    return Instancia(
        dias=dias, periodos=periodos, docentes={"Marta": docente}, cursos={"1A": curso}, cargas=cargas,
        theta_colacion_doc_min=300, periodos_colacion_doc=tuple(ordenes_clase),
    )


class TestUnidadDeteccionRiesgo:
    """``_sellaria_racha_sin_colacion``: detecta correctamente cuándo un
    candidato sellaría una racha ≥ Θ sin ningún hueco para colación."""

    def _instancia_base(self):
        periodos = _periodos()
        ordenes_clase = [p.orden for p in periodos if p.tipo == "clase"]
        docente = Docente("Ana", {("Lunes", o): True for o in ordenes_clase}, jornada_contractual_min=1200)
        return Instancia(
            dias=["Lunes"], periodos=periodos, docentes={"Ana": docente}, cursos={}, cargas=[],
            theta_colacion_doc_min=300, periodos_colacion_doc=tuple(ordenes_clase),
        )

    def test_racha_completamente_empaquetada_es_riesgo(self):
        """Ana ya ocupada en 1,2,4,5,6 — agregar 8 sella 1..8 (310 min) sin
        ningún hueco (el único libre, 9, queda AFUERA del tramo)."""
        instancia = self._instancia_base()
        ocupacion = {("Ana", "Lunes", o): "X" for o in (1, 2, 4, 5, 6)}
        assert _sellaria_racha_sin_colacion(instancia, "Ana", "Lunes", 8, ocupacion) is True

    def test_racha_con_hueco_disponible_no_es_riesgo(self):
        """Si en cambio se agrega 9 (dejando 8 libre), la racha se corta en
        el recreo 7 (no queda 'intermedio' porque 8 sigue libre) — nunca
        llega a los 300 min, no hay riesgo."""
        instancia = self._instancia_base()
        ocupacion = {("Ana", "Lunes", o): "X" for o in (1, 2, 4, 5, 6)}
        assert _sellaria_racha_sin_colacion(instancia, "Ana", "Lunes", 9, ocupacion) is False

    def test_racha_corta_no_es_riesgo(self):
        instancia = self._instancia_base()
        ocupacion = {("Ana", "Lunes", o): "X" for o in (1, 2)}
        assert _sellaria_racha_sin_colacion(instancia, "Ana", "Lunes", 4, ocupacion) is False

    def test_tramo_incluye_recreo_intermedio(self):
        instancia = self._instancia_base()
        ocupacion = {("Ana", "Lunes", o): "X" for o in (1, 2, 5, 6, 8)}
        duracion, tramo, _ = _tramo_si_se_agrega(instancia, "Ana", "Lunes", 4, ocupacion)
        # 1,2,3(recreo intermedio 2-4),4,5,6,7(recreo intermedio 6-8),8
        assert tramo == [1, 2, 3, 4, 5, 6, 7, 8]
        assert duracion == 45 + 45 + 20 + 45 + 45 + 45 + 20 + 45


class TestBusquedaDeCandidatoEncuentraElHueco:
    """``_colacion_requerida_y_candidato`` (completar.py): regresión directa
    del segundo bug — antes de la corrección, esta búsqueda NUNCA podía
    encontrar un candidato (0 casos en cualquier corrida), porque buscaba
    el hueco *dentro* de la racha 100% ocupada. Estos tests instancian la
    función directamente con un ``ResultadoConstruccion``/``GrupoB``
    armados a mano, sin pasar por el decodificador completo."""

    def _instancia_base(self):
        periodos = _periodos()
        ordenes_clase = [p.orden for p in periodos if p.tipo == "clase"]
        docente = Docente("Ana", {("Lunes", o): True for o in ordenes_clase}, jornada_contractual_min=1200)
        return Instancia(
            dias=["Lunes"], periodos=periodos, docentes={"Ana": docente}, cursos={}, cargas=[],
            theta_colacion_doc_min=300, periodos_colacion_doc=tuple(ordenes_clase),
        )

    def test_hueco_a_mitad_de_la_jornada_se_encuentra(self):
        """Ana ocupada en 1,2,4,5, LIBRE en 6, ocupada en 8,9 — el tramo
        completo [1..9] = 45+45+20+45+45+20+20+45+45 = 330 min >= Θ=300,
        y el bloque 6 (clase, dentro del tramo, sin actividad) es un
        candidato válido de colación aunque no esté pegado a los extremos."""
        instancia = self._instancia_base()
        resultado = ResultadoConstruccion(
            nodos=[], grilla={},
            ocupacion_curso={},
            ocupacion_docente={("Ana", "Lunes", o): "X" for o in (1, 2, 4, 5, 8, 9)},
            bloques_sin_ubicar=0,
        )
        grupo_b = GrupoB()
        necesita, candidato = _colacion_requerida_y_candidato(instancia, "Ana", "Lunes", resultado, grupo_b)
        assert necesita is True
        assert candidato == 6

    def test_jornada_100_por_ciento_ocupada_no_encuentra_candidato(self):
        """Sin ningún hueco en todo el tramo activo, sigue siendo
        correctamente 'sin_colacion_posible' (limitación real de datos)."""
        instancia = self._instancia_base()
        resultado = ResultadoConstruccion(
            nodos=[], grilla={},
            ocupacion_curso={},
            ocupacion_docente={("Ana", "Lunes", o): "X" for o in (1, 2, 4, 5, 6, 8)},
            bloques_sin_ubicar=0,
        )
        grupo_b = GrupoB()
        necesita, candidato = _colacion_requerida_y_candidato(instancia, "Ana", "Lunes", resultado, grupo_b)
        assert necesita is True
        assert candidato is None

    def test_tramo_corto_no_necesita_colacion(self):
        instancia = self._instancia_base()
        resultado = ResultadoConstruccion(
            nodos=[], grilla={}, ocupacion_curso={},
            ocupacion_docente={("Ana", "Lunes", o): "X" for o in (1, 2)},
            bloques_sin_ubicar=0,
        )
        grupo_b = GrupoB()
        necesita, candidato = _colacion_requerida_y_candidato(instancia, "Ana", "Lunes", resultado, grupo_b)
        assert necesita is False
        assert candidato is None

    def test_integracion_completar_grupo_b_asigna_colacion_real(self):
        """De punta a punta: con un hueco real a mitad del día, GrupoB debe
        terminar con la colación ASIGNADA (no solo 'no incumplida')."""
        instancia = self._instancia_base()
        resultado = ResultadoConstruccion(
            nodos=[], grilla={}, ocupacion_curso={},
            ocupacion_docente={("Ana", "Lunes", o): "X" for o in (1, 2, 4, 5, 8, 9)},
            bloques_sin_ubicar=0,
        )
        grupo_b = completar_grupo_b(instancia, resultado)
        assert ("Ana", "Lunes", 6) in grupo_b.colacion_docente
        assert grupo_b.docentes_sin_colacion_posible == []


class TestConstruccionEvitaSellarCuandoHayHolgura:
    """Con holgura real (demanda < disponibilidad), Nivel 2 debe evitar
    SIEMPRE dejar a un docente en una racha ≥ Θ sin hueco — antes del fix,
    esto fallaba prácticamente siempre que la racha llegaba al umbral."""

    @pytest.mark.parametrize("seed", range(60))
    def test_con_2_bloques_de_holgura_nunca_falla(self, seed):
        # 5 de 7 bloques disponibles -> 2 de holgura: siempre alcanza para
        # partir el día en dos tramos < 300 min cada uno.
        instancia = _instancia_un_docente(demanda=5)
        rng = np.random.default_rng(seed)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)
        assert resultado.grupo_b.docentes_sin_colacion_posible == [], (
            f"seed={seed}: no debería fallar con holgura real"
        )

    def test_sin_holgura_real_sigue_siendo_limitacion_de_datos_no_bug(self):
        """Con demanda == disponibilidad (0 de holgura), la racha completa
        del día SIEMPRE supera Θ y no hay ningún bloque libre para ceder —
        es correcto que quede marcada 'sin_colacion_posible' (no hay forma
        de evitarlo sin mover clases a otro día, algo fuera del alcance de
        un solo nodo/Nivel 2)."""
        instancia = _instancia_un_docente(demanda=7)
        rng = np.random.default_rng(0)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)
        assert resultado.grupo_b.docentes_sin_colacion_posible == [("Marta", "Lunes")]
