"""
Domain Manager — Horarios Escolares
=====================================
Conecta el problema de horarios escolares (``src/problem/horarios_escolares``)
al framework universal de metaheurísticas, implementando el contrato de
``BaseDomainManager``.

Encoding (Documentacion_Proyecto.md (Parte III) §6.12): cada individuo es un vector
continuo en [0,1]^dim — NO son las variables del modelo (x, z, U, ...)
directamente. El decodificador (``problem.horarios_escolares.nucleo.decoder``)
lo traduce a una grilla horaria SIEMPRE factible por construcción (matching
+ Dsatur); lo que puede fallar es la CALIDAD, no la estructura, así que
``repair()`` no necesita hacer nada más que recortar a [0,1] — la
"reparación" real ocurre dentro del decodificador (swap local, §6.4).

Este dominio SÍ está registrado en el Domain Registry (``_register()`` al
final del módulo, disparado por ``domain_managers.ensure_registered()``):

    - ``insertar_instancias(bd)``: inserta en la tabla ``instancias`` una
      fila por cada archivo ``.json`` en ``Instances/`` (he01..he05,
      colegio_real, y cualquiera que se agregue después).
    - ``execute_experiment(id, data, datosInstancia, parametros)``: carga
      el archivo de instancia por nombre, arma el ``DomainManager`` y llama
      a ``universal_solver()`` — el mismo contrato que usaba SCP/KP.

Para correr un experimento real hace falta, además, habilitar
``"horarios_escolares": true`` y listar instancias en
``src/util/json/experiments_config.json``, y correr
``Scripts/crearBD.py`` + ``Scripts/poblarDB.py`` + ``main.py`` (ver el
manual del solver). Sigue siendo válido usarlo standalone sin pasar por la
BD — ver ``src/problem/horarios_escolares/demo.py``.
"""

import os

import numpy as np

from problem.horarios_escolares.nucleo.decoder import decodificar, dimension
from problem.horarios_escolares.familia_facil import DIR_INSTANCIAS
from problem.horarios_escolares.instancia import Instancia
from problem.horarios_escolares.io.io_instancias import cargar_instancia_json, listar_instancias, resumen
from solver.domain_managers.base_domain import BaseDomainManager

DOMAIN_TYPE = "H_E"
CONFIG_KEY = "horarios_escolares"


class HorariosEscolaresDomainManager(BaseDomainManager):
    """
    Dominio de optimización para el problema de horarios escolares.

    Args:
        instancia:  Instancia concreta del problema (ver ``instancia.py``).
        pop_size:   Tamaño de población para la metaheurística.
    """

    def __init__(self, instancia: Instancia, pop_size: int = 20):
        self.instancia = instancia
        dim = dimension(instancia)
        super().__init__(dim=dim, pop_size=pop_size, lb=0.0, ub=1.0)
        self._mejor_grilla = None
        self._mejor_grupo_b = None
        self._mejor_diagnostico = None

    # ==================== IDENTIDAD ====================

    @property
    def label(self):
        return "horarios_escolares"

    @property
    def domain_type(self):
        return DOMAIN_TYPE

    # ==================== CONTRATO ABSTRACTO ====================

    def initialize_population(self):
        return np.random.uniform(self.lb, self.ub, size=(self.pop_size, self.dim))

    def evaluate(self, individual):
        self.nfe += 1
        resultado = decodificar(self.instancia, individual)
        if resultado.diagnostico.factible and (
            self._mejor_diagnostico is None
            or resultado.diagnostico.fitness < self._mejor_diagnostico.fitness
        ):
            self._mejor_grilla = resultado.grilla
            self._mejor_grupo_b = resultado.grupo_b
            self._mejor_diagnostico = resultado.diagnostico
        return resultado.diagnostico.fitness

    def fo(self, x):
        """Usado internamente por la MH (SBOA): decodifica y devuelve
        (vector recortado, fitness), incrementando nfe."""
        self.nfe += 1
        resultado = decodificar(self.instancia, x)
        return resultado.vector_procesado, resultado.diagnostico.fitness

    def process_new_population(self, population, fitness, mh_name, mh_state):
        population = self.clip_bounds(population)
        fitness = self.evaluate_population(population)
        return population, fitness

    def get_console_label(self, mh_name):
        return f"{mh_name} · Horarios Escolares ({len(self.instancia.cursos)} cursos, dim={self.dim})"

    # ==================== EXTRAS ÚTILES PARA EL DOMINIO ====================

    def mejor_grilla_encontrada(self):
        """(grilla, grupo_b, diagnostico) de la mejor solución FACTIBLE vista
        hasta ahora, o (None, None, None) si ninguna evaluación produjo una
        solución factible todavía. ``grilla`` trae las clases; ``grupo_b``
        trae recreo/colación docente y estudiantil — ver ``vistas.py`` para
        combinar ambos en un horario legible por docente o por curso."""
        return self._mejor_grilla, self._mejor_grupo_b, self._mejor_diagnostico


