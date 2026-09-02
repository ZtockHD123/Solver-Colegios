"""
Universal Solver
================
Solver unificado que orquesta CUALQUIER metaheurística sobre CUALQUIER dominio
de problema usando Inyección de Dependencias:

    domain      → Cualquier subclase de BaseDomainManager
    adapter     → MetaheuristicAdapter (envuelve la MH elegida)
    termination → TerminationCriteria (iter, FE, o ambos)

El solver interactúa EXCLUSIVAMENTE con la interfaz BaseDomainManager,
sin conocer subclases concretas de dominio.

Flujo del bucle principal:
    1. adapter.run_iteration()         → Mueve la población
    2. domain.process_new_population() → Evalúa según el dominio
    3. adapter.update_pbest()          → Actualiza memoria personal (si la MH lo requiere)
    4. domain.update_best()            → Actualiza mejor global
    5. Métricas + logging              → Diversidad, Gap, Entropía, CSV

Uso:
    from solver.universal_solver import universal_solver
    from solver.termination_manager import TerminationCriteria

    domain = MiDomainManager(...)  # subclase concreta de BaseDomainManager
    tc = TerminationCriteria(max_iter=500)
    universal_solver(id=1, mh_name='SBOA', domain=domain, termination=tc)
"""

import os
import time
import random
import numpy as np

from solver.termination_manager import TerminationCriteria, resolve_effective_max_iter
from solver.metaheuristic_adapter import MetaheuristicAdapter
from solver.domain_managers.base_domain import BaseDomainManager

from diversity.Codes.diversity import initialize_diversity, calculate_diversity
from diversity.imports import (
    compute_gap_rdp,
    diversity_per_dimension,
    population_entropy,
)
from util.console_logging import print_initial, print_iteration, print_final
from util.util import convert_into_binary
from bd.sqlite import BD


