"""
Valida empíricamente que la familia HE es "fácil": para cada instancia,
corre el chequeo de factibilidad necesaria y decodifica N vectores de
prioridades aleatorios, reportando en qué % de los casos la construcción
queda 100% factible (0 bloques sin ubicar, 0 colaciones incumplidas).

Uso:
    cd src && python -m problem.horarios_escolares.validar_familia [n_muestras]
"""

import sys

import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from problem.horarios_escolares.nucleo.decoder import chequeo_factibilidad_necesaria, decodificar, dimension
from problem.horarios_escolares.familia_facil import DIR_INSTANCIAS
from problem.horarios_escolares.io.io_instancias import cargar_instancia_json, listar_instancias, resumen


def main(n_muestras: int = 300):
    nombres = listar_instancias(DIR_INSTANCIAS)
    if not nombres:
        print(f"No hay instancias en {DIR_INSTANCIAS}. Corre familia_facil.py primero.")
        return

    print("=" * 78)
    print(f" Validación de la familia HE — {n_muestras} vectores aleatorios por instancia")
    print("=" * 78)

    for nombre in nombres:
        ruta = f"{DIR_INSTANCIAS}/{nombre}.json"
        instancia = cargar_instancia_json(ruta)

        chequeo = chequeo_factibilidad_necesaria(instancia)
        dim = dimension(instancia)

        exitos = 0
        peor_sin_ubicar = 0
        peor_colacion_doc = 0
        peor_colacion_est = 0
        for seed in range(n_muestras):
            rng = np.random.default_rng(seed)
            vector = rng.uniform(0, 1, dim)
            r = decodificar(instancia, vector)
            if r.diagnostico.factible:
                exitos += 1
            peor_sin_ubicar = max(peor_sin_ubicar, r.diagnostico.bloques_sin_ubicar)
            peor_colacion_doc = max(peor_colacion_doc, r.diagnostico.colaciones_incumplidas)
            peor_colacion_est = max(peor_colacion_est, r.diagnostico.colaciones_est_incumplidas)

        tasa = 100.0 * exitos / n_muestras
        estado_pre = "OK" if chequeo.ok else f"FALLA ({len(chequeo.problemas)} problema/s)"
        print(f"\n{nombre} — {resumen(instancia)} — dim={dim}")
        print(f"  Chequeo pre-vuelo: {estado_pre}")
        print(f"  Factibilidad de construcción: {exitos}/{n_muestras} ({tasa:.1f}%)"
              f"  | peor caso: {peor_sin_ubicar} sin ubicar, {peor_colacion_doc} colaciones docente, "
              f"{peor_colacion_est} colaciones estudiantiles incumplidas")


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    main(n)
