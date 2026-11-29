"""
Localizador: dada una posición (lat, lon) o (x, y), regresa el vértice del grafo más cercano
usando el árbol KD. Es la función que la persona B y el componente 3 usan.

    loc = Localizador(G)
    nodo, distancia_m = loc.vertice_cercano(lat, lon)
"""
import sys
import time
from base import puntos_del_grafo, latlon_a_plano
from kdtree import construir, mas_cercano

sys.setrecursionlimit(10000)


class Localizador:
    def __init__(self, G):
        self.G = G
        self.puntos = puntos_del_grafo(G)
        t0 = time.perf_counter()
        self.raiz = construir(self.puntos)
        self.t_construccion = time.perf_counter() - t0      # segundos

    def vertice_cercano_xy(self, x, y):
        punto, dist = mas_cercano(self.raiz, (x, y))
        return punto[2], dist

    def vertice_cercano(self, lat, lon):
        return self.vertice_cercano_xy(*latlon_a_plano(self.G, lat, lon))
