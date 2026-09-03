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
    
    # Generar los Excel de todos los experimentos terminados
    python -m problem.horarios_escolares.generar_horarios --todos
    
    # Generar los Excel de todos los experimentos terminados de una instancia
    python -m problem.horarios_escolares.generar_horarios --instancia he01 --todos
    
    # Imprimir en consola todos los experimentos terminados, sin escribir archivos
    python -m problem.horarios_escolares.generar_horarios --todos --solo-consola 
 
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


def buscar_resultados(instancia_nombre: str = None, id_experimento: int = None, todos: bool = False):
    """Busca experimentos terminados que tengan un resultado guardado
    en la base de datos. Permite filtrar por "instancia_nombre",
    "id_experimento", igualmente puede retornar "todos" los resultados
    si el parámetro es 'True', o el último experimento realizado si es
    'False'. La búsqueda solo toma en cuenta experimentos con estado
    'terminado'. Se retorna una lista de tuplas que contiene los experimentos
    obtenidos con su id_expermiento, el nombre de la instancia, el fitness 
    guardado en la base de datos y el vector de prioridades almacenado 
    en la columna solucion."""
    
    ruta_db = _ruta_db()

    if not os.path.exists(ruta_db):
        raise SystemExit(f"No encontré la base de datos en: {ruta_db}")

    query = """
        SELECT e.id_experimento, e.experimento, e.estado, r.fitness, r.solucion
        FROM experimentos e
        JOIN resultados r ON r.fk_id_experimento = e.id_experimento
        WHERE e.estado = 'terminado'
    """

    params = []

    # Filtro por instancia
    if instancia_nombre is not None:
        query += " AND e.experimento = ?"
        params.append(instancia_nombre)

    # Filtro por experimento puntual
    if id_experimento is not None:
        query += " AND e.id_experimento = ?"
        params.append(id_experimento)

    # Orden / cantidad
    if todos:
        query += " ORDER BY e.id_experimento ASC"
    else:
        query += " ORDER BY e.id_experimento DESC LIMIT 1"

    conn = sqlite3.connect(ruta_db)

    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()

    # No se encontró nada
    if not rows:
        if id_experimento is not None:
            if instancia_nombre is not None:
                raise SystemExit(
                    f"No encontré el experimento #{id_experimento} "
                    f"terminado con resultado para la instancia "
                    f"'{instancia_nombre}'."
                )

            raise SystemExit(
                f"No encontré el experimento #{id_experimento} "
                f"terminado con resultado."
            )

        pista = (
            f" para la instancia '{instancia_nombre}'"
            if instancia_nombre
            else ""
        )

        raise SystemExit(
            f"No encontré ningún experimento TERMINADO "
            f"con resultado{pista}.\n"
            f"¿Ya corriste 'python main.py' para ese experimento?"
        )

    resultados = []

    # Convertir las soluciones guardadas a numpy
    for row in rows:
        (
            id_exp,
            nombre_instancia,
            estado,
            fitness,
            solucion_texto,
        ) = row

        if solucion_texto is None:
            continue

        try:
            vector = np.array(
                ast.literal_eval(solucion_texto),
                dtype=float,
            )
        except (ValueError, SyntaxError, TypeError) as exc:
            raise SystemExit(
                f"La solución del experimento #{id_exp} "
                f"no es válida: {exc}"
            )

        resultados.append(
            (
                id_exp,
                nombre_instancia,
                fitness,
                vector,
            )
        )

    # Todos los registros encontrados carecen de solución válida
    if not resultados:
        raise SystemExit("Los experimentos encontrados no tienen soluciones válidas guardadas.")

    return resultados


def imprimir_diagnostico(id_exp, nombre_instancia, fitness, resultado): 
    """Imprime el diagnóstico de una solución decodificada.""" 
    
    d = resultado.diagnostico 
    
    print() 
    print("=" * 70)
    print( f" Experimento #{id_exp} - instancia '{nombre_instancia}'" ) 
    print("=" * 70)
    print(f" Fitness guardado en BD: {fitness}")
    print(f" Permanencia fisica semanal: {d.perm_fis_min:.0f} min")
    print(f" Bloques sin ubicar: {d.bloques_sin_ubicar}")
    print( f" Colaciones docentes incumplidas: " f"{d.colaciones_incumplidas}" )
    print( f" Colaciones estudiantiles incumplidas: " f"{d.colaciones_est_incumplidas}" )
    
    if not d.factible: 
        print( " [WARN] Esta solucion NO quedo 100% factible en su momento —" ) 
        print( " igual se arma la grilla, " "pero revisa los numeros de arriba." )

def cargar_y_decodificar(id_exp, nombre_instancia, vector):
    """Carga la instancia correspondiente y decodifica el vector
    de prioridades guardado en la BD. Retorna:(instancia, resultado)"""
    
    ruta_instancia = os.path.join(DIR_INSTANCIAS, f"{nombre_instancia}.json")

    if not os.path.exists(ruta_instancia):
        raise FileNotFoundError(
            f"No encontré la instancia "
            f"'{nombre_instancia}.json' en "
            f"{DIR_INSTANCIAS}"
        )

    instancia = cargar_instancia_json(ruta_instancia)

    resultado = decodificar(instancia,vector)
    return instancia, resultado
    
def imprimir_vistas(instancia, resultado):
    """Imprime en consola las vistas de todos los docentes
    y todos los cursos."""
    
    for nombre in sorted(instancia.docentes):
        print()
        print(
            vista_docente(
                instancia,
                resultado.grilla,
                resultado.grupo_b,
                nombre,
            )
        )

    for codigo in sorted(instancia.cursos):
        print()
        print(
            vista_curso(
                instancia,
                resultado.grilla,
                resultado.grupo_b,
                codigo,
            )
        )

