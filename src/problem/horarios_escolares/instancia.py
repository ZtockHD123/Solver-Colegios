"""
Instancia del problema de horarios escolares
=============================================
Conjuntos y parámetros de entrada (ver Documentacion_Proyecto.md (Parte II) §5.1-5.2), reducidos al
subconjunto que necesita la construcción de Nivel 1 + Nivel 2 + Nivel 2.5
(Grupo A + Grupo B, según Documentacion_Proyecto.md (Parte III) §3.2-3.4).

``instancia_ejemplo()`` construye el "Colegio Ejemplo" — el mismo colegio
chico usado en el artefacto "Restricciones, paso a paso" (Juan Pérez,
María Soto, 1°A, 1°B) — para poder probar el decodificador de punta a punta
sin depender todavía de la carga de datos reales (eso es el siguiente paso).
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class Periodo:
    """Un bloque horario del día (compartido por todos los días — simplificación)."""

    orden: int
    tipo: str  # "clase" | "recreo"
    nombre: str
    duracion_min: int


@dataclass
class Docente:
    """Un docente, su disponibilidad declarada (RLE.06) y su jornada
    contractual (RLD.01/02/05/06)."""

    nombre: str
    # (dia, orden_periodo) -> disponible. Ausente del dict == no disponible.
    disponibilidad: Dict[Tuple[str, int], bool] = field(default_factory=dict)
    # Minutos contractuales semanales (J^Contr_d). None = sin dato -> las
    # restricciones RLD.01/02/05/06 no se verifican para este docente
    # (mismo criterio que el resto del modelo: no inventar datos).
    jornada_contractual_min: int = None
    # n_{d,s,p} agregado semanal (RLD.02/06): minutos no lectivos YA
    # asignados al docente por rol administrativo (Profesor Jefe, Jefe de
    # Departamento, etc. — "Horas equivalentes" en el dato de origen). El
    # modelo original deja n como variable de decisión del solver (dónde
    # ubicarlo); acá se usa como agregado semanal fijo (no se decide UBICAR
    # bloques de "no lectivo" en la grilla, solo se cuenta su duración total
    # para J_FxDoc) — ver jornada_laboral.py para el porqué de esta
    # simplificación. None = sin dato -> se asume 0 (ningún cambio de
    # comportamiento para instancias/datos que no lo declaran).
    horas_no_lectivas_semanales_min: int = None

    def disponible(self, dia: str, orden_periodo: int) -> bool:
        return self.disponibilidad.get((dia, orden_periodo), False)


@dataclass
class Curso:
    """Un curso-paralelo (RJE.01: tope diario de bloques de clase)."""

    codigo: str
    nombre: str
    max_bloques_dia: Dict[str, int] = field(default_factory=dict)
    requiere_colacion_est: Dict[str, bool] = field(default_factory=dict)


ASIGNATURA_ORIENTACION = "Orientación"  # RLE.08: solo la dicta el profesor jefe del curso


@dataclass(frozen=True)
class CargaCurricular:
    """
    Un "nodo" de Nivel 1/2: una asignatura regular que un curso-paralelo debe
    recibir ``bloques_semanales`` veces, dictada por uno de los ``habilitados``
    (RLE.07). Si ``asignatura == ASIGNATURA_ORIENTACION``, el candidato queda
    forzado al profesor jefe del curso (``Instancia.jefatura``) — RLE.08.
    """

    curso: str  # Curso.codigo
    asignatura: str
    bloques_semanales: int
    habilitados: Tuple[str, ...]  # nombres de Docente elegibles


@dataclass(frozen=True)
class OfertaNoRegular:
    """
    Una "sección" de Optativa/Electiva/Plan Diferenciado (RCP.03/04/05):
    una oferta concreta, con su propio docente y carga semanal, que ocurre
    en la MISMA franja horaria que todas las demás ofertas de su mismo
    ``grupo_simultaneidad`` — y que, al activarse, bloquea simultáneamente
    a todos los ``cursos`` participantes del agrupamiento.

    ``grupo_simultaneidad`` agrupa las ofertas que deben coincidir en el
    tiempo (ej. todas las Optativas de un nivel; o, dentro de un Plan
    Diferenciado con varios "paquetes" G1/G2/G3, cada paquete es su propio
    grupo — no tienen por qué coincidir entre sí).
    """

    agrupamiento: str                 # código original (ej. "1MA", "3M-4M")
    grupo_simultaneidad: str          # clave de simultaneidad real (ver arriba)
    modalidad: str                    # "Optativa" | "Electiva" | "Plan diferenciado"
    cursos: Tuple[str, ...]           # cursos-paralelo que bloquea (participantes)
    asignatura: str
    seccion: str
    docente: str
    bloques_semanales: int
    # RLE.07 (elegibilidad) sobre esta oferta: nombres de docentes habilitados
    # para (asignatura, nivel) de TODOS los cursos participantes — igual que
    # ``CargaCurricular.habilitados`` para regulares, pero acá ``docente`` ya
    # viene fijo desde el dato de origen (no es una decisión del solver), así
    # que esto es solo para VALIDAR esa elección, no para que el solver elija.
    # Vacío == sin dato de habilitación disponible (no se valida, no se inventa).
    habilitados: Tuple[str, ...] = ()


@dataclass(frozen=True)
class AsignacionFija:
    """Asignación EXÓGENA y FIJA — decisión de equipo/profesor guía,
    23-ago-2026, sobre las ofertas "Minor": a diferencia de una
    Optativa/Electiva/Plan Diferenciado normal (``OfertaNoRegular``, que el
    solver decide en qué bloque va), esta llega con día/bloque/docente ya
    decididos desde "la solución inicial" (hoja "Horario actual —
    Enseñanza Media" del Excel, la referencia real de cómo el colegio
    dicta esto hoy).

    Por qué no simplemente excluirla del modelo (como se hizo antes,
    ver ``sugerencias_y_cambios.md`` §1.5): excluirla le quita al curso
    horas curriculares reales ("no se cumplen las horas mínimas" — nota
    textual del profesor guía). Fijarla en cambio preserva esas horas
    (cuentan para la carga del curso y la jornada del docente) sin que el
    solver tenga que decidir nada — igual que "Jefatura" (Bloque 0,
    ``construccion._asignaciones_jefatura``), pero con día/bloque
    específicos en vez de "todos los días"."""

    cursos: Tuple[str, ...]   # cursos-paralelo que ocupa (ej. ("1MA", "1MB"))
    dia: str
    orden: int
    asignatura: str
    docente: str


@dataclass
class Instancia:
    dias: List[str]
    periodos: List[Periodo]
    docentes: Dict[str, Docente]
    cursos: Dict[str, Curso]
    cargas: List[CargaCurricular]

    # Parámetros normativos (RLD.03/04)
    theta_colacion_doc_min: int = 300      # Θ — ventana continua que obliga colación
    duracion_colacion_doc_min: int = 45
    periodos_colacion_doc: Tuple[int, ...] = ()   # P^Col-Doc (subconjunto de clase)
    periodos_colacion_est: Tuple[int, ...] = ()   # P^Col-Est (subconjunto de clase)

    # RLE.08 — curso (código) -> nombre del docente Profesor(a) Jefe(a)
    jefatura: Dict[str, str] = field(default_factory=dict)

    # RCP.03/04/05 — Optativas/Electivas/Plan Diferenciado
    ofertas_no_regulares: List[OfertaNoRegular] = field(default_factory=list)

    # Asignaciones exógenas y fijas (ej. "Minor" — decisión de equipo,
    # 23-ago-2026, ver AsignacionFija). No consumen dimensión del vector
    # de prioridades ni pasan por Dsatur — se inyectan directo, igual que
    # Jefatura, pero solo en su (día, bloque) específico.
    asignaciones_fijas: Tuple[AsignacionFija, ...] = ()

    # RLD.01/02/05/06 — normativa laboral docente (valores por defecto = los
    # topes que usa Documentacion_Proyecto.md (Parte II); se pueden ajustar por instancia si hiciera falta)
    jornada_max_legal_min: int = 2640          # RLD.01: tope contractual absoluto (44h)
    psi_proporcion_lectiva: float = 0.65       # RLD.02: proporción lectiva máxima sobre la jornada
    max_permanencia_diaria_min: int = 600      # RLD.05: tope diario de permanencia laboral
    recreo_min_por_hora_pedagogica: float = 4  # RLD.06: 𝓇 — minutos de recreo exigidos por hora pedagógica
    minutos_hora_pedagogica: int = 45          # 𝓉 — para expresar RLD.06 en minutos reales

    # RPE.02 — preferencia por ubicar en la mañana asignaturas de mayor carga cognitiva
    asignaturas_alta_carga: Tuple[str, ...] = ()
    periodos_manana: Tuple[int, ...] = ()

    # RPE.03 — distribución semanal mínima por asignatura (evitar concentración).
    # Calibrado contra la parrilla real del colegio: de sus 48 asignaturas de 2
    # bloques, 44 van como bloque doble en UN día, y de las 20 de 4 bloques, 19
    # van 2+2 en DOS días. Exigir más días que eso castigaba 63 de sus 88
    # asignaturas y peleaba de frente con RPE.04.
    dias_min_por_bloques: Dict[int, int] = field(default_factory=lambda: {2: 1, 3: 2, 4: 2, 5: 3})

    # RPE.04 — continuidad preferida por asignatura (bloques consecutivos).
    # min_run_preferido debe ser >= 2 para que la preferencia exista: con 1, la
    # condición ``largo < min_run`` es imposible (toda corrida mide al menos 1) y
    # RPE.04 solo penaliza corridas demasiado LARGAS, nunca la fragmentación.
    min_run_preferido: int = 2
    max_run_preferido: int = 2

    # RPE.05 — bloques no lectivos docentes de duración mínima preferida
    no_lectivo_min_preferido: int = 90

    # Regla de bloques dobles (regla del colegio, acordada con el profesor
    # guía el 24-sep-2026 — adaptaciones_al_modelo.md A-17). Una carga de n
    # bloques de una asignatura de ``asignaturas_en_pares`` se construye como
    # floor(n/2) dobles + (n mod 2) bloque suelto, cada unidad en un día
    # distinto; un doble ocupa dos períodos de clase ADYACENTES sin recreo ni
    # colación entre medio (``pares_consecutivos``). Las de
    # ``asignaturas_comodin_pares`` también van en pares, pero pueden partirse
    # en dos sueltos sin la penalización fuerte cuando no queda otra: de Lunes
    # a Jueves cada curso tiene 9 bloques (impar), así que necesita al menos 1
    # suelto por día, y con todo en pares solo tendría 2 por semana.
    # ``franjas_en_pares`` aplica lo mismo a Optativa / Plan diferenciado.
    # Vacío / False = comportamiento anterior (bloque a bloque).
    asignaturas_en_pares: Tuple[str, ...] = ()
    asignaturas_comodin_pares: Tuple[str, ...] = ()
    franjas_en_pares: bool = False

    # ---- Helpers de dominio (evitan recalcular en cada llamada) ----

    def periodos_clase(self) -> List[Periodo]:
        return [p for p in self.periodos if p.tipo == "clase"]

    def periodos_recreo(self) -> List[Periodo]:
        return [p for p in self.periodos if p.tipo == "recreo"]

    def periodos_jefatura(self) -> List[Periodo]:
        """RLE.08 sobre el equivalente real de 'Orientación': el/los
        período(s) reservados exclusivamente para que el profesor jefe
        dicte 'Jefatura' con su curso (ej. Bloque 0). NO son tipo='clase'
        a propósito: ningún otro docente/asignatura puede ubicarse ahí
        (quedan fuera de periodos_clase()/bloques_clase())."""
        return [p for p in self.periodos if p.tipo == "jefatura"]

    def bloques_clase(self) -> List[Tuple[str, int]]:
        """Todos los pares (dia, orden_periodo) donde SÍ se puede dictar clase."""
        return [(d, p.orden) for d in self.dias for p in self.periodos_clase()]

    def pares_consecutivos(self) -> List[Tuple[int, int]]:
        """Pares (orden_a, orden_b) de períodos de clase inmediatamente
        seguidos — un recreo o jefatura entre medio los corta. La colación no
        es un período propio (vive en un bloque de clase libre), así que un
        doble que la "cruzara" es imposible por construcción: si Bloque 7 es
        colación, Bloque 6 y Bloque 8 no son adyacentes."""
        ordenes = sorted(self.periodos, key=lambda p: p.orden)
        return [
            (a.orden, b.orden) for a, b in zip(ordenes, ordenes[1:])
            if a.tipo == "clase" and b.tipo == "clase"
        ]

    def periodo_por_orden(self, orden: int) -> Periodo:
        for p in self.periodos:
            if p.orden == orden:
                return p
        raise KeyError(f"No existe período con orden={orden}")

    def es_intermedio(self, dia: str, orden_recreo: int, activos: Dict[Tuple[str, int], bool], docente: str) -> bool:
        """RLD.04: un recreo es 'intermedio' si el docente está activo antes Y después."""
        ordenes = [p.orden for p in self.periodos]
        idx = ordenes.index(orden_recreo)
        antes = ordenes[idx - 1] if idx > 0 else None
        despues = ordenes[idx + 1] if idx < len(ordenes) - 1 else None
        if antes is None or despues is None:
            return False
        return activos.get((dia, antes), False) and activos.get((dia, despues), False)


def instancia_ejemplo() -> Instancia:
    """
    "Colegio Ejemplo": 3 días, 7 bloques de clase por día (45 min) con dos
    recreos, 2 cursos-paralelo — con TODAS las familias de restricciones
    representadas al menos una vez (incluida jefatura, jornada laboral, y
    las 3 modalidades no regulares), a propósito para poder auditarla de
    punta a punta.
    """
    dias = ["Lunes", "Martes", "Miércoles"]

    periodos: List[Periodo] = []
    orden = 1
    # 8 bloques de 45 min con recreo tras el 2° y el 5°
    plan = ["clase", "clase", "recreo", "clase", "clase", "clase", "recreo", "clase", "clase"]
    for tipo in plan:
        nombre = f"Bloque {orden}" if tipo == "clase" else f"Recreo {orden}"
        dur = 45 if tipo == "clase" else 20
        periodos.append(Periodo(orden=orden, tipo=tipo, nombre=nombre, duracion_min=dur))
        orden += 1

    ordenes_clase = [p.orden for p in periodos if p.tipo == "clase"]

    def disponibilidad_completa():
        return {(d, o): True for d in dias for o in ordenes_clase}

    docentes = {
        # Ambos son profesor(a) jefe (ver ``jefatura`` más abajo) — igual que
        # en los datos reales, eso trae consigo horas no lectivas
        # administrativas reconocidas contractualmente (RLD.02).
        "Juan Pérez": Docente("Juan Pérez", disponibilidad_completa(), jornada_contractual_min=1200, horas_no_lectivas_semanales_min=100),
        "María Soto": Docente("María Soto", disponibilidad_completa(), jornada_contractual_min=1200, horas_no_lectivas_semanales_min=100),
        "Ana Rivas": Docente(
            "Ana Rivas",
            {(d, o): True for d in dias for o in ordenes_clase if not (d == "Miércoles" and o >= 6)},
            jornada_contractual_min=900,
        ),  # media jornada el miércoles — para ejercitar RLE.06
        "Pedro León": Docente("Pedro León", disponibilidad_completa(), jornada_contractual_min=1200),
        # Docentes de Optativa/Electiva/Plan Diferenciado (RCP.03/04/05) —
        # contrato liviano (600 min/semana) con solo 1-2 bloques de clase:
        # como en los datos reales, el resto del contrato no es "vacío", es
        # tiempo no lectivo de preparación/coordinación (RLD.02, ver
        # jornada_laboral.py) — sin este dato, RLD.02 sería estructuralmente
        # imposible de cumplir para estos 5, no por un problema real de
        # dotación sino por asumir n=0 cuando en realidad no lo es.
        "Lucía Tapia": Docente("Lucía Tapia", disponibilidad_completa(), jornada_contractual_min=600, horas_no_lectivas_semanales_min=200),
        "Montserrat Navia": Docente("Montserrat Navia", disponibilidad_completa(), jornada_contractual_min=600, horas_no_lectivas_semanales_min=200),
        "Daniel Ortiz": Docente("Daniel Ortiz", disponibilidad_completa(), jornada_contractual_min=600, horas_no_lectivas_semanales_min=200),
        "Camila Ríos": Docente("Camila Ríos", disponibilidad_completa(), jornada_contractual_min=600, horas_no_lectivas_semanales_min=200),
        "Fernanda Luna": Docente("Fernanda Luna", disponibilidad_completa(), jornada_contractual_min=600, horas_no_lectivas_semanales_min=200),
    }

    cursos = {
        "1MA": Curso("1MA", "1° medio A",
                     max_bloques_dia={d: 7 for d in dias},
                     requiere_colacion_est={d: True for d in dias}),
        "1MB": Curso("1MB", "1° medio B",
                     max_bloques_dia={d: 7 for d in dias},
                     requiere_colacion_est={d: True for d in dias}),
    }

    # RLE.08 — profesor jefe de cada curso
    jefatura = {"1MA": "María Soto", "1MB": "Juan Pérez"}

    cargas = [
        CargaCurricular("1MA", "Matemáticas", 2, ("Juan Pérez",)),
        CargaCurricular("1MB", "Matemáticas", 2, ("Juan Pérez",)),
        CargaCurricular("1MA", "Lenguaje", 2, ("María Soto",)),
        CargaCurricular("1MB", "Lenguaje", 2, ("María Soto",)),
        CargaCurricular("1MA", "Inglés", 2, ("Ana Rivas", "Pedro León")),
        CargaCurricular("1MB", "Inglés", 2, ("Ana Rivas", "Pedro León")),
        CargaCurricular("1MA", "Historia", 2, ("Pedro León",)),
        CargaCurricular("1MB", "Historia", 2, ("Pedro León",)),
        # RLE.08: "Orientación" queda forzada al jefe vía `jefatura` (arriba),
        # pero igual se listan habilitados como fallback de datos.
        CargaCurricular("1MA", ASIGNATURA_ORIENTACION, 1, ("María Soto",)),
        CargaCurricular("1MB", ASIGNATURA_ORIENTACION, 1, ("Juan Pérez",)),
    ]

    # RCP.03/04/05 — Optativa (1 grupo), Electiva (1 grupo), Plan Diferenciado
    # (2 grupos G1/G2 — deliberadamente NO simultáneos entre sí, para probar
    # que el agrupamiento por grupo_simultaneidad, no por agrupamiento crudo,
    # funciona bien).
    ofertas_no_regulares = [
        OfertaNoRegular("1M-Opt", "1M-Opt", "Optativa", ("1MA", "1MB"),
                         "Optativa - Artes", "Sección 1", "Lucía Tapia", 2),
        OfertaNoRegular("1M-Opt", "1M-Opt", "Optativa", ("1MA", "1MB"),
                         "Optativa - Música", "Sección 1", "Montserrat Navia", 2),

        OfertaNoRegular("1MA-1MB-Elect", "1MA-1MB-Elect", "Electiva", ("1MA", "1MB"),
                         "Minor - Taller de Debate", "Sección 1", "Daniel Ortiz", 1),
        OfertaNoRegular("1MA-1MB-Elect", "1MA-1MB-Elect", "Electiva", ("1MA", "1MB"),
                         "Minor - Taller de Robótica", "Sección 1", "Camila Ríos", 1),

        OfertaNoRegular("1MA-1MB-Dif", "1MA-1MB-Dif-G1", "Plan diferenciado", ("1MA", "1MB"),
                         "Plan diferenciado G1 - Filosofía Aplicada", "Sección 1", "María Soto", 1),
        OfertaNoRegular("1MA-1MB-Dif", "1MA-1MB-Dif-G2", "Plan diferenciado", ("1MA", "1MB"),
                         "Plan diferenciado G2 - Biología Avanzada", "Sección 1", "Fernanda Luna", 1),
    ]

    return Instancia(
        dias=dias,
        periodos=periodos,
        docentes=docentes,
        cursos=cursos,
        cargas=cargas,
        jefatura=jefatura,
        ofertas_no_regulares=ofertas_no_regulares,
        periodos_colacion_doc=tuple(ordenes_clase),  # cualquier bloque de clase sirve
        # 2 bloques candidatos (no 1) — igual que el dato real (Fase 4 usaba
        # "bloques 7,8"): con uno solo, si ese bloque ya está ocupado por
        # currícula, RJE.02 queda imposible de cumplir sin margen alguno.
        periodos_colacion_est=(4, 5),
        asignaturas_alta_carga=("Matemáticas", "Lenguaje"),
        periodos_manana=(1, 2, 4, 5, 6),
    )
