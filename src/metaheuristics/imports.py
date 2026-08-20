# Metaheuristics/imports.py

# --- Importaciones de las implementaciones

from .Codes.DOA import iterarDOA
from .Codes.SBOA import iterarSBOA

# --- Diccionario central de metaheurísticas

metaheuristics = {
    "DOA": iterarDOA,
    "SBOA": iterarSBOA,
}

# --- Mapa de argumentos requeridos (MH_ARG_MAP) ---

MH_ARG_MAP = {
    # Clave MH: (Tupla de argumentos proporcionados por el usuario)
    
    #D
    'DOA':  ('maxIter', 'iter', 'dim', 'population', 'best', 'fo', 'lb', 'ub'),
    #S
    'SBOA':  ('maxIter', 'iter', 'dim', 'population', 'fitness', 'best', 'fo'),
}
