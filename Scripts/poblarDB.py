"""
poblarDB.py - Sistema integrado con experiments_config.json

Lee experiments_config.json y, para cada dominio registrado que esté
habilitado, encola en la base de datos un experimento por cada
combinación de instancia x metaheurística x binarización (DS_actions).
"""

import os
import sys

# Ver main.py: nombres/etiquetas con tildes o "·" revientan con
# UnicodeEncodeError en consolas Windows no-UTF8 si no se fuerza esto.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

# Permite ejecutar este script directamente (python Scripts/poblarDB.py)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
    sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

from bd.sqlite import BD
from util.log import resumen_experimentos
from util.util import cargar_configuracion
from Scripts.crearBD import crear_BD

# Cargar configuración desde JSON
config = cargar_configuracion("util/json/experiments_config.json")

bd = BD()
dimensiones_cache = {}

if __name__ == "__main__":
    crear_BD()


# ========== FUNCIONES DE UTILIDAD ==========


def obtener_dimensiones(instance, problema):
    """Obtiene dimensiones para instancias de dominios con archivo de instancia.

    Genérico vía Domain Registry (entry.instance_dir). Actualmente ningún
    dominio registrado define instance_dir, así que retorna "-" hasta que
    se implemente un dominio nuevo con su propia convención de archivo.
    """
    if (instance, problema) in dimensiones_cache:
        return dimensiones_cache[(instance, problema)]

    return "-"


def imprimir_tabla_configuracion_problemas(problemas_activos):
    """Muestra la configuración de binarizaciones de cada problema activo como una tabla de ancho 100."""
    if not problemas_activos:
        print("No hay problemas activos.")
        return

    bases = config.get("DS_actions", [])
    texto_bases = str(bases) if bases else "(sin binarizar — dominio continuo)"
    total = len(bases) if bases else 1

    SEP = "-" * 100
    print(SEP)
    print(f"{'Problema':<10} {'Binarizaciones (DS_actions)':<40} {'Total':<10}")
    print(SEP)
    for problema in problemas_activos:
        print(f"{problema:<10} {texto_bases:<40} {total:<10}")
    print(SEP)


# ========== FUNCIONES DE INSERCIÓN ==========


def crear_data_experimento(
    instancia,
    dim,
    mh,
    binarizacion,
    iteraciones,
    poblacion,
    extra_params,
    problemaActual,
    max_fe=None,
    modo_terminacion="iter",
):
    """Crea diccionario de datos para un experimento."""
    modo = (modo_terminacion or "iter").lower()
    param_parts = [f"pop:{poblacion}"]

    if modo in ("iter", "both"):
        param_parts.insert(0, f"iter:{iteraciones}")
    if modo in ("fe", "both") and max_fe is not None:
        param_parts.append(f"max_fe:{max_fe}")

    param_base = ",".join(param_parts)

    return {
        "experimento": f"{instancia[1]}",
        "MH": mh,
        "binarizacion": binarizacion if binarizacion else "N/A",
        "paramMH": f"{param_base}{extra_params}",
        "ML": "",
        "paramML": "",
        "ML_FS": "",
        "paramML_FS": "",
        "estado": "pendiente",
    }


def crear_resumen_log(
    instancia,
    dim,
    mh,
    binarizacion,
    iteraciones,
    poblacion,
    extra_params,
    problemaActual,
    num_experimentos=1,
    max_fe=None,
    modo_terminacion="iter",
):
    """Crea entrada de log para resumen."""
    dimensiones_instancia = obtener_dimensiones(instancia[1], problemaActual)
    return {
        "Problema": problemaActual,
        "Instancia": instancia[1],
        "Dimensión": dimensiones_instancia if dimensiones_instancia != "-" else dim,
        "MH": mh,
        "Modo Terminación": modo_terminacion,
        "Iteraciones": iteraciones,
        "Max FE": max_fe if max_fe is not None else "-",
        "Población": poblacion,
        "Binarización": binarizacion if binarizacion else "N/A",
        "Extra Params": extra_params,
        "Total Experimentos": num_experimentos,
    }


def insertar_experimentos(
    instancias,
    dimensiones,
    mhs,
    num_experimentos,
    iteraciones,
    poblacion,
    problemaActual,
    extra_params="",
    max_fe=None,
    modo_terminacion="iter",
):
    """Inserta experimentos en la base de datos (versión optimizada con batch)."""
    global cantidad, log_resumen, _batch_valores

    # Dominios continuos (sin binarización, ej. HORARIOS_ESCOLARES) dejan
    # DS_actions en [] a propósito. Si se itera esa lista vacía tal cual,
    # el loop de abajo nunca corre ni una vez y no se inserta NADA — se
    # usa [None] para forzar una sola pasada sin binarización.
    binarizaciones = config["DS_actions"] or [None]

    for instancia in instancias:
        for dim in dimensiones:
            for mh in mhs:
                for binarizacion in binarizaciones:
                    data = crear_data_experimento(
                        instancia,
                        dim,
                        mh,
                        binarizacion,
                        iteraciones,
                        poblacion,
                        extra_params,
                        problemaActual,
                        max_fe=max_fe,
                        modo_terminacion=modo_terminacion,
                    )

                    batch_id = data.get("batch_id") if isinstance(data, dict) else None
                    fila = (
                        str(data["experimento"]),
                        str(data["MH"]),
                        str(data["binarizacion"]),
                        str(data["paramMH"]),
                        str(data["ML"]),
                        str(data["paramML"]),
                        str(data["ML_FS"]),
                        str(data["paramML_FS"]),
                        str(data["estado"]),
                        instancia[0],
                        batch_id,
                        None,
                        None,
                    )
                    # Agregar la misma fila N veces (num_experimentos corridas)
                    _batch_valores.extend([fila] * num_experimentos)
                    cantidad += num_experimentos
                    log_resumen.append(
                        crear_resumen_log(
                            instancia,
                            dim,
                            mh,
                            binarizacion,
                            iteraciones,
                            poblacion,
                            extra_params,
                            problemaActual,
                            num_experimentos,
                            max_fe=max_fe,
                            modo_terminacion=modo_terminacion,
                        )
                    )


