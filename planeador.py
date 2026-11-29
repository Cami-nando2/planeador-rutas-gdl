try:
    from rutas import ruta, ALGORITMOS
    ORIGEN = 'rutas.py (persona B)'
except ImportError:
    from rutas_temporal import ruta, ALGORITMOS
    ORIGEN = 'rutas_temporal.py (A* con SimpleAI, provisional)'

ALGORITMO_POR_DEFECTO = 'A*' if 'A*' in ALGORITMOS else ALGORITMOS[0]
