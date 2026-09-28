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

import dataclasses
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

    def _instancia_con_racha_y_hueco_separado(self):
        """13 períodos (patrón real del colegio: jefatura + 10 bloques de
        clase + 2 recreos) — el plan de 9 períodos de ``_periodos()`` no
        tiene espacio suficiente para una racha ≥Θ *y* un hueco genuino
        alcanzable a la vez (con solo 7 bloques de clase, una racha de
        300+ min ya consume 6, y el único que sobra queda fuera del rango
        [primero,último activo])."""
        periodos = [
            Periodo(orden=1, tipo="jefatura", nombre="Bloque 0", duracion_min=15),
            Periodo(orden=2, tipo="clase", nombre="B1", duracion_min=45),
            Periodo(orden=3, tipo="clase", nombre="B2", duracion_min=45),
            Periodo(orden=4, tipo="recreo", nombre="R1", duracion_min=20),
            Periodo(orden=5, tipo="clase", nombre="B3", duracion_min=45),
            Periodo(orden=6, tipo="clase", nombre="B4", duracion_min=45),
            Periodo(orden=7, tipo="recreo", nombre="R2", duracion_min=15),
            Periodo(orden=8, tipo="clase", nombre="B5", duracion_min=45),
            Periodo(orden=9, tipo="clase", nombre="B6", duracion_min=45),
            Periodo(orden=10, tipo="clase", nombre="B7", duracion_min=45),
            Periodo(orden=11, tipo="clase", nombre="B8", duracion_min=45),
            Periodo(orden=12, tipo="clase", nombre="B9", duracion_min=45),
            Periodo(orden=13, tipo="clase", nombre="B10", duracion_min=45),
        ]
        ordenes_clase = [p.orden for p in periodos if p.tipo == "clase"]
        docente = Docente("Ana", {("Lunes", o): True for o in ordenes_clase}, jornada_contractual_min=1200)
        return Instancia(
            dias=["Lunes"], periodos=periodos, docentes={"Ana": docente}, cursos={}, cargas=[],
            # Ventana real del colegio (Bloque 7/8): con A-19 la colación
            # solo es obligatoria si el docente sigue después de Bloque 8.
            theta_colacion_doc_min=300, periodos_colacion_doc=(10, 11),
        )

    def test_hueco_a_mitad_de_la_jornada_se_encuentra(self):
        """Ana ocupada en 2,3,5,6,8,9 — racha continua real [2..9] (con los
        recreos 4 y 7 intermedios) = 45+45+20+45+45+15+45+45 = 305 min ≥
        Θ=300. Ocupada de nuevo en 12 (racha aparte, no llega a 300 por sí
        sola). Los bloques 10 y 11 quedan genuinamente libres ENTRE ambas
        rachas — el primero (10) es un candidato válido de colación, sin
        estar pegado a los extremos de la racha que disparó la exigencia."""
        instancia = self._instancia_con_racha_y_hueco_separado()
        resultado = ResultadoConstruccion(
            nodos=[], grilla={},
            ocupacion_curso={},
            ocupacion_docente={("Ana", "Lunes", o): "X" for o in (2, 3, 5, 6, 8, 9, 12)},
            bloques_sin_ubicar=0,
        )
        grupo_b = GrupoB()
        necesita, candidato = _colacion_requerida_y_candidato(instancia, "Ana", "Lunes", resultado, grupo_b)
        assert necesita is True
        assert candidato == 10

    def test_jornada_100_por_ciento_ocupada_no_encuentra_candidato(self):
        """Sin ningún hueco en todo el tramo activo, sigue siendo
        correctamente 'sin_colacion_posible' (limitación real de datos)."""
        # Ventana a mitad del día: sigue trabajando después (orden 8) -> obligatoria.
        instancia = dataclasses.replace(self._instancia_base(), periodos_colacion_doc=(5, 6))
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
        """De punta a punta: con un hueco real entre dos rachas, GrupoB debe
        terminar con la colación ASIGNADA (no solo 'no incumplida')."""
        instancia = self._instancia_con_racha_y_hueco_separado()
        resultado = ResultadoConstruccion(
            nodos=[], grilla={}, ocupacion_curso={},
            ocupacion_docente={("Ana", "Lunes", o): "X" for o in (2, 3, 5, 6, 8, 9, 12)},
            bloques_sin_ubicar=0,
        )
        grupo_b = completar_grupo_b(instancia, resultado)
        assert ("Ana", "Lunes", 10) in grupo_b.colacion_docente
        assert grupo_b.docentes_sin_colacion_posible == []