def generar_horarios(id_exp, nombre_instancia, instancia, resultado, salida):
    """Genera los archivos Excel de docentes y cursos
    para un experimento ya decodificado."""
    
    dir_docentes = os.path.join(salida,"docentes")
    dir_cursos = os.path.join(salida,"cursos")

    os.makedirs(dir_docentes,exist_ok=True)
    os.makedirs(dir_cursos,exist_ok=True)

    # Horarios de docentes
    for nombre in sorted(instancia.docentes):
        ruta = os.path.join(
            dir_docentes,
            f"{id_exp}_docente_"
            f"{_nombre_archivo(nombre)}.xlsx",
        )

        exportar_docente_excel(
            instancia,
            resultado.grilla,
            resultado.grupo_b,
            nombre,
            ruta,
        )

    # Horarios de cursos
    for codigo in sorted(instancia.cursos):
        ruta = os.path.join(
            dir_cursos,
            f"{id_exp}_curso_"
            f"{_nombre_archivo(codigo)}.xlsx",
        )

        exportar_curso_excel(
            instancia,
            resultado.grilla,
            resultado.grupo_b,
            codigo,
            ruta,
        )

    print(
        f"Experimento #{id_exp} "
        f"({nombre_instancia}) generado."
    )

def procesar_experimento(id_exp, nombre_instancia, fitness, vector, solo_consola=False, salida=None):
    """Procesa un experimento completo:
        1. Carga la instancia.
        2. Decodifica la solución.
        3. Imprime diagnóstico.
        4. Muestra las vistas o genera los Excel.
    Retorna True si el procesamiento terminó correctamente."""
    
    instancia, resultado = cargar_y_decodificar(id_exp, nombre_instancia, vector)
    
    imprimir_diagnostico(id_exp,nombre_instancia,fitness,resultado) # Diagnóstico
    
    if solo_consola: # Solo consola
        imprimir_vistas(instancia, resultado) 
        return True

    generar_horarios(id_exp,nombre_instancia,instancia,resultado,salida) # Generación de Excel
    
    return True

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)

    # Lista de argumentos
    parser.add_argument("--instancia", default=None, help="Nombre de instancia (ej. he01, colegio_real).")
    parser.add_argument("--salida", default=None, help="Carpeta donde guardar los .xlsx (por defecto: outputs/horarios/<instancia>/).")
    parser.add_argument("--solo-consola", action="store_true", help="No escribir archivos, solo imprimir en consola.")

    # Argumentos excluyentes 
    grupo_busqueda = parser.add_mutually_exclusive_group()
    grupo_busqueda.add_argument("--id", type=int, default=None, dest="id_experimento", help="id_experimento puntual de la tabla 'experimentos'.")
    grupo_busqueda.add_argument("--todos", action="store_true", help="Genera los horarios de todos los experimentos terminados.")

    args = parser.parse_args()

    # CASO BÚSQUEDA ÚNICA
    resultados = buscar_resultados(instancia_nombre=args.instancia, id_experimento=args.id_experimento, todos=args.todos,)

    # TODOS LOS EXPERIMENTOS TERMINADOS
    if args.todos:
        salida_base = args.salida or os.path.abspath(os.path.join(os.path.dirname(__file__),"..","..","..","outputs","horarios"))

        procesados = 0
        errores = 0

        for (
            id_exp,
            nombre_instancia,
            fitness,
            vector,
        ) in resultados:

            print()
            print(
                f"Procesando experimento "
                f"#{id_exp} ({nombre_instancia})..."
            )

            # ----------------------------------------------------
            # La salida de cada instancia queda separada
            # ----------------------------------------------------
            salida = os.path.join(salida_base,nombre_instancia)
            
            try:
                procesar_experimento(
                    id_exp=id_exp,
                    nombre_instancia=nombre_instancia,
                    fitness=fitness,
                    vector=vector,
                    solo_consola=args.solo_consola,
                    salida=salida,
                )

                procesados += 1

            except Exception as exc:
                errores += 1

                print()
                print(
                    f"[ERROR] No se pudo procesar "
                    f"el experimento #{id_exp} "
                    f"({nombre_instancia})."
                )
                print(f"        {exc}")
                print(
                    "        Se continúa con el "
                    "siguiente experimento."
                )

        print()
        print("=" * 70)
        print(
            f"Procesados: {procesados} de "
            f"{len(resultados)} experimento(s)."
        )

        if errores:
            print(
                f"Errores: {errores}"
            )

        return

    # UN SOLO EXPERIMENTO
    id_exp, nombre_instancia, fitness, vector = resultados[0]

    # ------------------------------------------------------------
    # Salida
    # ------------------------------------------------------------
    salida = args.salida or os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "..",
            "..",
            "outputs",
            "horarios",
            nombre_instancia,
        )
    )

    procesar_experimento(
        id_exp=id_exp,
        nombre_instancia=nombre_instancia,
        fitness=fitness,
        vector=vector,
        solo_consola=args.solo_consola,
        salida=salida,
    )

    # ------------------------------------------------------------
    # Resumen final
    # ------------------------------------------------------------
    if not args.solo_consola:
        print()
        print(
            f"Escrito el experimento #{id_exp}:"
        )
        print(
            f"  Instancia: {nombre_instancia}"
        )
        print(
            f"  Salida:    {salida}"
        )


if __name__ == "__main__":
    main()