def universal_solver(id, mh_name, domain, termination, extra_params=None):
    """
    Solver universal para cualquier combinación de MH + dominio.

    Args:
        id:           ID del experimento en la base de datos.
        mh_name:      Nombre de la metaheurística (e.g. 'SBOA').
        domain:       Instancia de BaseDomainManager (subclase concreta del dominio).
        termination:  Instancia de TerminationCriteria.
        extra_params: Parámetros extra de la MH (dict), si la MH los requiere.
    """
    # ==================== SETUP ====================
    bd = BD()
    dirResult = "./outputs/results/transitorio/"
    os.makedirs(dirResult, exist_ok=True)

    # Nombre base para archivos CSV y BD (polimórfico)
    file_base = f"{mh_name}_{domain.label}"

    # Crear adaptador
    adapter = MetaheuristicAdapter(
        mh_name, domain.pop_size, domain.dim, domain.lb, domain.ub
    )
    adapter.resolve_mh_name(domain.domain_type)

    # Iteraciones efectivas para MH que requieren maxIter internamente
    # (para coeficientes que dependen del progreso de la búsqueda)
    effective_max_iter = resolve_effective_max_iter(
        termination, domain.pop_size, mh_name
    )

    # ==================== RNG SEEDING ====================
    # Semilla determinista derivada del ID del experimento.
    # Cada corrida (ID distinto) produce resultados diferentes pero reproducibles.
    # Para replicar: usar el mismo ID con los mismos parámetros.
    seed = id  # El ID es único por corrida en la BD
    np.random.seed(seed)
    random.seed(seed)

    # ==================== INICIALIZACIÓN ====================
    initialTime = time.time()
    optimum = domain.get_optimum()
    initializationTime1 = time.time()

    # Resetear NFE del dominio
    domain.reset_nfe()

    # Generar población inicial
    population = domain.initialize_population()

    # Inicializar estado de la MH (vel, pBest, etc.)
    mh_state = adapter.initialize_state(population)

    # Inicializar estado de iteración del dominio
    domain.set_iteration_state(np.zeros(domain.dim), population.copy())

    # Evaluar población inicial (polimórfico: cada dominio decide si repara o no)
    fitness = np.zeros(domain.pop_size)
    for i in range(domain.pop_size):
        population[i], fitness[i] = domain.evaluate_and_repair(population[i])

    # Sembrar la memoria personal con la población inicial ya evaluada
    # (si la MH la usa). Sin esto, pBest recién tomaría valores después de
    # la iteración 1 y se perdería lo mejor del arranque.
    mh_state = adapter.update_pbest(population, fitness, mh_state)

    # Encontrar mejor solución inicial
    best, bestFitness = domain.find_best(population, fitness)

    # Actualizar estado del dominio con el mejor encontrado
    domain.set_iteration_state(best, population.copy())

    initializationTime2 = time.time()

    # ==================== CSV SETUP (Buffered I/O) ====================
    results_path = os.path.join(dirResult, f"{file_base}_{id}.csv")
    results_divj_path = os.path.join(dirResult, f"{file_base}_{id}_divj.csv")

    results = open(results_path, "w")
    results_divj = open(results_divj_path, "w")

    lines_results = [
        "iter,nfe,best_fitness,mean_fitness,std_fitness,"
        "time,XPL,XPT,DIV,GAP,RDP,ENT,"
        "Divj_mean,Divj_min,Divj_max\n"
    ]

    divj_header = ",".join([f"Divj_{j + 1}" for j in range(domain.dim)])
    lines_divj = [f"iter,{divj_header}\n"]

    try:
        # ==================== ITERACIÓN 0 (Métricas iniciales) ====================
        maxDiversity, XPL, XPT = initialize_diversity(population)
        lb_list = domain.lb.tolist()
        ub_list = domain.ub.tolist()

        meanFitness0 = float(np.mean(fitness))
        stdFitness0 = float(np.std(fitness))
        gap0, rdp0 = compute_gap_rdp(bestFitness, optimum)
        divj_vec0, divj_mean0, divj_min0, divj_max0 = diversity_per_dimension(
            population
        )
        ent_avg0, _ = population_entropy(population, bins=20, lb=lb_list, ub=ub_list)
        time0 = initializationTime2 - initializationTime1

        lines_results.append(
            f"0,{domain.nfe},{bestFitness:.6e},{meanFitness0:.6f},{stdFitness0:.6f},"
            f"{time0:.3f},{XPL:.6f},{XPT:.6f},{maxDiversity:.6f},"
            f"{gap0:.6f},{rdp0:.6f},{ent_avg0:.6f},"
            f"{divj_mean0:.6f},{divj_min0:.6f},{divj_max0:.6f}\n"
        )
        lines_divj.append("0," + ",".join([f"{v:.6f}" for v in divj_vec0]) + "\n")

        # Logging de consola
        label = domain.get_console_label(mh_name)
        print_initial(label, bestFitness)

        # userData para MH que lo requieren (polimórfico: dominio parsea si necesita)
        userData = domain.prepare_extra_params(mh_name, extra_params)

        # ==================== BUCLE PRINCIPAL ====================
        while not termination.is_met():
            termination.increment_iter()
            iter_num = termination.current_iter
            timerStart = time.time()

            # --- 1. Iteración de la MH: mover la población ---
            population, fitness, mh_state = adapter.run_iteration(
                population,
                fitness,
                mh_state,
                iter_num,
                effective_max_iter,
                best,
                fo=domain.fo,
                userData=userData if userData else None,
            )

            # --- 3. Procesamiento del dominio (clip/binarizar/reparar/evaluar) ---
            population, fitness = domain.process_new_population(
                population, fitness, mh_name, mh_state
            )

            # --- 4. Actualizar pBest (si la MH lo requiere) ---
            mh_state = adapter.update_pbest(population, fitness, mh_state)

            # --- 5. Actualizar mejor solución global ---
            best, bestFitness = domain.update_best(
                population, fitness, best, bestFitness
            )

            # --- 6. Actualizar estado del dominio para la siguiente iteración ---
            domain.set_iteration_state(best, population.copy())

            # --- 7. Diversidad ---
            div_t, maxDiversity, XPL, XPT = calculate_diversity(
                population, maxDiversity
            )

            # --- 8. Métricas ---
            meanFitness = float(np.mean(fitness))
            stdFitness = float(np.std(fitness))
            gap, rdp = compute_gap_rdp(bestFitness, optimum)
            divj_vec, divj_mean, divj_min, divj_max = diversity_per_dimension(
                population
            )
            ent_avg, _ = population_entropy(population, bins=20, lb=lb_list, ub=ub_list)
            timerFinal = time.time()
            dt = timerFinal - timerStart

            # --- 9. Buffer CSV ---
            lines_results.append(
                f"{iter_num},{domain.nfe},{bestFitness:.6e},"
                f"{meanFitness:.6f},{stdFitness:.6f},"
                f"{dt:.3f},{XPL:.6f},{XPT:.6f},{div_t:.6f},"
                f"{gap:.6f},{rdp:.6f},{ent_avg:.6f},"
                f"{divj_mean:.6f},{divj_min:.6f},{divj_max:.6f}\n"
            )
            lines_divj.append(
                f"{iter_num}," + ",".join([f"{v:.6f}" for v in divj_vec]) + "\n"
            )

            # --- 10. Consola ---
            is_fe_mode = termination.max_iter is None and termination.max_fe is not None
            print_iteration(
                iter_num,
                effective_max_iter,
                bestFitness,
                optimum,
                dt,
                XPT,
                XPL,
                div_t,
                progress_mode="fe" if is_fe_mode else "iter",
                fe=domain.nfe,
                max_fe=termination.max_fe,
            )

            # --- 11. Sincronizar NFE con el criterio de parada ---
            termination.current_fe = domain.nfe

        # ==================== FINALIZACIÓN ====================
        finalTime = time.time()
        print_final(bestFitness, initialTime, finalTime)

    finally:
        # Flush de buffers a disco (una sola operación de escritura)
        results.write("".join(lines_results))
        results.flush()
        results.close()
        results_divj.write("".join(lines_divj))
        results_divj.flush()
        results_divj.close()

    # ==================== PERSISTENCIA EN BD ====================
    binary = convert_into_binary(results_path)
    bd.insertarIteraciones(file_base, binary, id)
    bd.insertarResultados(bestFitness, finalTime - initialTime, best, id)
    bd.actualizarExperimento(id, "terminado")

    # Limpieza de archivos temporales
    os.remove(results_path)
    os.remove(results_divj_path)
