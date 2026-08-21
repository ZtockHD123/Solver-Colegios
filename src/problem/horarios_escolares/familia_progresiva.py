"""
Familia "HE" progresiva — acercándose de a poco a ``colegio_real.json``
=======================================================================
``familia_facil.py`` (he01..he05) deja fuera a propósito Optativas/
Electivas/Plan Diferenciado (RCP.03-05) y Jefatura (RLE.08 real) — su
docstring dice explícitamente que agregarlas "sería una instancia he06+
nueva". Este módulo es exactamente eso: 4 escalones (he06..he09) que van
sumando, uno a la vez, el tamaño y las restricciones que hacen pesada a
``colegio_real.json``, para que puedas medir el costo de cómputo en tu
máquina ANTES de lanzarte a correr la instancia real completa.

| Instancia | Cursos | Docentes | Cargas | Grupos simultaneidad | dim | Qué se agrega |
|---|---|---|---|---|---|---|
| he06 | 3 | 5  | 15 | 0  | 20  | Jefatura (Bloque 0, RLE.08 real) + jornada laboral (RLD.01/02/05/06) |
| he07 | 4 | 9  | 20 | 2  | 31  | + Optativas (RCP.03) + habilitación de franjas (RLE.07) |
| he08 | 6 | 17 | 32 | 5  | 54  | + Electivas (RCP.04) + Plan Diferenciado (RCP.05) + 3° medio |
| he09 | 8 | 30 | 88 | 13 | 131 | = tamaño y currícula EXACTOS de colegio_real, pero con disponibilidad HOLGADA |

Desde he06, todos los docentes con carga regular declaran
``jornada_contractual_min`` (RLD.01/02/05/06 se verifican de verdad, no
quedan sin dato) y los profesores jefe / especialistas de franja declaran
``horas_no_lectivas_semanales_min`` — mismo patrón que
``colegio_real.json`` (ver `nucleo/jornada_laboral.py` §RLD.02). Desde he07,
cada ``OfertaNoRegular`` trae ``habilitados`` (RLE.07). Sin esto, la familia
saltaba de "0 restricciones de jornada laboral ejercitadas" (he06-08)
directo a "las 30 completas" (he09) — un salto que no tenía sentido para
una familia pensada como rampa progresiva.

A diferencia de he01..he05, esta familia NO se agrega al diccionario
``FAMILIA`` de ``familia_facil.py`` ni la corre ``tests/test_familia_he.py``
(esa suite exige, entre otras cosas, 0 bloques sin ubicar SIEMPRE en 60
vectores aleatorios — un estándar pensado para instancias sin acoplamiento,
que dejaría de tener sentido en cuanto empiezan a competir Optativas y
Electivas por los mismos docentes/bloques). Igual quedan con margen
generoso (disponibilidad completa, topes por sobre la demanda real) para
que sean rápidas de decodificar; lo que sube es el TAMAÑO del problema
(dim, cantidad de nodos para Dsatur), no la dificultad de encontrarles una
solución factible.

he09 en particular NO se arma a mano: se clona ``colegio_real.json`` tal
cual (mismos 30 docentes, 8 cursos, 88 cargas, 31 ofertas no regulares en
13 grupos, jefatura completa) y solo se reemplaza la disponibilidad de cada
docente por "todos los días, todos los bloques de clase". Mismo dim=131,
mismo grafo de conflictos, misma cantidad de nodos que colorea Dsatur — así
que el tiempo por iteración que midas acá es una cota razonable (más bien
optimista) del costo real de ``colegio_real``, sin la reparación local
pesada que dispara la disponibilidad angosta de los datos reales (ver
``solverImplementacion.md`` §5.2 — Camilo Aguilera / Andrés Hernández).

Uso:
    cd src
    python -m problem.horarios_escolares.familia_progresiva
    # escribe he06.json .. he09.json en problem/horarios_escolares/Instances/

    # Para probar el costo de cómputo de cada escalón, sin tocar la BD:
    python -m problem.horarios_escolares.demo --instancia he06
    python -m problem.horarios_escolares.demo --instancia he07
    python -m problem.horarios_escolares.demo --instancia he08
    python -m problem.horarios_escolares.demo --instancia he09 --iter 300 --pop 40
"""

import os
from dataclasses import replace

from problem.horarios_escolares.familia_facil import DIR_INSTANCIAS, PATRON_7_BLOQUES, _disponibilidad, _ordenes_clase
from problem.horarios_escolares.instancia import CargaCurricular, Curso, Docente, Instancia, OfertaNoRegular, Periodo
from problem.horarios_escolares.io.io_instancias import cargar_instancia_json, guardar_instancia_json

