"""
Árbol KD en 2 dimensiones, implementado a mano (sin scipy).

Cada punto es una tupla (x, y, id).
Cada nodo del árbol guarda UN punto (el de la mediana) y el eje con el que se dividió:
  eje 0 = se divide por x (línea vertical)
  eje 1 = se divide por y (línea horizontal)
Los ejes se alternan con la profundidad: x, y, x, y, ...
"""


class Nodo:
    __slots__ = ('punto', 'eje', 'izq', 'der')

    def __init__(self, punto, eje, izq, der):
        self.punto = punto   # (x, y, id)
        self.eje = eje       # 0 o 1
        self.izq = izq       # subárbol con valores menores o iguales en ese eje
        self.der = der       # subárbol con valores mayores o iguales en ese eje


def construir(puntos, profundidad=0):
    """Construye el árbol KD de forma recursiva y regresa la raíz (o None si no hay puntos)."""
    if not puntos:                                        # caso base
        return None
    eje = profundidad % 2                                 # alterna x, y, x, y...
    puntos = sorted(puntos, key=lambda p: p[eje])         # ordena por el eje actual
    m = len(puntos) // 2                                  # posición de la mediana
    return Nodo(puntos[m], eje,
                construir(puntos[:m], profundidad + 1),      # antes de la mediana
                construir(puntos[m + 1:], profundidad + 1))  # después de la mediana


def mas_cercano(raiz, objetivo):
    """
    Busca el punto del árbol más cercano a objetivo = (x, y).
    Regresa (punto, distancia).
    """
    mejor = [None, float('inf')]          # [punto, distancia al cuadrado]

    def visitar(nodo):
        if nodo is None:
            return
        x, y = nodo.punto[0], nodo.punto[1]
        d2 = (x - objetivo[0]) ** 2 + (y - objetivo[1]) ** 2
        if d2 < mejor[1]:
            mejor[0], mejor[1] = nodo.punto, d2

        # ¿De qué lado de la línea de corte cae el objetivo?
        diff = objetivo[nodo.eje] - nodo.punto[nodo.eje]
        cerca, lejos = (nodo.izq, nodo.der) if diff <= 0 else (nodo.der, nodo.izq)

        visitar(cerca)                    # primero el lado donde está el objetivo
        if diff ** 2 < mejor[1]:          # el otro lado solo si la línea está más cerca
            visitar(lejos)                # que el mejor punto encontrado (si no, se poda)

    visitar(raiz)
    return mejor[0], mejor[1] ** 0.5


def exhaustiva(puntos, objetivo):
    """Búsqueda exhaustiva: revisa TODOS los puntos. Sirve para comparar tiempos."""
    mejor, mejor_d2 = None, float('inf')
    for p in puntos:
        d2 = (p[0] - objetivo[0]) ** 2 + (p[1] - objetivo[1]) ** 2
        if d2 < mejor_d2:
            mejor, mejor_d2 = p, d2
    return mejor, mejor_d2 ** 0.5
