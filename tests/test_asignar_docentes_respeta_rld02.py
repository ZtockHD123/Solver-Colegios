"""
Test: ``asignar_docentes`` (Nivel 1) respeta RLD.02 al elegir docente
============================================================================
Caso real, 26-ago-2026: Camilo Aguilera (dedicación parcial,
``jornada_contractual_min=720``) ya tiene 6 bloques/semana comprometidos
en una franja fija ("Plan diferenciado G3 - Filosofía Política"). Es
habilitado, junto con Daisy Aguirre (jornada completa,
``jornada_contractual_min=1920``), para dictar Filosofía regular en los
8 cursos de Enseñanza Media. Antes de esta corrección, el balance de
carga de ``asignar_docentes`` (``carga_actual``) ponderaba solo CANTIDAD
DE BLOQUES — no sabía nada de la franja fija ni de la jornada contractual
de cada uno — así que Camilo podía terminar con más Filosofía regular de
la que su 65% de jornada permite (confirmado en una corrida real de
SBOA: 540 min lectivos contra un tope de 468 min, RLD.02 violada), aunque
el horario real del colegio lo distribuye bien (450 min, dentro del
tope).

Corrección: antes de elegir el mejor candidato para una carga regular, se
descartan los habilitados para quienes ESTA carga superaría
``psi_proporcion_lectiva × jornada_contractual_min`` (sumando lo que ya
tienen comprometido por franjas/``AsignacionFija`` + cargas regulares ya
asignadas) — salvo que eso deje la lista de candidatos vacía, en cuyo
caso se usa la lista completa (limitación real de dotación, no algo que
Nivel 1 pueda resolver solo)."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from problem.horarios_escolares.nucleo.construccion import asignar_docentes
from problem.horarios_escolares.instancia import (
    CargaCurricular, Curso, Docente, Instancia, OfertaNoRegular, Periodo,
)


def _periodos():
    return [
        Periodo(orden=1, tipo="clase", nombre="Bloque 1", duracion_min=45),
        Periodo(orden=2, tipo="clase", nombre="Bloque 2", duracion_min=45),
    ]


def _instancia_camilo_daisy(bloques_semanales_filosofia=2, con_franja_camilo=True):
    """1 curso, Filosofía regular habilitada para 2 docentes: uno de
    dedicación parcial (720 min, ya con 6 bloques/semana comprometidos en
    una franja fija) y uno de jornada completa (1920 min, sin nada más
    comprometido)."""
    docentes = {
        "Camilo Aguilera": Docente(
            "Camilo Aguilera", {("Lunes", 1): True, ("Lunes", 2): True},
            jornada_contractual_min=720,
        ),
        "Daisy Aguirre": Docente(
            "Daisy Aguirre", {("Lunes", 1): True, ("Lunes", 2): True},
            jornada_contractual_min=1920,
        ),
    }
    curso = Curso("1MA", "1° medio A", max_bloques_dia={"Lunes": 2})
    cargas = [
        CargaCurricular("1MA", "Filosofía", bloques_semanales_filosofia,
                         ("Camilo Aguilera", "Daisy Aguirre")),
    ]
    ofertas = ()
    if con_franja_camilo:
        # 6 bloques/semana ya fijos para Camilo — 270 min, el mismo orden
        # de magnitud que el caso real (Plan diferenciado G3 - Filosofía
        # Política).
        ofertas = (
            OfertaNoRegular(
                agrupamiento="3M-4M", grupo_simultaneidad="3M-4M-G3",
                modalidad="Plan diferenciado", cursos=("3MA", "3MB", "4MA", "4MB"),
                asignatura="Plan diferenciado G3 - Filosofía Política",
                seccion="1", docente="Camilo Aguilera", bloques_semanales=6,
            ),
        )
    return Instancia(
        dias=["Lunes"], periodos=_periodos(), docentes=docentes,
        cursos={"1MA": curso}, cargas=cargas, ofertas_no_regulares=ofertas,
    )


class TestPreFiltroRLD02EnNivel1:
    def test_descarta_al_docente_que_esta_carga_haria_exceder_su_65_por_ciento(self):
        """Camilo ya tiene 6 bloques (270 min) comprometidos por su franja
        fija. Su tope RLD.02 es 65% de 720 = 468 min. Agregarle esta carga
        de Filosofía (2 bloques = 90 min) daría 360 min — todavía dentro
        del tope (para dejar el caso simple); usamos 5 bloques (225 min)
        para que 270+225=495 > 468 y quede excluido, sin importar cuánto
        lo favorezca el vector de prioridades."""
        instancia = _instancia_camilo_daisy(bloques_semanales_filosofia=5, con_franja_camilo=True)
        # Prioridad MUY favorable a Camilo — sin el filtro, ganaría igual.
        prioridad = {"Camilo Aguilera": 1.0, "Daisy Aguirre": 0.0}
        nodos = asignar_docentes(instancia, prioridad)
        nodo_filosofia = next(n for n in nodos if n.etiqueta == "Filosofía")
        assert nodo_filosofia.docentes == ("Daisy Aguirre",), (
            "Camilo debía quedar excluido: 270 (franja) + 5*45 (esta carga) = 495 min > "
            "468 min (65% de sus 720 min contractuales)"
        )

    def test_sin_franja_previa_camilo_si_puede_tomarla(self):
        """Mismo escenario, pero SIN la franja fija: 5*45=225 min <= 468 —
        Camilo cabe perfecto, y con prioridad favorable se lo asignan
        (confirma que el filtro no descarta de más)."""
        instancia = _instancia_camilo_daisy(bloques_semanales_filosofia=5, con_franja_camilo=False)
        prioridad = {"Camilo Aguilera": 1.0, "Daisy Aguirre": 0.0}
        nodos = asignar_docentes(instancia, prioridad)
        nodo_filosofia = next(n for n in nodos if n.etiqueta == "Filosofía")
        assert nodo_filosofia.docentes == ("Camilo Aguilera",)

    def test_si_ningun_candidato_cabe_se_usa_la_lista_completa(self):
        """Si NINGÚN habilitado cabe dentro de su 65% (limitación real de
        dotación docente, no un bug), Nivel 1 igual asigna a alguien —
        no debe quedar el nodo sin docente por aplicar el filtro a rajatabla."""
        docentes = {
            "Camilo Aguilera": Docente(
                "Camilo Aguilera", {("Lunes", 1): True, ("Lunes", 2): True},
                jornada_contractual_min=10,  # jornada absurdamente chica a propósito
            ),
        }
        curso = Curso("1MA", "1° medio A", max_bloques_dia={"Lunes": 2})
        cargas = [CargaCurricular("1MA", "Filosofía", 2, ("Camilo Aguilera",))]
        instancia = Instancia(
            dias=["Lunes"], periodos=_periodos(), docentes=docentes,
            cursos={"1MA": curso}, cargas=cargas,
        )
        nodos = asignar_docentes(instancia, {"Camilo Aguilera": 0.5})
        assert nodos[0].docentes == ("Camilo Aguilera",)

    def test_sin_jornada_contractual_definida_no_se_filtra(self):
        """Un docente sin ``jornada_contractual_min`` (dato ausente) no
        debe excluirse — no hay contra qué comparar."""
        docentes = {
            "Sin Dato": Docente("Sin Dato", {("Lunes", 1): True, ("Lunes", 2): True}),
        }
        curso = Curso("1MA", "1° medio A", max_bloques_dia={"Lunes": 2})
        cargas = [CargaCurricular("1MA", "Filosofía", 2, ("Sin Dato",))]
        instancia = Instancia(
            dias=["Lunes"], periodos=_periodos(), docentes=docentes,
            cursos={"1MA": curso}, cargas=cargas,
        )
        nodos = asignar_docentes(instancia, {"Sin Dato": 0.5})
        assert nodos[0].docentes == ("Sin Dato",)
