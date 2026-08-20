# Metaheuristics/imports.py

# --- Importaciones de las implementaciones

from .Codes.SBOA import iterarSBOA

# --- Diccionario central de metaheurísticas

metaheuristics = {
    "SBOA": iterarSBOA,
}

# --- Mapa de argumentos requeridos (MH_ARG_MAP) ---

MH_ARG_MAP = {
    # Clave MH: (Tupla de argumentos proporcionados por el usuario)
    'SBOA':  ('maxIter', 'iter', 'dim', 'population', 'fitness', 'best', 'fo'),
}
