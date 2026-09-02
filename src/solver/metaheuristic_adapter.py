"""
Metaheuristic Adapter (Envoltorio Universal)
=============================================
Envuelve cualquier metaheurística registrada en Metaheuristics/imports.py
bajo una interfaz unificada.

Esto elimina las cascadas masivas de if-elif en los archivos de population,
y expone un contrato simple:

    adapter = MetaheuristicAdapter("SBOA", pop_size=25, dim=30, ...)
    new_pop, fitness, mh_state = adapter.run_iteration(
        population, fitness, mh_state, iter, maxIter, best, fo
    )

El `mh_state` es un diccionario que encapsula todas las variables internas
que cada MH necesita (vel, pBest, pBestScore, posibles_mejoras, etc.)
sin que el Solver tenga que saber cuáles son.

Contratos de retorno soportados hoy:

- DOA, GWO, SBOA, WOA retornan solo la población actualizada.
- PSO retorna ``(población, vel)`` y además necesita memoria personal
  (``pBest`` / ``pBestScore``), que mantiene ``update_pbest``.

Si se agregan MH que necesiten otro contrato, este adapter es el lugar
para extenderlo.
"""

import numpy as np

from metaheuristics.imports import metaheuristics, MH_ARG_MAP


class MetaheuristicAdapter:
    """
    Adaptador universal que envuelve la lógica de cualquier metaheurística.

    El Solver Universal interactúa SÓLO con esta clase, sin necesidad de
    conocer los detalles de implementación de cada algoritmo.

    Args:
        mh_name:   Nombre de la metaheurística (e.g. 'SBOA').
        pop_size:  Tamaño de la población.
        dim:       Dimensiones del problema.
        lb:        Límites inferiores (array).
        ub:        Límites superiores (array).
    """

    def __init__(self, mh_name, pop_size, dim, lb, ub):
        self.mh_name = mh_name
        self.pop_size = pop_size
        self.dim = dim
        self.lb = np.array(lb) if not isinstance(lb, np.ndarray) else lb
        self.ub = np.array(ub) if not isinstance(ub, np.ndarray) else ub

        if mh_name not in metaheuristics:
            raise ValueError(
                f"Metaheurística '{mh_name}' no encontrada en "
                f"Metaheuristics/imports.py"
            )

    def initialize_state(self, population=None):
        """
        Crea el diccionario de estado interno (mh_state) con las variables
        que esta MH en particular necesita.

        Args:
            population: Población inicial (necesaria para dimensionar pBest).

        Returns:
            dict: Estado interno de la MH.
        """
        # Patch simple PSO
        if self.mh_name == 'PSO':
            return self._initialize_pso_state(population)

        return {
            'vel': None,
            'pBest': None,
            'pBestScore': None,
            'posibles_mejoras': None,
        }

    def _initialize_pso_state(self, population):
        """
        Inicializa el estado específico de PSO.

        PSO requiere las variables internas persistentes `vel` y `pBest`
        desde su primera iteración. Estas variables se inicializan aquí
        y posteriormente se conservan mediante `mh_state` del Adapter.
        """

        if population is None:
            raise ValueError(
                "PSO necesita la población inicial para inicializar su estado."
            )

        population = np.asarray(population, dtype=float)

        return {
            'vel': np.zeros_like(population, dtype=float),
            'pBest': population.copy(), 
            'pBestScore': None,
            'posibles_mejoras': None,
        }


    def resolve_mh_name(self, domain_type=None):
        """No-op: no hay variantes de nombre que resolver actualmente."""

    def run_iteration(self, population, fitness, mh_state, iter_num,
                      max_iter, best, fo=None, userData=None):
        """
        Ejecuta UNA iteración de la metaheurística y retorna SIEMPRE
        el mismo contrato: (nueva_población, fitness, mh_state).

        Args:
            population:  Población actual (np.ndarray).
            fitness:     Vector de fitness actual (np.ndarray).
            mh_state:    Diccionario de estado interno de la MH.
            iter_num:    Número de iteración actual (1-indexed).
            max_iter:    Número máximo de iteraciones.
            best:        Mejor solución global actual.
            fo:          Función objetivo fo(x) -> (x, fitness).
            userData:    Diccionario de parámetros extra.

        Returns:
            tuple: (nueva_población, fitness_actualizado, mh_state_actualizado)
        """
        mh = self.mh_name

        lb0 = self.lb[0] if len(self.lb) > 0 else None
        ub0 = self.ub[0] if len(self.ub) > 0 else None

        context = {
            'maxIter': max_iter,
            'iter': iter_num,
            'dim': self.dim,
            'population': population,
            'fitness': fitness,
            'best': best,
            'vel': mh_state.get('vel'),
            'pBest': mh_state.get('pBest'),
            'ub': self.ub,
            'lb': self.lb,
            'ub0': ub0,
            'lb0': lb0,
            'fo': fo,
            'objective_type': 'MIN',
            'userData': userData if userData is not None else {},
        }

        if userData:
            context.update(userData)

        if mh not in MH_ARG_MAP:
            raise ValueError(
                f"MH_ARG_MAP no tiene entrada para '{mh}'. "
                f"Revisa Metaheuristics/imports.py."
            )

        required_args = MH_ARG_MAP[mh]
        kwargs = {}
        for arg_name in required_args:
            if arg_name not in context:
                raise KeyError(
                    f"Argumento '{arg_name}' requerido por {mh} "
                    f"no encontrado en el contexto del adapter."
                )
            kwargs[arg_name] = context[arg_name]

        mh_function = metaheuristics[mh]
        try:
            result = mh_function(**kwargs)
        except TypeError as e:
            raise TypeError(
                f"Error de tipo al llamar a {mh}. "
                f"Revisa MH_ARG_MAP['{mh}'] y la firma de la función."
            ) from e

        mh_state['posibles_mejoras'] = None

        if isinstance(result, tuple) and len(result) == 2:
            new_population, mh_state['vel'] = result
        elif isinstance(result, (np.ndarray, list)):
            new_population = result
        else:
            raise TypeError(
                f"Tipo de retorno inesperado de {mh}: {type(result)}"
            )

        if not isinstance(new_population, np.ndarray):
            new_population = np.array(new_population)

        return new_population, fitness, mh_state

    def update_pbest(self, population, fitness, mh_state):
        """
        Actualiza pBest y pBestScore si la MH lo requiere.
        Llamar DESPUÉS de evaluar fitness.

        Para las MH que no usan memoria personal (SBOA, GWO, WOA, DOA)
        ``initialize_state`` deja ``pBest`` en None y esto es un no-op.

        Args:
            population: Población actual (ya reparada/evaluada).
            fitness:    Fitness actual.
            mh_state:   Estado interno.

        Returns:
            dict: mh_state actualizado.
        """
        if mh_state.get('pBest') is None:
            return mh_state

        population = np.asarray(population, dtype=float)
        fitness = np.asarray(fitness, dtype=float)

        # Primera llamada tras evaluar la población inicial: la memoria
        # personal ES esa población. Se copia también la posición porque
        # `evaluate_and_repair` pudo haberla modificado después de que
        # `initialize_state` guardara pBest.
        if mh_state.get('pBestScore') is None:
            mh_state['pBest'] = population.copy()
            mh_state['pBestScore'] = fitness.copy()
            return mh_state

        # El contexto del adapter fija objective_type='MIN'.
        mejoraron = fitness < mh_state['pBestScore']
        mh_state['pBest'][mejoraron] = population[mejoraron]
        mh_state['pBestScore'][mejoraron] = fitness[mejoraron]
        return mh_state

    def __repr__(self):
        return (
            f"MetaheuristicAdapter("
            f"mh={self.mh_name}, pop={self.pop_size}, dim={self.dim})"
        )