def agregar_experimentos():
    """
    Agrega experimentos según configuración JSON.
    Itera los dominios registrados en el Domain Registry en vez de
    hardcodear listas de problemas.
    """
    from solver.domain_managers.registry import get_all as get_all_domains

    # Configuración global de terminación (aplica a todos los problemas)
    exp_cfg = config.get("experimentos", {})
    modo_terminacion_global = exp_cfg.get("modo_terminacion", "iter")
    max_fe_global = exp_cfg.get("max_fe", exp_cfg.get("fe"))

    if modo_terminacion_global not in ("iter", "fe", "both"):
        raise ValueError(
            "experimentos.modo_terminacion debe ser 'iter', 'fe' o 'both'."
        )
    if modo_terminacion_global in ("fe", "both") and max_fe_global is None:
        raise ValueError(
            "modo_terminacion global en 'fe'/'both' requiere experiments.max_fe (o fe)."
        )

    # Iterar todos los dominios registrados (dimensiones por función, no por archivo)
    for domain_type, entry in get_all_domains().items():
        config_key = entry.config_key

        if not config.get(config_key, False):
            continue

        instancias_clave = config.get("instancias", {}).get(domain_type)

        if not instancias_clave:
            print(f"[INFO] No hay instancias configuradas para {domain_type}")
            continue

        instancias = bd.obtenerInstancias(instancias_clave)
        iteraciones = config["experimentos"][domain_type]["iteraciones"]
        poblacion = config["experimentos"][domain_type]["poblacion"]
        num_experimentos = config["experimentos"][domain_type]["num_experimentos"]

        for instancia in instancias:
            extra_params = entry.default_extra_params
            insertar_experimentos(
                [instancia],
                [1],
                config["mhs"],
                num_experimentos,
                iteraciones,
                poblacion,
                problemaActual=domain_type,
                extra_params=extra_params,
                max_fe=max_fe_global,
                modo_terminacion=modo_terminacion_global,
            )


# ========== MAIN ==========

if __name__ == "__main__":
    # Auto-registrar dominios
    from solver.domain_managers import ensure_registered

    ensure_registered()
    from solver.domain_managers.registry import get_all as get_all_domains

    log_resumen = []
    cantidad = 0
    _batch_valores = []  # Buffer de filas para inserción batch

    W = 100
    SEP = "-" * W

    print(f"\n{'SISTEMA DE EXPERIMENTOS - POBLAR BASE DE DATOS':^{W}}")
    print(SEP)

    # ── Configuración Global ──
    problemas_activos = [
        dtype
        for dtype, entry in get_all_domains().items()
        if config.get(entry.config_key, False)
    ]

    print(f"{'Parámetro':<30} {'Valor':<70}")
    print(SEP)
    print(f"{'Problemas activos':<30} {', '.join(problemas_activos) if problemas_activos else 'Ninguno':<70}")
    print(f"{'Metaheurísticas':<30} {str(config['mhs']):<70}")
    print(SEP)

    # ── Configuración por Problema ──
    print(f"\n{'CONFIGURACIÓN POR PROBLEMA':^{W}}")
    imprimir_tabla_configuracion_problemas(problemas_activos)

    # ── Inserción ──
    import time

    t0 = time.perf_counter()

    with bd:
        agregar_experimentos()

        # Inserción batch: un solo executemany + commit para TODOS los experimentos
        if _batch_valores:
            bd.getCursor().executemany(
                """INSERT INTO experimentos (
                       experimento, MH, binarizacion, paramMH, ML, paramML, ML_FS, paramML_FS,
                       estado, fk_id_instancia, batch_id, ts_inicio, ts_fin
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                _batch_valores,
            )
            bd.commit()

    t1 = time.perf_counter()

    print(f"\n{'INSERCIÓN EN BASE DE DATOS':^{W}}")
    print(SEP)
    print(f"{'Experimentos insertados':<30} {cantidad:<70}")
    print(f"{'Tiempo de inserción':<30} {f'{t1 - t0:.3f}s':<70}")
    print(SEP)

    # ── Resumen Detallado ──
    print(f"\n{'RESUMEN DETALLADO DE EXPERIMENTOS':^{W}}")
    resumen_experimentos(log_resumen, cantidad)