# ---------------------------------------------------------------------------
# Integración con el Domain Registry (BD + experiments_config.json)
# ---------------------------------------------------------------------------

def insertar_instancias(bd):
    """``DomainEntry.insert_instances`` — una fila en ``instancias`` por cada
    archivo ``.json`` de ``Instances/``. Idempotente: no duplica si ya existe
    una fila con el mismo (tipo_problema, nombre)."""
    nombres = listar_instancias(DIR_INSTANCIAS)
    bd.conectar()
    cursor = bd.getCursor()
    for nombre in nombres:
        cursor.execute(
            "SELECT 1 FROM instancias WHERE tipo_problema = ? AND nombre = ?",
            (DOMAIN_TYPE, nombre),
        )
        if cursor.fetchone():
            continue
        instancia = cargar_instancia_json(os.path.join(DIR_INSTANCIAS, f"{nombre}.json"))
        param = f"dim={dimension(instancia)}; {resumen(instancia)}"
        cursor.execute(
            "INSERT INTO instancias (tipo_problema, nombre, optimo, param) VALUES (?, ?, ?, ?)",
            (DOMAIN_TYPE, nombre, None, param),
        )
    bd.commit()
    bd.desconectar()


def execute_experiment(id, data, datosInstancia, parametros):
    """``DomainEntry.execute_experiment`` — carga la instancia por nombre
    (columna ``nombre`` de la tabla ``instancias``, ver ``datosInstancia``),
    arma el dominio y delega en ``universal_solver`` (mismo contrato que
    usaban SCP/KP)."""
    from solver.termination_manager import TerminationCriteria
    from solver.universal_solver import universal_solver

    nombre_instancia = datosInstancia[0][2]
    ruta = os.path.join(DIR_INSTANCIAS, f"{nombre_instancia}.json")
    if not os.path.exists(ruta):
        raise FileNotFoundError(
            f"No existe el archivo de instancia '{nombre_instancia}.json' en {DIR_INSTANCIAS}"
        )
    instancia = cargar_instancia_json(ruta)

    pop_size = int(parametros.get("pop", 20))
    domain = HorariosEscolaresDomainManager(instancia, pop_size=pop_size)

    raw_iter = parametros.get("iter")
    raw_fe = parametros.get("max_fe", parametros.get("fe"))
    max_iter = int(raw_iter) if raw_iter not in (None, "") else None
    max_fe = int(raw_fe) if raw_fe not in (None, "") else None
    termination = TerminationCriteria(max_iter=max_iter, max_fe=max_fe)

    mh_name = parametros.get("mh", "SBOA")
    universal_solver(id=id, mh_name=mh_name, domain=domain, termination=termination)


def _register():
    from solver.domain_managers.registry import DomainEntry, register

    register(DomainEntry(
        domain_type=DOMAIN_TYPE,
        config_key=CONFIG_KEY,
        execute_experiment=execute_experiment,
        insert_instances=insertar_instancias,
        analysis_meta={
            "sub": DOMAIN_TYPE,
            "inst_key": DOMAIN_TYPE,  # clave usada en experiments_config.json -> "instancias"/"experimentos"
            "uses_bin": False,        # dominio continuo, sin binarización
            "title_prefix": "",
            "obtenerArchivos_kwargs": {"incluir_binarizacion": False},
        },
        instance_dir=DIR_INSTANCIAS,
        default_extra_params="",
    ))


_register()
