"""
Demo standalone — corre SBOA sin tocar la BD, y muestra el horario resultante.
================================================================================
No pasa por ``universal_solver()`` (ese requiere una fila de experimento ya
creada en la base de datos). Aquí se reproduce el mismo bucle "a mano" con
``MetaheuristicAdapter`` — sirve para ver el dominio de punta a punta,
incluidas las dos vistas legibles del horario (por docente y por curso).

Uso:
    cd src
    python -m problem.horarios_escolares.demo                          # Colegio Ejemplo (toy)
    python -m problem.horarios_escolares.demo --instancia he04          # familia HE
    python -m problem.horarios_escolares.demo --instancia colegio_real --iter 300 --pop 40
"""

import argparse
import os
import sys

import numpy as np

# En consolas Windows (cp1252) evita UnicodeEncodeError con tildes/flechas.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from problem.horarios_escolares.nucleo.decoder import chequeo_factibilidad_necesaria
from problem.horarios_escolares.familia_facil import DIR_INSTANCIAS
from problem.horarios_escolares.instancia import instancia_ejemplo
from problem.horarios_escolares.io.io_instancias import cargar_instancia_json
from problem.horarios_escolares.io.vistas import vista_curso, vista_docente
from solver.domain_managers.horarios_escolares import HorariosEscolaresDomainManager
from solver.metaheuristic_adapter import MetaheuristicAdapter


def cargar_instancia(nombre: str | None):
    if nombre is None:
        return instancia_ejemplo(), "Colegio Ejemplo (toy, hardcodeado)"
    ruta = os.path.join(DIR_INSTANCIAS, f"{nombre}.json")
    if not os.path.exists(ruta):
        raise FileNotFoundError(f"No existe {ruta}")
    return cargar_instancia_json(ruta), nombre


def main(instancia_nombre=None, seed=0, pop_size=20, max_iter=80, n_vistas=3):
    np.random.seed(seed)

    instancia, etiqueta = cargar_instancia(instancia_nombre)

    chequeo = chequeo_factibilidad_necesaria(instancia)
    print("=" * 70)
    print(f" Instancia: {etiqueta}")
    print(f" Chequeo de factibilidad necesaria (pre-vuelo)")
    print("=" * 70)
    if chequeo.ok:
        print("  OK — ninguna condición necesaria detecta infactibilidad de datos.")
    else:
        for p in chequeo.problemas:
            print(f"  [WARN] {p}")

    domain = HorariosEscolaresDomainManager(instancia, pop_size=pop_size)
    adapter = MetaheuristicAdapter("SBOA", domain.pop_size, domain.dim, domain.lb, domain.ub)

    population = domain.initialize_population()
    mh_state = adapter.initialize_state(population)

    fitness = domain.evaluate_population(population)
    best, best_fitness = domain.find_best(population, fitness)

    print("\n" + "=" * 70)
    print(f" SBOA sobre Horarios Escolares — dim={domain.dim}, pop={pop_size}, iter={max_iter}")
    print("=" * 70)
    print(f"  Iter 0   | mejor fitness = {best_fitness:,.1f}")

    for it in range(1, max_iter + 1):
        population, fitness, mh_state = adapter.run_iteration(
            population, fitness, mh_state, it, max_iter, best, fo=domain.fo
        )
        population, fitness = domain.process_new_population(population, fitness, "SBOA", mh_state)
        best, best_fitness = domain.update_best(population, fitness, best, best_fitness)

        if it % max(1, max_iter // 8) == 0 or it == max_iter:
            print(f"  Iter {it:<4} | mejor fitness = {best_fitness:,.1f}")

    grilla, grupo_b, diagnostico = domain.mejor_grilla_encontrada()

    print("\n" + "=" * 70)
    print(" Mejor solución factible encontrada")
    print("=" * 70)
    if diagnostico is None:
        print("  Ninguna solución factible en las iteraciones corridas — "
              "sube --iter/--pop, o es una instancia más difícil (ver colegio_real).")
        return

    print(f"  Permanencia física semanal total: {diagnostico.perm_fis_min:.0f} min")
    print(f"  Bloques sin ubicar: {diagnostico.bloques_sin_ubicar}")
    print(f"  Colaciones docentes incumplidas: {diagnostico.colaciones_incumplidas}")
    print(f"  Colaciones estudiantiles incumplidas: {diagnostico.colaciones_est_incumplidas}")

    docentes = sorted(instancia.docentes.keys())[:n_vistas]
    cursos = sorted(instancia.cursos.keys())[:n_vistas]

    print(f"\n--- Vista por DOCENTE (mostrando {len(docentes)} de {len(instancia.docentes)}) ---")
    for d in docentes:
        print()
        print(vista_docente(instancia, grilla, grupo_b, d))

    print(f"\n--- Vista por CURSO (mostrando {len(cursos)} de {len(instancia.cursos)}) ---")
    for c in cursos:
        print()
        print(vista_curso(instancia, grilla, grupo_b, c))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instancia", default=None, help="Nombre en Instances/ (ej. he04, colegio_real). Sin esto usa el Colegio Ejemplo toy.")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--pop", type=int, default=20)
    parser.add_argument("--iter", type=int, default=80)
    parser.add_argument("--vistas", type=int, default=3, help="Cuántos docentes/cursos mostrar al final.")
    args = parser.parse_args()

    main(instancia_nombre=args.instancia, seed=args.seed, pop_size=args.pop, max_iter=args.iter, n_vistas=args.vistas)
