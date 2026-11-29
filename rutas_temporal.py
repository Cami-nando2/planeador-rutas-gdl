"""
ARCHIVO TEMPORAL. Solo sirve para que el componente 3 y la interfaz funcionen
mientras la persona B termina rutas.py.

Cuando exista rutas.py con la misma interfaz:
    ALGORITMOS = [...]                                   # nombres de los algoritmos
    ruta(G, origen, destino, algoritmo='A*') -> [nodos] o None
el proyecto lo usa automáticamente (ver planeador.py) y este archivo se puede borrar.

Implementación propia (no usa networkx ni las rutas de OSMnx, como pide el profe).
"""
import heapq
import math
from base import peso

ALGORITMOS = ['A*']


def _h(G, a, b):
    """Heurística: distancia en línea recta (admisible: ninguna calle es más corta que eso)."""
    return math.hypot(G.nodes[a]['x'] - G.nodes[b]['x'], G.nodes[a]['y'] - G.nodes[b]['y'])


def ruta(G, origen, destino, algoritmo='A*'):
    frontera = [(_h(G, origen, destino), 0.0, origen)]
    g = {origen: 0.0}
    padre = {origen: None}
    explorado = set()
    while frontera:
        _, gn, n = heapq.heappop(frontera)
        if n in explorado:
            continue
        if n == destino:
            camino = []
            while n is not None:
                camino.append(n)
                n = padre[n]
            return camino[::-1]
        explorado.add(n)
        for s in G.successors(n):
            ng = gn + peso(G, n, s)
            if ng < g.get(s, math.inf):
                g[s], padre[s] = ng, n
                heapq.heappush(frontera, (ng + _h(G, s, destino), ng, s))
    return None
