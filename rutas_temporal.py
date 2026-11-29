import math
from simpleai.search import SearchProblem, astar
from base import peso

ALGORITMOS = ['A*']


class ProblemaRuta(SearchProblem):
    def __init__(self, G, origen, destino):
        self.G = G
        self.destino = destino
        super().__init__(initial_state=origen)

    def actions(self, s):
        return list(self.G.successors(s))

    def result(self, s, a):
        return a

    def is_goal(self, s):
        return s == self.destino

    def cost(self, s, a, s2):
        return peso(self.G, s, s2)

    def heuristic(self, s):
        G, d = self.G, self.destino
        return math.hypot(G.nodes[s]['x'] - G.nodes[d]['x'], G.nodes[s]['y'] - G.nodes[d]['y'])


def ruta(G, origen, destino, algoritmo='A*'):
    r = astar(ProblemaRuta(G, origen, destino), graph_search=True)
    return [estado for _, estado in r.path()] if r else None