class TestPeriodosColacionDocEsEstricto:
    """Decisión de equipo (25-ago-2026, corrige la de 22-ago-2026): Bloque
    7/8 es el ÚNICO bloque permitido para colación docente, sin fallback —
    confirmado contra el horario real completo (``00 - Programación
    Cursos...xlsm``, hoja "PARRILLA SEMANAL POR CURSO") que en los 8 cursos,
    todos los días que aplica, la colación (estudiantil Y docente) SIEMPRE
    cae en Bloque 7/8, nunca en otro período — cero excepciones. La versión
    22-ago-2026 relajaba esto con un fallback porque restringir a solo el
    preferido hacía saltar 'docentes sin colación posible' de 3 a 18 bajo
    vectores aleatorios — pero eso es un síntoma de que Nivel 2
    (``construccion._candidatos_validos``) no protegía lo suficiente el
    bloque preferido, no una razón real para permitir colación fuera de
    7/8 (algo que el colegio real nunca hace). La corrección de fondo está
    en Nivel 2 (ver ``TestConstruccionReservaColacionEstudiantil`` y el
    peso ×10 de ``riesgo_colacion_doc``/``agota_colacion_est``); acá solo
    se fija el contrato de Nivel 2.5: sin fallback."""

    def _instancia(self):
        """13 períodos (patrón real: jefatura + 10 bloques de clase + 2
        recreos, orden 10/11 = Bloque 7/8 reales) — necesario para poder
        construir una racha genuinamente continua ≥300 min con margen
        aparte para el bloque preferido (con el plan corto de 9 períodos
        no alcanza: una racha ≥300 ya consume casi todos los bloques)."""
        periodos = [
            Periodo(orden=1, tipo="jefatura", nombre="Bloque 0", duracion_min=15),
            Periodo(orden=2, tipo="clase", nombre="B1", duracion_min=45),
            Periodo(orden=3, tipo="clase", nombre="B2", duracion_min=45),
            Periodo(orden=4, tipo="recreo", nombre="R1", duracion_min=20),
            Periodo(orden=5, tipo="clase", nombre="B3", duracion_min=45),
            Periodo(orden=6, tipo="clase", nombre="B4", duracion_min=45),
            Periodo(orden=7, tipo="recreo", nombre="R2", duracion_min=15),
            Periodo(orden=8, tipo="clase", nombre="B5", duracion_min=45),
            Periodo(orden=9, tipo="clase", nombre="B6", duracion_min=45),
            Periodo(orden=10, tipo="clase", nombre="B7", duracion_min=45),  # preferido (Bloque 7 real)
            Periodo(orden=11, tipo="clase", nombre="B8", duracion_min=45),  # preferido (Bloque 8 real)
            Periodo(orden=12, tipo="clase", nombre="B9", duracion_min=45),
            Periodo(orden=13, tipo="clase", nombre="B10", duracion_min=45),
        ]
        ordenes_clase = [p.orden for p in periodos if p.tipo == "clase"]
        docente = Docente("Ana", {("Lunes", o): True for o in ordenes_clase}, jornada_contractual_min=1200)
        return Instancia(
            dias=["Lunes"], periodos=periodos, docentes={"Ana": docente}, cursos={}, cargas=[],
            theta_colacion_doc_min=300, periodos_colacion_doc=(10, 11),  # solo los preferidos
        )

    def test_usa_el_preferido_cuando_esta_libre(self):
        """Ana ocupada en 2,3,5,6,8,9 (racha continua real [2..9] = 305
        min ≥ Θ) y de nuevo en 12 (racha aparte). Bloques 10 y 11
        (preferidos) están libres — se usa el primero (10), no hace falta
        caer al bloque de clase genérico (13, también libre)."""
        instancia = self._instancia()
        resultado = ResultadoConstruccion(
            nodos=[], grilla={}, ocupacion_curso={},
            ocupacion_docente={("Ana", "Lunes", o): "X" for o in (2, 3, 5, 6, 8, 9, 12)},
            bloques_sin_ubicar=0,
        )
        grupo_b = GrupoB()
        necesita, candidato = _colacion_requerida_y_candidato(instancia, "Ana", "Lunes", resultado, grupo_b)
        assert necesita is True
        assert candidato == 10

    def test_sin_colacion_posible_si_ambos_preferidos_ocupados(self):
        """Misma racha [2..9] ≥300, pero ahora Ana también tiene clase en
        AMBOS preferidos (10, 11) — sin fallback, esto es honestamente 'sin
        colación posible', aunque el bloque 12 esté libre (el colegio real
        nunca pondría la colación ahí)."""
        instancia = self._instancia()
        resultado = ResultadoConstruccion(
            nodos=[], grilla={}, ocupacion_curso={},
            ocupacion_docente={("Ana", "Lunes", o): "X" for o in (2, 3, 5, 6, 8, 9, 10, 11, 13)},
            bloques_sin_ubicar=0,
        )
        grupo_b = GrupoB()
        necesita, candidato = _colacion_requerida_y_candidato(instancia, "Ana", "Lunes", resultado, grupo_b)
        assert necesita is True
        assert candidato is None

    def test_real_colegio_real_sin_colacion_posible_es_raro(self):
        """Sobre colegio_real.json, con Nivel 2 reforzado (peso ×10 a
        agotar Bloque 7/8) y sin fallback en Nivel 2.5, 'sin colación
        posible' debe seguir siendo un puñado, no las 18 que salían con
        Bloque 7/8 estricto SIN el refuerzo de Nivel 2 (22-ago-2026)."""
        import os
        ruta = os.path.join(
            os.path.dirname(__file__), "..", "src", "problem", "horarios_escolares",
            "Instances", "colegio_real.json",
        )
        if not os.path.exists(ruta):
            pytest.skip("colegio_real.json no existe")
        from problem.horarios_escolares.io.io_instancias import cargar_instancia_json

        instancia = cargar_instancia_json(ruta)
        rng = np.random.default_rng(0)
        vector = rng.uniform(0, 1, dimension(instancia))
        r = decodificar(instancia, vector)
        assert len(r.grupo_b.docentes_sin_colacion_posible) <= 5, r.grupo_b.docentes_sin_colacion_posible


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
        # Ventana a mitad del día: la jornada sigue después -> obligatoria.
        instancia = dataclasses.replace(_instancia_un_docente(demanda=7), periodos_colacion_doc=(5, 6))
        rng = np.random.default_rng(0)
        vector = rng.uniform(0, 1, dimension(instancia))
        resultado = decodificar(instancia, vector)
        assert resultado.grupo_b.docentes_sin_colacion_posible == [("Marta", "Lunes")]


