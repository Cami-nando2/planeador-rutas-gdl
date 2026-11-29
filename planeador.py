"""
Punto único de conexión con el planeador de rutas de la persona B.

Si existe rutas.py, se usa ese. Si no, se usa rutas_temporal.py.
Así el resto del código nunca tiene que cambiar.
"""
try:
    from rutas import ruta, ALGORITMOS
    ORIGEN = 'rutas.py (persona B)'
except ImportError:
    from rutas_temporal import ruta, ALGORITMOS
    ORIGEN = 'rutas_temporal.py (A* provisional)'

ALGORITMO_POR_DEFECTO = 'A*' if 'A*' in ALGORITMOS else ALGORITMOS[0]
