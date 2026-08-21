"""
CLI: audita un resultado YA guardado en la BD contra las restricciones
del modelo (ver auditoria.py) — no corre el solver, solo lee y verifica.

Uso:
    cd src
    python -m problem.horarios_escolares.auditar_resultado --instancia he01
    python -m problem.horarios_escolares.auditar_resultado --id 1
"""

import argparse
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from problem.horarios_escolares.nucleo.auditoria import auditar, imprimir_reporte
from problem.horarios_escolares.nucleo.decoder import decodificar
from problem.horarios_escolares.familia_facil import DIR_INSTANCIAS
from problem.horarios_escolares.generar_horarios import buscar_resultado
from problem.horarios_escolares.io.io_instancias import cargar_instancia_json
import os


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--instancia", default=None, help="Nombre de instancia (ej. he01, colegio_real).")
    parser.add_argument("--id", type=int, default=None, dest="id_experimento", help="id_experimento puntual.")
    args = parser.parse_args()

    id_exp, nombre_instancia, fitness, vector = buscar_resultado(args.instancia, args.id_experimento)

    ruta_instancia = os.path.join(DIR_INSTANCIAS, f"{nombre_instancia}.json")
    instancia = cargar_instancia_json(ruta_instancia)
    resultado = decodificar(instancia, vector)

    print(f"Auditando experimento #{id_exp} (instancia '{nombre_instancia}', fitness {fitness})\n")
    hallazgos = auditar(instancia, resultado)
    imprimir_reporte(hallazgos)


if __name__ == "__main__":
    main()
