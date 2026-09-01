# Metaheuristics/imports.py

# --- Importaciones de las implementaciones

from .Codes.DOA import iterarDOA
from .Codes.GWO import iterarGWO
from .Codes.PSO import iterarPSO
from .Codes.SBOA import iterarSBOA
from .Codes.WOA import iterarWOA

# --- Diccionario central de metaheurísticas

metaheuristics = {
    "DOA": iterarDOA,
    "GWO": iterarGWO,
    "PSO": iterarPSO,
    "SBOA": iterarSBOA,
    "WOA": iterarWOA,
}

# --- Mapa de argumentos requeridos (MH_ARG_MAP) ---

MH_ARG_MAP = {
    # Clave MH: (Tupla de argumentos proporcionados por el usuario)
    
    # D
    'DOA':  ('maxIter', 'iter', 'dim', 'population', 'best', 'fo', 'lb', 'ub'),

    # G    
    'GWO':   ('maxIter', 'iter', 'dim', 'population', 'fitness', 'objective_type'),

    # P
    'PSO':   ('maxIter', 'iter', 'dim', 'population', 'best', 'pBest', 'vel', 'ub0'),
    
    # S
    'SBOA':  ('maxIter', 'iter', 'dim', 'population', 'fitness', 'best', 'fo'),

    # W
    'WOA':   ('maxIter', 'iter', 'dim', 'population', 'best'),
}
