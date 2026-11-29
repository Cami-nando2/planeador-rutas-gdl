class Nodo:
    __slots__ = ('punto', 'eje', 'izq', 'der')

    def __init__(self, punto, eje, izq, der):
        self.punto = punto
        self.eje = eje
        self.izq = izq
        self.der = der


def construir(puntos, profundidad=0):
    if not puntos:
        return None
    eje = profundidad % 2
    puntos = sorted(puntos, key=lambda p: p[eje])
    m = len(puntos) // 2
    return Nodo(puntos[m], eje,
                construir(puntos[:m], profundidad + 1),
                construir(puntos[m + 1:], profundidad + 1))


def mas_cercano(raiz, objetivo):
    mejor = [None, float('inf')]

    def visitar(nodo):
        if nodo is None:
            return
        x, y = nodo.punto[0], nodo.punto[1]
        d2 = (x - objetivo[0]) ** 2 + (y - objetivo[1]) ** 2
        if d2 < mejor[1]:
            mejor[0], mejor[1] = nodo.punto, d2

        diff = objetivo[nodo.eje] - nodo.punto[nodo.eje]
        cerca, lejos = (nodo.izq, nodo.der) if diff <= 0 else (nodo.der, nodo.izq)

        visitar(cerca)
        if diff ** 2 < mejor[1]:
            visitar(lejos)

    visitar(raiz)
    return mejor[0], mejor[1] ** 0.5


def exhaustiva(puntos, objetivo):
    mejor, mejor_d2 = None, float('inf')
    for p in puntos:
        d2 = (p[0] - objetivo[0]) ** 2 + (p[1] - objetivo[1]) ** 2
        if d2 < mejor_d2:
            mejor, mejor_d2 = p, d2
    return mejor, mejor_d2 ** 0.5
