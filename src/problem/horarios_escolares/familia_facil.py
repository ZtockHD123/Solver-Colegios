"""
Familia "HE" (Horarios Escolares) — instancias fáciles de referencia
=======================================================================
Igual que las familias clásicas de SCP/KP (ej. scp41..scp49: mismo tipo de
problema, tamaño creciente), esta familia define varias instancias del
dominio ``H_E`` que TOCAN las restricciones "duras" básicas
(RLE, RCP.01, RJE, RLD.03/04) construidas deliberadamente con margen
generoso — disponibilidad amplia, topes diarios por sobre la demanda real,
sin dos docentes compitiendo fuerte por el mismo bloque — para que la
construcción (matching + Dsatur, ``construccion.py``) encuentre una
solución 100% factible prácticamente para cualquier vector de prioridades,
sin necesitar la reparación local. Son el análogo de las instancias
"pequeñas y poco acopladas" de las que habla Documentacion_Proyecto.md (Parte III)
§6.11: fáciles no porque sean chicas, sino porque el acoplamiento entre
decisiones es bajo.

No incluyen Optativas/Electivas/Plan Diferenciado (RCP.03-05) ni jefatura
(RLE.08) — el decodificador SÍ las soporta (ver ``colegio_real.json`` para
un ejemplo real con las tres modalidades), simplemente esta familia
sintética no las ejercita; para eso ver ``familia_progresiva.py``
(he06..he09), que sube tamaño y restricciones de a un escalón hasta
igualar el tamaño de ``colegio_real.json``.

Uso:
    python -m problem.horarios_escolares.familia_facil
    # escribe he01.json .. he05.json en problem/horarios_escolares/Instances/
"""

import os

from problem.horarios_escolares.instancia import CargaCurricular, Curso, Docente, Instancia, Periodo
from problem.horarios_escolares.io.io_instancias import guardar_instancia_json

DIR_INSTANCIAS = os.path.join(os.path.dirname(__file__), "Instances")


def _periodos(patron_tipos, duracion_clase=45, duracion_recreo=20):
    periodos = []
    for i, tipo in enumerate(patron_tipos, start=1):
        dur = duracion_clase if tipo == "clase" else duracion_recreo
        nombre = f"Bloque {i}" if tipo == "clase" else f"Recreo {i}"
        periodos.append(Periodo(orden=i, tipo=tipo, nombre=nombre, duracion_min=dur))
    return periodos


def _ordenes_clase(periodos):
    return [p.orden for p in periodos if p.tipo == "clase"]


def _disponibilidad(dias, ordenes_clase, excluir=None):
    """Disponibilidad completa salvo las (dia, orden) listadas en ``excluir``."""
    excluir = excluir or set()
    return {
        (dia, o): True
        for dia in dias
        for o in ordenes_clase
        if (dia, o) not in excluir
    }


# Patrón estándar: 7 bloques de clase por día con 2 recreos intermedios
# (idéntico al "Colegio Ejemplo" de instancia.py, reutilizado en toda la familia).
PATRON_7_BLOQUES = ["clase", "clase", "recreo", "clase", "clase", "clase", "recreo", "clase", "clase"]


# ---------------------------------------------------------------------------
# HE.01 — núcleo mínimo (1 curso, 2 docentes, 2 asignaturas, 3 días)
# ---------------------------------------------------------------------------

def he01() -> Instancia:
    dias = ["Lunes", "Martes", "Miércoles"]
    periodos = _periodos(PATRON_7_BLOQUES)
    oc = _ordenes_clase(periodos)

    docentes = {
        "Juan Pérez": Docente("Juan Pérez", _disponibilidad(dias, oc)),
        "María Soto": Docente("María Soto", _disponibilidad(dias, oc)),
    }
    cursos = {
        "1MA": Curso("1MA", "1° medio A",
                     max_bloques_dia={d: 7 for d in dias},
                     requiere_colacion_est={d: True for d in dias}),
    }
    cargas = [
        CargaCurricular("1MA", "Matemáticas", 4, ("Juan Pérez",)),
        CargaCurricular("1MA", "Lenguaje", 4, ("María Soto",)),
    ]
    return Instancia(dias, periodos, docentes, cursos, cargas,
                      periodos_colacion_doc=tuple(oc), periodos_colacion_est=(4, 5))