DIAS_SEMANA_COMPLETA = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]


def _docentes(nombres, dias, oc, jornada_min=None, con_credito=(), credito_min=100):
    """Construye el dict de ``Docente`` con disponibilidad completa y,
    opcionalmente, jornada laboral (RLD.01/02/05/06) — sin esto, ninguna
    instancia de la familia ejercitaría esas 4 restricciones nunca. Los
    docentes en ``con_credito`` reciben horas no lectivas ya reconocidas
    contractualmente — igual patrón que ``colegio_real.json``: profesores
    jefes (crédito administrativo) o docentes de contrato liviano
    (Optativa/Electiva/Diferenciado, donde el resto del contrato es tiempo
    de preparación, no "vacío" — ver ``instancia.instancia_ejemplo()`` y
    ``jornada_laboral.py`` §RLD.02). Sin este crédito, RLD.02 se violaría
    SIEMPRE para esos docentes, sin que ningún vector lo evite."""
    docentes = {}
    for n in nombres:
        kwargs = {}
        if jornada_min is not None:
            kwargs["jornada_contractual_min"] = jornada_min
            if n in con_credito:
                kwargs["horas_no_lectivas_semanales_min"] = credito_min
        docentes[n] = Docente(n, _disponibilidad(dias, oc), **kwargs)
    return docentes


def _periodos_con_jefatura(patron_tipos, duracion_clase=45, duracion_recreo=20):
    """Igual que ``_periodos`` de ``familia_facil.py``, pero antepone un
    período tipo='jefatura' (Bloque 0, RLE.08 real, §2.6 de
    solverImplementacion.md) — mismo patrón que ``colegio_real.json`` — y
    corre la numeración del resto en +1."""
    periodos = [Periodo(orden=1, tipo="jefatura", nombre="Bloque 0", duracion_min=15)]
    n_clase = n_recreo = 0
    for orden, tipo in enumerate(patron_tipos, start=2):
        if tipo == "clase":
            n_clase += 1
            nombre, dur = f"Bloque {n_clase}", duracion_clase
        else:
            n_recreo += 1
            nombre, dur = f"Recreo {n_recreo}", duracion_recreo
        periodos.append(Periodo(orden=orden, tipo=tipo, nombre=nombre, duracion_min=dur))
    return periodos


# ---------------------------------------------------------------------------
# HE.06 — paso 1: + Jefatura (RLE.08 real), sobre una base tipo he04
# ---------------------------------------------------------------------------

def he06() -> Instancia:
    dias = DIAS_SEMANA_COMPLETA
    periodos = _periodos_con_jefatura(PATRON_7_BLOQUES)
    oc = _ordenes_clase(periodos)

    nombres = ["Juan Pérez", "María Soto", "Ana Rivas", "Pedro León", "Daniela Ruiz"]
    jefatura = {"1MA": "Juan Pérez", "1MB": "María Soto", "2MA": "Ana Rivas"}
    docentes = _docentes(nombres, dias, oc, jornada_min=1200, con_credito=jefatura.values())

    cursos = {
        cod: Curso(cod, nom, {d: 7 for d in dias}, {d: True for d in dias})
        for cod, nom in [("1MA", "1° medio A"), ("1MB", "1° medio B"), ("2MA", "2° medio A")]
    }

    cargas = []
    for curso in cursos:
        cargas.append(CargaCurricular(curso, "Matemáticas", 4, ("Juan Pérez",)))
        cargas.append(CargaCurricular(curso, "Lenguaje", 4, ("María Soto",)))
        cargas.append(CargaCurricular(curso, "Inglés", 3, ("Ana Rivas", "Pedro León")))
        cargas.append(CargaCurricular(curso, "Historia", 3, ("Pedro León", "Daniela Ruiz")))
        cargas.append(CargaCurricular(curso, "Ciencias", 3, ("Daniela Ruiz",)))

    return Instancia(
        dias, periodos, docentes, cursos, cargas,
        jefatura=jefatura,
        periodos_colacion_doc=tuple(oc),
        periodos_colacion_est=(6, 7),
    )


# ---------------------------------------------------------------------------
# HE.07 — paso 2: + Optativas (RCP.03), 1°/2° medio con 2 grupos simultáneos
# ---------------------------------------------------------------------------

