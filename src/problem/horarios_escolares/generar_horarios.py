"""
Genera las grillas de horario (por docente y por curso) a partir de un
experimento YA RESUELTO en la base de datos (estado='terminado').

No corre ningún solver — solo LEE el resultado que ``universal_solver()``
ya calculó y guardó en la tabla ``resultados`` (columna ``solucion``, el
vector de prioridades ganador) y lo vuelve a pasar por el mismo
decodificador (``decoder.py``) para reconstruir la grilla y traducirla a
las dos vistas de ``vistas.py``.

Uso:
    cd src

    # Último experimento TERMINADO de esa instancia
    python -m problem.horarios_escolares.generar_horarios --instancia he01

    # Un experimento puntual por su id_experimento (columna de la tabla)
    python -m problem.horarios_escolares.generar_horarios --id 1

    # Solo imprimir en consola, sin escribir archivos
    python -m problem.horarios_escolares.generar_horarios --instancia he01 --solo-consola

    # Elegir dónde guardar los .xlsx (por defecto: outputs/horarios/<instancia>/)
    python -m problem.horarios_escolares.generar_horarios --instancia he01 --salida C:\\ruta\\que\\quieras

Cada archivo .xlsx queda nombrado con el id_experimento que lo generó
(ej. "3_docente_Juan_Perez.xlsx"), para que corridas distintas de la misma
instancia no se pisen entre sí y siempre sepas de qué corrida salió cada uno.
"""

import argparse
import ast
import os
import sqlite3
import sys

import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from problem.horarios_escolares.nucleo.decoder import decodificar
from problem.horarios_escolares.io.exportar_excel import exportar_curso_excel, exportar_docente_excel
from problem.horarios_escolares.familia_facil import DIR_INSTANCIAS
from problem.horarios_escolares.io.io_instancias import cargar_instancia_json
from problem.horarios_escolares.io.vistas import vista_curso, vista_docente

DB_PATH_DEFECTO = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "database", "resultados.db")
)


def _ruta_db() -> str:
    """Misma convención que bd/connection.py: OII_DB_PATH la puede
    sobreescribir (útil para probar contra una BD de prueba)."""
    return os.environ.get("OII_DB_PATH", DB_PATH_DEFECTO)


def _nombre_archivo(texto: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in texto)


