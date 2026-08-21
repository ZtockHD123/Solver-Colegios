"""
Test: hallazgos menores de revisiones de código (agosto 2026)
=============================================================
1. ``_reparar_swap`` (construccion.py) solo intentaba liberar un bloque
   moviendo un vecino que compartía DOCENTE con el nodo atascado — nunca
   probaba con un vecino que solo compartía CURSO (RLE.02). Si el cuello de
   botella era "este curso ya no tiene más días disponibles" (no un choque
   de docente), la reparación no podía ayudar ahí aunque el vecino causante
   sí tuviera margen para moverse. Corregido: ahora prueba con cualquier
   vecino del grafo de adyacencias (que ya solo contiene conflictos reales,
   de docente o de curso).

2. Cuando dos secciones del mismo grupo de simultaneidad (franja) declaran
   cargas semanales distintas (dato inconsistente en origen — viola
   RCP.03 punto 3 del modelo, que exige carga igual para todas las
   secciones abiertas de un grupo), ``construir_nodos_franja`` tomaba en
   silencio la mayor como demanda del nodo, sobre-asignando horas a la
   sección más liviana. Corregido: ahora se detecta y se reporta como
   problema en ``chequeo_factibilidad_necesaria`` (y como aviso en
   ``convertir_excel_fases.py``) en vez de "arreglarse" en silencio.

3. Un nombre en ``CargaCurricular.habilitados`` que no existe en
   ``instancia.docentes`` (p.ej. un typo en la hoja "Habilitaciones" del
   Excel) nunca se validaba para cargas REGULARES (a diferencia de las
   ofertas no regulares, que sí lo validan). ``asignar_docentes`` podía
   elegir igual ese nombre "fantasma": sin disponibilidad que consultar
   (RLE.06 sin efecto, tratado como siempre disponible), nunca verificado
   en jornada laboral (RLD.01-06 solo iteran ``instancia.docentes``), e
   invisible en las vistas/exportes por docente. Corregido: se valida en
   ``chequeo_factibilidad_necesaria`` (y se filtra con aviso en
   ``convertir_excel_fases.py``).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.nucleo.construccion import Nodo, _construir_adyacencias, _reparar_swap
from problem.horarios_escolares.nucleo.decoder import chequeo_factibilidad_necesaria
from problem.horarios_escolares.instancia import CargaCurricular, Curso, Docente, Instancia, OfertaNoRegular, Periodo


class TestReparoSwapPorConflictoDeCurso:
    def _instancia(self):
        periodos = [Periodo(orden=i, tipo="clase", nombre=f"B{i}", duracion_min=45) for i in (1, 2, 3)]
        # Ana NO está disponible en el bloque 3 -> su único candidato libre
        # para su 2° bloque queda atrapado detrás del de Beto en el bloque 1.
        ana = Docente("Ana", {("Lunes", 1): True, ("Lunes", 2): True})
        beto = Docente("Beto", {("Lunes", 1): True, ("Lunes", 2): True, ("Lunes", 3): True})
        curso = Curso("1A", "Primero A", max_bloques_dia={"Lunes": 3})
        return Instancia(
            dias=["Lunes"], periodos=periodos,
            docentes={"Ana": ana, "Beto": beto}, cursos={"1A": curso}, cargas=[],
        )

    def test_libera_bloque_moviendo_vecino_que_solo_comparte_curso(self):
        instancia = self._instancia()
        # Ana y Beto NO comparten docente (RLE.01 no aplica entre ellos) —
        # solo comparten el curso "1A" (RLE.02), por eso son vecinos en adj.
        nodo_ana = Nodo(id=0, tipo="regular", cursos=("1A",), docentes=("Ana",), demanda=2, etiqueta="Mat")
        nodo_ana.bloques_asignados = [("Lunes", 2)]
        nodo_beto = Nodo(id=1, tipo="regular", cursos=("1A",), docentes=("Beto",), demanda=1, etiqueta="Leng")
        nodo_beto.bloques_asignados = [("Lunes", 1)]  # bloquea el único candidato que le queda a Ana

        adj = _construir_adyacencias([nodo_ana, nodo_beto])
        assert adj == {0: {1}, 1: {0}}, "deben ser vecinos SOLO por compartir curso"

        nodos_por_id = {0: nodo_ana, 1: nodo_beto}
        ocupacion_curso_dia = {("1A", "Lunes"): 2}
        ocupacion_docente = {("Ana", "Lunes", 2): "Mat", ("Beto", "Lunes", 1): "Leng"}

        candidatos = _reparar_swap(instancia, nodo_ana, nodos_por_id, adj, ocupacion_curso_dia, ocupacion_docente)

        assert candidatos == [("Lunes", 1)], "debería liberar el bloque 1 para Ana"
        assert nodo_beto.bloques_asignados == [("Lunes", 3)], "Beto debería haberse movido al bloque 3 (libre para él)"


class TestValidacionCargaConsistenteEnFranja:
    def _instancia_con_grupo(self, cargas_a, cargas_b):
        periodos = [Periodo(orden=i, tipo="clase", nombre=f"B{i}", duracion_min=45) for i in (1, 2, 3)]
        docentes = {
            "Lucía": Docente("Lucía", {("Lunes", o): True for o in (1, 2, 3)}),
            "Daniel": Docente("Daniel", {("Lunes", o): True for o in (1, 2, 3)}),
        }
        cursos = {"1MA": Curso("1MA", "1° medio A", max_bloques_dia={"Lunes": 3})}
        ofertas = [
            OfertaNoRegular("1M-Opt", "1M-Opt", "Optativa", ("1MA",), "Artes", "Sección 1", "Lucía", cargas_a),
            OfertaNoRegular("1M-Opt", "1M-Opt", "Optativa", ("1MA",), "Música", "Sección 1", "Daniel", cargas_b),
        ]
        return Instancia(dias=["Lunes"], periodos=periodos, docentes=docentes, cursos=cursos, cargas=[],
                          ofertas_no_regulares=ofertas)

    def test_cargas_iguales_no_generan_problema(self):
        instancia = self._instancia_con_grupo(2, 2)
        chequeo = chequeo_factibilidad_necesaria(instancia)
        assert chequeo.ok, chequeo.problemas

    def test_cargas_distintas_en_el_mismo_grupo_se_detectan(self):
        instancia = self._instancia_con_grupo(2, 1)
        chequeo = chequeo_factibilidad_necesaria(instancia)
        assert not chequeo.ok
        assert any("cargas semanales distintas" in p for p in chequeo.problemas), chequeo.problemas


class TestValidacionHabilitadoInexistente:
    def _instancia(self, habilitados):
        periodos = [Periodo(orden=i, tipo="clase", nombre=f"B{i}", duracion_min=45) for i in (1, 2, 3)]
        docentes = {"Juan Pérez": Docente("Juan Pérez", {("Lunes", o): True for o in (1, 2, 3)})}
        cursos = {"1MA": Curso("1MA", "1° medio A", max_bloques_dia={"Lunes": 3})}
        cargas = [CargaCurricular("1MA", "Matemáticas", 2, habilitados)]
        return Instancia(dias=["Lunes"], periodos=periodos, docentes=docentes, cursos=cursos, cargas=cargas)

    def test_habilitado_existente_no_genera_problema(self):
        instancia = self._instancia(("Juan Pérez",))
        chequeo = chequeo_factibilidad_necesaria(instancia)
        assert chequeo.ok, chequeo.problemas

    def test_habilitado_inexistente_se_detecta(self):
        """P.ej. un typo en la hoja 'Habilitaciones' del Excel: 'Juan Peres'
        en vez de 'Juan Pérez' — antes del fix, pasaba sin ningún aviso."""
        instancia = self._instancia(("Juan Peres",))
        chequeo = chequeo_factibilidad_necesaria(instancia)
        assert not chequeo.ok
        assert any("no existe en Docentes" in p for p in chequeo.problemas), chequeo.problemas