def he07() -> Instancia:
    dias = DIAS_SEMANA_COMPLETA
    periodos = _periodos_con_jefatura(PATRON_7_BLOQUES)
    oc = _ordenes_clase(periodos)

    nombres_regulares = ["Juan Pérez", "María Soto", "Ana Rivas", "Pedro León", "Daniela Ruiz"]
    nombres_optativas = ["Lucía Tapia", "Montserrat Navia", "Daniel Ortiz", "Camila Ríos"]
    jefatura = {"1MA": "Juan Pérez", "1MB": "María Soto", "2MA": "Ana Rivas", "2MB": "Pedro León"}
    # Docentes regulares: jornada completa (jefes con crédito administrativo,
    # RLD.02). Docentes de Optativa: contrato liviano con el mismo patrón que
    # colegio_real.json — el resto del contrato no es "vacío", es tiempo no
    # lectivo de preparación (ver instancia.instancia_ejemplo() y
    # jornada_laboral.py).
    # 1800 min (30h) y no 1200 acá: con 4 cursos, Juan Pérez/María Soto
    # concentran hasta 795 min lectivos (Matemáticas/Lenguaje x4 cursos +
    # Jefatura) — con 1200 el techo de RLD.02 (65%=780) quedaba justo abajo.
    docentes = _docentes(nombres_regulares, dias, oc, jornada_min=1800, con_credito=jefatura.values())
    docentes.update(_docentes(nombres_optativas, dias, oc, jornada_min=600, con_credito=nombres_optativas, credito_min=200))

    cursos = {
        cod: Curso(cod, nom, {d: 7 for d in dias}, {d: True for d in dias})
        for cod, nom in [
            ("1MA", "1° medio A"), ("1MB", "1° medio B"),
            ("2MA", "2° medio A"), ("2MB", "2° medio B"),
        ]
    }

    cargas = []
    for curso in cursos:
        cargas.append(CargaCurricular(curso, "Matemáticas", 4, ("Juan Pérez",)))
        cargas.append(CargaCurricular(curso, "Lenguaje", 4, ("María Soto",)))
        cargas.append(CargaCurricular(curso, "Inglés", 3, ("Ana Rivas", "Pedro León")))
        cargas.append(CargaCurricular(curso, "Historia", 3, ("Pedro León", "Daniela Ruiz")))
        cargas.append(CargaCurricular(curso, "Ciencias", 3, ("Daniela Ruiz",)))

    # RCP.03 — Optativas por nivel: cada grupo bloquea sus 2 cursos-paralelo
    # a la vez, con 2 secciones para elegir dentro del mismo horario.
    # ``habilitados`` (RLE.07): cada docente es el único habilitado para su
    # propia sección — trivial acá (dato armado a mano), pero ejercita el
    # chequeo igual que el Excel real (ver decoder.chequeo_factibilidad_necesaria).
    ofertas = [
        OfertaNoRegular("1M-Opt", "1M-Opt", "Optativa", ("1MA", "1MB"),
                         "Optativa - Artes", "Sección 1", "Lucía Tapia", 2, habilitados=("Lucía Tapia",)),
        OfertaNoRegular("1M-Opt", "1M-Opt", "Optativa", ("1MA", "1MB"),
                         "Optativa - Música", "Sección 1", "Montserrat Navia", 2, habilitados=("Montserrat Navia",)),
        OfertaNoRegular("2M-Opt", "2M-Opt", "Optativa", ("2MA", "2MB"),
                         "Optativa - Teatro", "Sección 1", "Daniel Ortiz", 2, habilitados=("Daniel Ortiz",)),
        OfertaNoRegular("2M-Opt", "2M-Opt", "Optativa", ("2MA", "2MB"),
                         "Optativa - Deporte", "Sección 1", "Camila Ríos", 2, habilitados=("Camila Ríos",)),
    ]

    return Instancia(
        dias, periodos, docentes, cursos, cargas,
        jefatura=jefatura,
        ofertas_no_regulares=ofertas,
        periodos_colacion_doc=tuple(oc),
        periodos_colacion_est=(6, 7),
    )


# ---------------------------------------------------------------------------
# HE.08 — paso 3: + Electivas (RCP.04) + Plan Diferenciado (RCP.05) + 3° medio
# ---------------------------------------------------------------------------