# ---------------------------------------------------------------------------
# HE.02 — 2 cursos, disponibilidad parcial de un docente, elegibilidad múltiple
# ---------------------------------------------------------------------------

def he02() -> Instancia:
    dias = ["Lunes", "Martes", "Miércoles"]
    periodos = _periodos(PATRON_7_BLOQUES)
    oc = _ordenes_clase(periodos)

    # Ana solo indisponible el miércoles por la tarde (2 bloques) — margen
    # amplio: sus 3 asignaturas semanales caben sobradamente en lo que queda.
    excluir_ana = {("Miércoles", 8), ("Miércoles", 9)}

    docentes = {
        "Juan Pérez": Docente("Juan Pérez", _disponibilidad(dias, oc)),
        "María Soto": Docente("María Soto", _disponibilidad(dias, oc)),
        "Ana Rivas": Docente("Ana Rivas", _disponibilidad(dias, oc, excluir_ana)),
        "Pedro León": Docente("Pedro León", _disponibilidad(dias, oc)),
    }
    cursos = {
        "1MA": Curso("1MA", "1° medio A", {d: 7 for d in dias}, {d: True for d in dias}),
        "1MB": Curso("1MB", "1° medio B", {d: 7 for d in dias}, {d: True for d in dias}),
    }
    cargas = [
        CargaCurricular("1MA", "Matemáticas", 3, ("Juan Pérez",)),
        CargaCurricular("1MB", "Matemáticas", 3, ("Juan Pérez",)),
        CargaCurricular("1MA", "Lenguaje", 3, ("María Soto",)),
        CargaCurricular("1MB", "Lenguaje", 3, ("María Soto",)),
        # Inglés: dos docentes habilitados (RLE.07/11 con más de una opción real).
        CargaCurricular("1MA", "Inglés", 3, ("Ana Rivas", "Pedro León")),
        CargaCurricular("1MB", "Inglés", 3, ("Ana Rivas", "Pedro León")),
    ]
    return Instancia(dias, periodos, docentes, cursos, cargas,
                      periodos_colacion_doc=tuple(oc), periodos_colacion_est=(4, 5))


# ---------------------------------------------------------------------------
# HE.03 — semana completa (5 días), colación docente casi garantizada
# ---------------------------------------------------------------------------

def he03() -> Instancia:
    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]
    periodos = _periodos(PATRON_7_BLOQUES)
    oc = _ordenes_clase(periodos)

    docentes = {
        "Juan Pérez": Docente("Juan Pérez", _disponibilidad(dias, oc)),
        "María Soto": Docente("María Soto", _disponibilidad(dias, oc)),
        "Ana Rivas": Docente("Ana Rivas", _disponibilidad(dias, oc)),
    }
    cursos = {
        "1MA": Curso("1MA", "1° medio A", {d: 7 for d in dias}, {d: True for d in dias}),
        "1MB": Curso("1MB", "1° medio B", {d: 7 for d in dias}, {d: True for d in dias}),
    }
    cargas = [
        # Juan dicta Matemáticas en ambos cursos: buena parte de la semana
        # ocupada con margen holgado -> alguna ventana continua ≥300 min
        # (7 bloques x 45min + 2 recreos ≈ 355 min) casi cualquier día que
        # se le junten varios bloques seguidos, ejercitando RLD.03 sin forzarlo.
        CargaCurricular("1MA", "Matemáticas", 5, ("Juan Pérez",)),
        CargaCurricular("1MB", "Matemáticas", 5, ("Juan Pérez",)),
        CargaCurricular("1MA", "Lenguaje", 4, ("María Soto",)),
        CargaCurricular("1MB", "Lenguaje", 4, ("María Soto",)),
        CargaCurricular("1MA", "Inglés", 3, ("Ana Rivas",)),
        CargaCurricular("1MB", "Inglés", 3, ("Ana Rivas",)),
    ]
    return Instancia(dias, periodos, docentes, cursos, cargas,
                      periodos_colacion_doc=tuple(oc), periodos_colacion_est=(4, 5))


# ---------------------------------------------------------------------------
# HE.04 — 3 cursos, 5 docentes, 6 asignaturas
# ---------------------------------------------------------------------------