def buscar_resultado(instancia_nombre: str = None, id_experimento: int = None):
    """Devuelve (id_experimento, nombre_instancia, fitness, vector_prioridades)
    del experimento pedido — o, si no se especifica ninguno, el ÚLTIMO
    experimento con estado='terminado' que tenga un resultado guardado."""
    ruta_db = _ruta_db()
    if not os.path.exists(ruta_db):
        raise SystemExit(f"No encontré la base de datos en: {ruta_db}")

    conn = sqlite3.connect(ruta_db)
    cur = conn.cursor()

    if id_experimento is not None:
        cur.execute(
            """SELECT e.id_experimento, e.experimento, e.estado, r.fitness, r.solucion
               FROM experimentos e
               LEFT JOIN resultados r ON r.fk_id_experimento = e.id_experimento
               WHERE e.id_experimento = ?""",
            (id_experimento,),
        )
    else:
        query = """
            SELECT e.id_experimento, e.experimento, e.estado, r.fitness, r.solucion
            FROM experimentos e
            JOIN resultados r ON r.fk_id_experimento = e.id_experimento
            WHERE e.estado = 'terminado'
        """
        params = ()
        if instancia_nombre is not None:
            query += " AND e.experimento = ?"
            params = (instancia_nombre,)
        query += " ORDER BY e.id_experimento DESC LIMIT 1"
        cur.execute(query, params)

    row = cur.fetchone()
    conn.close()

    if row is None:
        pista = f" para la instancia '{instancia_nombre}'" if instancia_nombre else ""
        raise SystemExit(
            f"No encontré ningún experimento TERMINADO con resultado{pista}.\n"
            f"¿Ya corriste 'python main.py' para ese experimento? "
            f"(revisá el estado con Scripts/resumen_tiempos.py o consultando la BD)"
        )

    id_exp, nombre_instancia, estado, fitness, solucion_texto = row
    if solucion_texto is None:
        raise SystemExit(
            f"El experimento #{id_exp} ({nombre_instancia}) está en estado "
            f"'{estado}' pero todavía no tiene resultado guardado."
        )

    vector = np.array(ast.literal_eval(solucion_texto), dtype=float)
    return id_exp, nombre_instancia, fitness, vector


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--instancia", default=None, help="Nombre de instancia (ej. he01, colegio_real). Si se omite, usa --id o el último experimento terminado.")
    parser.add_argument("--id", type=int, default=None, dest="id_experimento", help="id_experimento puntual de la tabla 'experimentos'.")
    parser.add_argument("--salida", default=None, help="Carpeta donde guardar los .txt (por defecto: outputs/horarios/<instancia>/).")
    parser.add_argument("--solo-consola", action="store_true", help="No escribir archivos, solo imprimir en consola.")
    args = parser.parse_args()

    id_exp, nombre_instancia, fitness, vector = buscar_resultado(args.instancia, args.id_experimento)

    ruta_instancia = os.path.join(DIR_INSTANCIAS, f"{nombre_instancia}.json")
    if not os.path.exists(ruta_instancia):
        raise SystemExit(f"No encontré el archivo de instancia '{nombre_instancia}.json' en {DIR_INSTANCIAS}")
    instancia = cargar_instancia_json(ruta_instancia)

    resultado = decodificar(instancia, vector)
    d = resultado.diagnostico

    print("=" * 70)
    print(f" Experimento #{id_exp} - instancia '{nombre_instancia}'")
    print("=" * 70)
    print(f"  Fitness guardado en BD: {fitness}")
    print(f"  Permanencia fisica semanal: {d.perm_fis_min:.0f} min")
    print(f"  Bloques sin ubicar: {d.bloques_sin_ubicar}")
    print(f"  Colaciones docentes incumplidas: {d.colaciones_incumplidas}")
    print(f"  Colaciones estudiantiles incumplidas: {d.colaciones_est_incumplidas}")
    if not d.factible:
        print("  [WARN] Esta solucion NO quedo 100% factible en su momento —")
        print("         igual se arma la grilla, pero revisa los numeros de arriba.")

    if args.solo_consola:
        for nombre in sorted(instancia.docentes):
            print()
            print(vista_docente(instancia, resultado.grilla, resultado.grupo_b, nombre))
        for codigo in sorted(instancia.cursos):
            print()
            print(vista_curso(instancia, resultado.grilla, resultado.grupo_b, codigo))
        return

    salida = args.salida or os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "..", "outputs", "horarios", nombre_instancia)
    )
    dir_docentes = os.path.join(salida, "docentes")
    dir_cursos = os.path.join(salida, "cursos")
    os.makedirs(dir_docentes, exist_ok=True)
    os.makedirs(dir_cursos, exist_ok=True)

    for nombre in sorted(instancia.docentes):
        ruta = os.path.join(dir_docentes, f"{id_exp}_docente_{_nombre_archivo(nombre)}.xlsx")
        exportar_docente_excel(instancia, resultado.grilla, resultado.grupo_b, nombre, ruta)

    for codigo in sorted(instancia.cursos):
        ruta = os.path.join(dir_cursos, f"{id_exp}_curso_{_nombre_archivo(codigo)}.xlsx")
        exportar_curso_excel(instancia, resultado.grilla, resultado.grupo_b, codigo, ruta)

    print(f"\nEscrito: {len(instancia.docentes)} archivo(s) de docentes + "
          f"{len(instancia.cursos)} archivo(s) de cursos (.xlsx, corrida #{id_exp}) en:")
    print(f"  {salida}")


if __name__ == "__main__":
    main()