def he08() -> Instancia:
    dias = DIAS_SEMANA_COMPLETA
    periodos = _periodos_con_jefatura(PATRON_7_BLOQUES)
    oc = _ordenes_clase(periodos)

    nombres_1_2_medio = ["Juan Pérez", "María Soto", "Ana Rivas", "Pedro León", "Daniela Ruiz"]
    nombres_optativas = ["Lucía Tapia", "Montserrat Navia", "Daniel Ortiz", "Camila Ríos"]
    nombres_3_medio = ["Camilo Vidal", "Constanza Rojas", "Ignacio Paredes", "Javiera Muñoz"]
    nombres_electiva_plandif = ["Rodrigo Salas", "Valentina Cruz", "Tomás Bravo", "Fernanda Luna"]

    jefatura = {
        "1MA": "Juan Pérez", "1MB": "María Soto",
        "2MA": "Ana Rivas", "2MB": "Pedro León",
        "3MA": "Camilo Vidal", "3MB": "Constanza Rojas",
    }
    # Jornada laboral (RLD.01/02/05/06): docentes de asignatura regular con
    # jornada completa (jefes con crédito administrativo); especialistas de
    # Optativa/Electiva/Diferenciado con contrato liviano y crédito de
    # preparación — mismo patrón que colegio_real.json (ver _docentes()).
    # 1800 min (30h), mismo motivo que he07: con 4 cursos de 1°/2° medio la
    # carga lectiva concentrada se acerca al techo de RLD.02 con 1200.
    docentes = _docentes(nombres_1_2_medio + nombres_3_medio, dias, oc, jornada_min=1800, con_credito=jefatura.values())
    docentes.update(_docentes(
        nombres_optativas + nombres_electiva_plandif, dias, oc,
        jornada_min=600, con_credito=nombres_optativas + nombres_electiva_plandif, credito_min=200,
    ))

    cursos = {
        cod: Curso(cod, nom, {d: 7 for d in dias}, {d: True for d in dias})
        for cod, nom in [
            ("1MA", "1° medio A"), ("1MB", "1° medio B"),
            ("2MA", "2° medio A"), ("2MB", "2° medio B"),
            ("3MA", "3° medio A"), ("3MB", "3° medio B"),
        ]
    }

    cargas = []
    for curso in ("1MA", "1MB", "2MA", "2MB"):
        cargas.append(CargaCurricular(curso, "Matemáticas", 4, ("Juan Pérez",)))
        cargas.append(CargaCurricular(curso, "Lenguaje", 4, ("María Soto",)))
        cargas.append(CargaCurricular(curso, "Inglés", 3, ("Ana Rivas", "Pedro León")))
        cargas.append(CargaCurricular(curso, "Historia", 3, ("Pedro León", "Daniela Ruiz")))
        cargas.append(CargaCurricular(curso, "Ciencias", 3, ("Daniela Ruiz",)))
    # 3° medio: currícula distinta (igual que en colegio_real, donde 3°/4°
    # medio dejan las asignaturas de ciencias por Filosofía/Física propias).
    for curso in ("3MA", "3MB"):
        cargas.append(CargaCurricular(curso, "Matemáticas", 4, ("Camilo Vidal",)))
        cargas.append(CargaCurricular(curso, "Lenguaje", 4, ("Constanza Rojas",)))
        cargas.append(CargaCurricular(curso, "Inglés", 3, ("Ana Rivas", "Pedro León")))
        cargas.append(CargaCurricular(curso, "Historia", 3, ("Ignacio Paredes",)))
        cargas.append(CargaCurricular(curso, "Filosofía", 2, ("Ignacio Paredes",)))
        cargas.append(CargaCurricular(curso, "Física", 2, ("Javiera Muñoz",)))

    ofertas = [
        # RCP.03 — Optativas (1°/2° medio), igual que he07.
        OfertaNoRegular("1M-Opt", "1M-Opt", "Optativa", ("1MA", "1MB"),
                         "Optativa - Artes", "Sección 1", "Lucía Tapia", 2, habilitados=("Lucía Tapia",)),
        OfertaNoRegular("1M-Opt", "1M-Opt", "Optativa", ("1MA", "1MB"),
                         "Optativa - Música", "Sección 1", "Montserrat Navia", 2, habilitados=("Montserrat Navia",)),
        OfertaNoRegular("2M-Opt", "2M-Opt", "Optativa", ("2MA", "2MB"),
                         "Optativa - Teatro", "Sección 1", "Daniel Ortiz", 2, habilitados=("Daniel Ortiz",)),
        OfertaNoRegular("2M-Opt", "2M-Opt", "Optativa", ("2MA", "2MB"),
                         "Optativa - Deporte", "Sección 1", "Camila Ríos", 2, habilitados=("Camila Ríos",)),
        # RCP.04 — Electivas (3° medio): 2 secciones, mismo grupo simultáneo.
        OfertaNoRegular("3M-Elect", "3M-Elect", "Electiva", ("3MA", "3MB"),
                         "Minor - Taller de Debate", "Sección 1", "Rodrigo Salas", 2, habilitados=("Rodrigo Salas",)),
        OfertaNoRegular("3M-Elect", "3M-Elect", "Electiva", ("3MA", "3MB"),
                         "Minor - Taller de Robótica", "Sección 1", "Valentina Cruz", 2, habilitados=("Valentina Cruz",)),
        # RCP.05 — Plan Diferenciado (3° medio): G1/G2 en grupos de
        # simultaneidad DISTINTOS a propósito (no se bloquean entre sí).
        OfertaNoRegular("3M-Dif", "3M-Dif-G1", "Plan diferenciado", ("3MA", "3MB"),
                         "Plan diferenciado G1 - Filosofía Aplicada", "Sección 1", "Tomás Bravo", 2, habilitados=("Tomás Bravo",)),
        OfertaNoRegular("3M-Dif", "3M-Dif-G2", "Plan diferenciado", ("3MA", "3MB"),
                         "Plan diferenciado G2 - Biología Avanzada", "Sección 1", "Fernanda Luna", 2, habilitados=("Fernanda Luna",)),
    ]

    return Instancia(
        dias, periodos, docentes, cursos, cargas,
        jefatura=jefatura,
        ofertas_no_regulares=ofertas,
        periodos_colacion_doc=tuple(oc),
        periodos_colacion_est=(6, 7),
    )