class TestColacionOpcionalSiTerminaAntes:
    """A-19 (24-sep-2026): la colación le corresponde a quien tiene una racha
    ≥ Θ, pero solo es OBLIGATORIA si sigue trabajando después de la ventana
    (Bloque 8). Si su jornada termina antes o durante, se marca como
    opcional: no penaliza ni cuenta como permanencia."""

    def _instancia(self):
        return TestBusquedaDeCandidatoEncuentraElHueco()._instancia_con_racha_y_hueco_separado()

    def _resultado(self, ordenes):
        return ResultadoConstruccion(
            nodos=[], grilla={}, ocupacion_curso={},
            ocupacion_docente={("Ana", "Lunes", o): "X" for o in ordenes},
            bloques_sin_ubicar=0,
        )

    def test_sale_a_las_13_colacion_opcional_en_bloque_7(self):
        # B1..B6 seguidos (305 min) y se va: órdenes 2,3,5,6,8,9.
        instancia = self._instancia()
        grupo_b = completar_grupo_b(instancia, self._resultado((2, 3, 5, 6, 8, 9)))
        assert grupo_b.docentes_sin_colacion_posible == []
        assert grupo_b.colacion_docente == set()
        assert grupo_b.colacion_docente_opcional == {("Ana", "Lunes", 10)}

    def test_opcional_no_se_exige(self):
        instancia = self._instancia()
        necesita, candidato = _colacion_requerida_y_candidato(
            instancia, "Ana", "Lunes", self._resultado((2, 3, 5, 6, 8, 9)), GrupoB())
        assert (necesita, candidato) == (False, None)

    def test_termina_en_bloque_8_con_7_y_8_ocupados_no_es_falla(self):
        # Trabaja hasta Bloque 8 inclusive y se va: no sigue DESPUÉS de la ventana.
        instancia = self._instancia()
        grupo_b = completar_grupo_b(instancia, self._resultado((2, 3, 5, 6, 8, 9, 10, 11)))
        assert grupo_b.docentes_sin_colacion_posible == []
        assert grupo_b.colacion_docente_opcional == set()  # no hay bloque libre en la ventana

    def test_sigue_despues_de_bloque_8_sin_hueco_es_falla(self):
        instancia = self._instancia()
        grupo_b = completar_grupo_b(instancia, self._resultado((2, 3, 5, 6, 8, 9, 10, 11, 12)))
        assert grupo_b.docentes_sin_colacion_posible == [("Ana", "Lunes")]

    def test_opcional_no_suma_permanencia(self):
        from problem.horarios_escolares.nucleo.objetivo import calcular_perm_fis

        instancia = self._instancia()
        resultado = self._resultado((2, 3, 5, 6, 8, 9))
        grupo_b = completar_grupo_b(instancia, resultado)
        # Span B1..B6 = 305 min; la colación opcional en Bloque 7 no lo alarga.
        assert calcular_perm_fis(instancia, resultado, grupo_b) == 305

    def test_vista_muestra_colacion_opcional(self):
        from problem.horarios_escolares.io.vistas import vista_docente

        instancia = self._instancia()
        resultado = self._resultado((2, 3, 5, 6, 8, 9))
        grupo_b = completar_grupo_b(instancia, resultado)
        assert "Colación (opcional)" in vista_docente(instancia, resultado.grilla, grupo_b, "Ana")

    def test_prevencion_no_castiga_tramo_que_termina_antes_de_la_ventana(self):
        instancia = self._instancia()
        ocupacion = {("Ana", "Lunes", o): "X" for o in (2, 3, 5, 6, 8)}
        # Cerrar B1..B6 (agregar orden 9) ya no es riesgo: la ventana queda libre.
        assert _sellaria_racha_sin_colacion(instancia, "Ana", "Lunes", 9, ocupacion) is False