def he04() -> Instancia:
    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]
    periodos = _periodos(PATRON_7_BLOQUES)
    oc = _ordenes_clase(periodos)

    docentes = {
        "Juan Pérez": Docente("Juan Pérez", _disponibilidad(dias, oc)),
        "María Soto": Docente("María Soto", _disponibilidad(dias, oc)),
        "Ana Rivas": Docente("Ana Rivas", _disponibilidad(dias, oc)),
        "Pedro León": Docente("Pedro León", _disponibilidad(dias, oc)),
        "Daniela Ruiz": Docente("Daniela Ruiz", _disponibilidad(dias, oc)),
    }
    cursos = {
        "1MA": Curso("1MA", "1° medio A", {d: 7 for d in dias}, {d: True for d in dias}),
        "1MB": Curso("1MB", "1° medio B", {d: 7 for d in dias}, {d: True for d in dias}),
        "2MA": Curso("2MA", "2° medio A", {d: 7 for d in dias}, {d: True for d in dias}),
    }
    cargas = []
    for curso in cursos:
        cargas.append(CargaCurricular(curso, "Matemáticas", 3, ("Juan Pérez",)))
        cargas.append(CargaCurricular(curso, "Lenguaje", 3, ("María Soto",)))
        cargas.append(CargaCurricular(curso, "Inglés", 2, ("Ana Rivas", "Pedro León")))
        cargas.append(CargaCurricular(curso, "Historia", 2, ("Pedro León", "Daniela Ruiz")))
        cargas.append(CargaCurricular(curso, "Ciencias", 2, ("Daniela Ruiz",)))
    return Instancia(dias, periodos, docentes, cursos, cargas,
                      periodos_colacion_doc=tuple(oc), periodos_colacion_est=(4, 5))


# ---------------------------------------------------------------------------
# HE.05 — techo de la familia: 4 cursos, 6 docentes, 5 días
# ---------------------------------------------------------------------------

def he05() -> Instancia:
    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]
    periodos = _periodos(PATRON_7_BLOQUES)
    oc = _ordenes_clase(periodos)

    nombres_docentes = [
        "Juan Pérez", "María Soto", "Ana Rivas", "Pedro León", "Daniela Ruiz", "Camilo Vidal",
    ]
    docentes = {n: Docente(n, _disponibilidad(dias, oc)) for n in nombres_docentes}

    cursos = {
        cod: Curso(cod, nom, {d: 7 for d in dias}, {d: True for d in dias})
        for cod, nom in [
            ("1MA", "1° medio A"), ("1MB", "1° medio B"),
            ("2MA", "2° medio A"), ("2MB", "2° medio B"),
        ]
    }
    cargas = []
    for curso in cursos:
        cargas.append(CargaCurricular(curso, "Matemáticas", 3, ("Juan Pérez", "Camilo Vidal")))
        cargas.append(CargaCurricular(curso, "Lenguaje", 3, ("María Soto",)))
        cargas.append(CargaCurricular(curso, "Inglés", 2, ("Ana Rivas", "Pedro León")))
        cargas.append(CargaCurricular(curso, "Historia", 2, ("Pedro León", "Daniela Ruiz")))
        cargas.append(CargaCurricular(curso, "Ciencias", 2, ("Daniela Ruiz", "Camilo Vidal")))
    return Instancia(dias, periodos, docentes, cursos, cargas,
                      periodos_colacion_doc=tuple(oc), periodos_colacion_est=(4, 5))


FAMILIA = {
    "he01": (he01, "Núcleo mínimo: 1 curso, 2 docentes, 2 asignaturas, 3 días."),
    "he02": (he02, "2 cursos, disponibilidad parcial de un docente, una asignatura con 2 docentes elegibles."),
    "he03": (he03, "Semana completa (5 días); carga pensada para ejercitar colación docente (RLD.03) sin forzarla."),
    "he04": (he04, "3 cursos, 5 docentes, 6 asignaturas por curso — tamaño medio, mismo margen holgado."),
    "he05": (he05, "Techo de la familia: 4 cursos, 6 docentes, 5 asignaturas por curso."),
}


def generar_familia(directorio: str = DIR_INSTANCIAS) -> None:
    for nombre, (constructor, descripcion) in FAMILIA.items():
        instancia = constructor()
        ruta = os.path.join(directorio, f"{nombre}.json")
        guardar_instancia_json(instancia, ruta, nombre=nombre, descripcion=descripcion)
        print(f"  {nombre}.json escrito ({descripcion})")


if __name__ == "__main__":
    generar_familia()