# ---------------------------------------------------------------------------
# HE.09 — techo: tamaño y currícula EXACTOS de colegio_real, disponibilidad
# holgada (clon de colegio_real.json con disponibilidad reemplazada).
# ---------------------------------------------------------------------------

def he09() -> Instancia:
    """Mismo ``colegio_real.json`` (8 cursos, 30 docentes, 88 cargas
    regulares, 31 ofertas no regulares en 13 grupos, jefatura completa,
    dim=131) pero con disponibilidad HOLGADA — todos los días, todos los
    bloques de clase — en vez de la disponibilidad real, deliberadamente
    angosta para varios docentes (ver solverImplementacion.md §5.2), que es
    la que dispara reparación local pesada en RLD.03.

    Mismo dim, mismo grafo de conflictos, misma cantidad de nodos para
    Dsatur que la instancia real — así que el tiempo por iteración que
    midas acá es representativo del costo real de ``colegio_real``, aunque
    la tasa de factibilidad va a ser mucho más alta (menos reparación).
    """
    ruta_real = os.path.join(DIR_INSTANCIAS, "colegio_real.json")
    if not os.path.exists(ruta_real):
        raise FileNotFoundError(
            f"No encontré {ruta_real}. he09 se arma clonando colegio_real.json; "
            f"corré antes 'python -m problem.horarios_escolares.convertir_excel_fases'."
        )
    real = cargar_instancia_json(ruta_real)
    ordenes_clase = [p.orden for p in real.periodos if p.tipo == "clase"]
    disponibilidad_holgada = {(d, o): True for d in real.dias for o in ordenes_clase}
    docentes_holgados = {
        nombre: replace(docente, disponibilidad=dict(disponibilidad_holgada))
        for nombre, docente in real.docentes.items()
    }
    return replace(real, docentes=docentes_holgados)


FAMILIA_PROGRESIVA = {
    "he06": (he06, "Paso 1/4: + Jefatura (RLE.08 real, Bloque 0). 3 cursos, 5 docentes."),
    "he07": (he07, "Paso 2/4: + Optativas (RCP.03). 4 cursos, 9 docentes, 2 grupos simultáneos."),
    "he08": (he08, "Paso 3/4: + Electivas (RCP.04) + Plan Diferenciado (RCP.05) + 3° medio. 6 cursos, 17 docentes, 5 grupos."),
    "he09": (he09, "Paso 4/4 (techo): tamaño y currícula EXACTOS de colegio_real (dim=131), disponibilidad holgada."),
}


def generar_familia_progresiva(directorio: str = DIR_INSTANCIAS) -> None:
    for nombre, (constructor, descripcion) in FAMILIA_PROGRESIVA.items():
        instancia = constructor()
        ruta = os.path.join(directorio, f"{nombre}.json")
        guardar_instancia_json(instancia, ruta, nombre=nombre, descripcion=descripcion)
        print(f"  {nombre}.json escrito ({descripcion})")


if __name__ == "__main__":
    generar_familia_progresiva()
