import math
import time

from simpleai.search import (SearchProblem, breadth_first, depth_first, uniform_cost,
                             iterative_limited_depth_first, greedy, astar)
from simpleai.search.utils import BoundedPriorityQueue

from base import peso, longitud_ruta

ALGORITMOS = ['BFS', 'DFS', 'UCS', 'IDDFS', 'Bidireccional', 'Primero el mejor', 'A*']

# Segundos máximos por búsqueda. 
LIMITE_POR_DEFECTO = 60


class TiempoAgotado(Exception):
    """Se lanza cuando una búsqueda pasa su límite de tiempo."""


class ProblemaRuta(SearchProblem):
    """Problema de búsqueda: ir del vértice origen al vértice destino.

    Estado: un vértice del grafo.
    Acciones: moverse a un vértice sucesor (respeta el sentido de las calles).
    Resultado: el vértice al que se llegó.
    Objetivo: estar en el destino.
    Costo: longitud de la calle en metros.
    Heurística: distancia en línea recta al destino (nunca sobreestima).
    """

    def __init__(self, G, origen, destino, limite_s=None):
        self.G = G
        self.destino = destino
        self.expandidos = 0
        self.fin = time.perf_counter() + limite_s if limite_s else None
        super().__init__(initial_state=origen)

    def actions(self, s):
        # Todas las estrategias llaman a actions() al expandir un vértice: aquí
        # contamos expansiones y revisamos el límite de tiempo.
        self.expandidos += 1
        if self.fin is not None and time.perf_counter() > self.fin:
            raise TiempoAgotado()
        return list(self.G.successors(s))

    def result(self, s, a):
        return a

    def is_goal(self, s):
        return s == self.destino

    def cost(self, s, a, s2):
        return peso(self.G, s, s2)

    def heuristic(self, s):
        a, b = self.G.nodes[s], self.G.nodes[self.destino]
        return math.hypot(a['x'] - b['x'], a['y'] - b['y'])


class ProblemaRutaInversa(ProblemaRuta):
    """El mismo mapa recorrido al revés, para la mitad 'desde el destino'.

    Se avanza por las aristas en sentido contrario (predecesores), así que el
    costo de ir de s a s2 es la calle real s2 -> s.
    """

    def actions(self, s):
        self.expandidos += 1
        if self.fin is not None and time.perf_counter() > self.fin:
            raise TiempoAgotado()
        return list(self.G.predecessors(s))

    def cost(self, s, a, s2):
        return peso(self.G, s2, s)


def ucs_bidireccional(ida, vuelta):
    """Búsqueda de costo uniforme desde los dos extremos a la vez.

    ida:    ProblemaRuta del origen hacia el destino.
    vuelta: ProblemaRutaInversa del destino hacia el origen.
    Cada lado expande siempre su vértice más barato. Cuando un lado alcanza un
    vértice que el otro ya vio, hay una ruta candidata. Se detiene cuando
    (menor costo en la frontera de ida) + (menor costo en la de vuelta) ya no
    puede mejorar la mejor ruta candidata: así la ruta es la más corta.
    """
    lados = (ida, vuelta)
    if ida.initial_state == vuelta.initial_state:
        return [ida.initial_state]

    costo = ({ida.initial_state: 0.0}, {vuelta.initial_state: 0.0})
    padre = ({ida.initial_state: None}, {vuelta.initial_state: None})
    frontera = (BoundedPriorityQueue(), BoundedPriorityQueue())
    frontera[0].append((0.0, ida.initial_state))
    frontera[1].append((0.0, vuelta.initial_state))
    cerrados = (set(), set())
    mejor, encuentro = math.inf, None

    while len(frontera[0]) and len(frontera[1]):
        # frontera[i][0] es el elemento más barato de esa cola de prioridad
        if frontera[0][0][0] + frontera[1][0][0] >= mejor:
            break
        i = 0 if frontera[0][0][0] <= frontera[1][0][0] else 1
        otro = 1 - i
        g, s = frontera[i].pop()
        if s in cerrados[i]:
            continue  # copia vieja en la cola; ya se expandió con menor costo
        cerrados[i].add(s)
        p = lados[i]
        for a in p.actions(s):
            s2 = p.result(s, a)
            g2 = g + p.cost(s, a, s2)
            if g2 < costo[i].get(s2, math.inf):
                costo[i][s2] = g2
                padre[i][s2] = s
                frontera[i].append((g2, s2))
            if s2 in costo[otro] and costo[i][s2] + costo[otro][s2] < mejor:
                mejor = costo[i][s2] + costo[otro][s2]
                encuentro = s2

    if encuentro is None:
        return None
    # Mitad 1: del encuentro hacia atrás hasta el origen, luego se invierte.
    mitad1, n = [], encuentro
    while n is not None:
        mitad1.append(n)
        n = padre[0][n]
    mitad1.reverse()
    # Mitad 2: del encuentro hacia el destino siguiendo los padres de la vuelta.
    mitad2, n = [], padre[1][encuentro]
    while n is not None:
        mitad2.append(n)
        n = padre[1][n]
    return mitad1 + mitad2


_SIMPLEAI = {
    'BFS': breadth_first,
    'DFS': depth_first,
    'UCS': uniform_cost,
    'IDDFS': iterative_limited_depth_first,
    'Primero el mejor': greedy,
    'A*': astar,
}


def buscar(G, origen, destino, algoritmo='A*', limite_s=LIMITE_POR_DEFECTO):
    """Corre un algoritmo y regresa la ruta con sus métricas.

    estado: 'ok', 'sin ruta' o 'tiempo agotado'.
    """
    if algoritmo not in ALGORITMOS:
        raise ValueError(f'Algoritmo desconocido: {algoritmo}. Opciones: {ALGORITMOS}')

    problema = ProblemaRuta(G, origen, destino, limite_s)
    vuelta = None
    t0 = time.perf_counter()
    try:
        if algoritmo == 'Bidireccional':
            vuelta = ProblemaRutaInversa(G, destino, origen, limite_s)
            camino = ucs_bidireccional(problema, vuelta)
        else:
            # graph_search=True: no repetir vértices ya visitados. Sin esto, en un
            # mapa con ciclos la búsqueda no termina.
            nodo = _SIMPLEAI[algoritmo](problema, graph_search=True)
            camino = [estado for _, estado in nodo.path()] if nodo else None
        estado = 'ok' if camino else 'sin ruta'
    except TiempoAgotado:
        camino, estado = None, 'tiempo agotado'
    t = time.perf_counter() - t0

    return {
        'algoritmo': algoritmo,
        'estado': estado,
        'ruta': camino,
        'metros': longitud_ruta(G, camino) if camino else None,
        'vertices': len(camino) if camino else None,
        'expandidos': problema.expandidos + (vuelta.expandidos if vuelta else 0),
        'segundos': t,
    }


def ruta(G, origen, destino, algoritmo='A*', limite_s=LIMITE_POR_DEFECTO):
    """Interfaz común del proyecto: regresa [origen, ..., destino] o None."""
    return buscar(G, origen, destino, algoritmo, limite_s)['ruta']
