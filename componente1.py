"""
Componente 1: búsqueda optimizada de vértices con árbol KD.

1. Construye el árbol KD con todos los vértices y mide cuánto tarda.
2. Para 20 ubicaciones (lat, lon) busca el vértice más cercano con el árbol
   y con búsqueda exhaustiva, y compara tiempos.
3. Verifica que los dos métodos encuentren el mismo vértice.

Resultados: resultados/componente1_busquedas.csv y resultados/componente1_resumen.txt
"""
import csv
import os
import time
from base import obtener_grafo, latlon_a_plano, RESULTADOS
from localizador import Localizador
from kdtree import mas_cercano, exhaustiva
from ubicaciones import obtener_ubicaciones

REPETICIONES = 5     # cada búsqueda se repite y se promedia (los tiempos tan chicos varían mucho)


def medir(funcion, *args):
    t0 = time.perf_counter()
    for _ in range(REPETICIONES):
        r = funcion(*args)
    return r, (time.perf_counter() - t0) / REPETICIONES * 1000   # ms


def main():
    G = obtener_grafo()
    loc = Localizador(G)
    n = len(loc.puntos)
    lugares = obtener_ubicaciones(G)

    filas = []
    for nombre, lat, lon in lugares:
        obj = latlon_a_plano(G, lat, lon)
        (p_kd, d_kd), t_kd = medir(mas_cercano, loc.raiz, obj)
        (p_ex, d_ex), t_ex = medir(exhaustiva, loc.puntos, obj)
        filas.append([nombre, lat, lon, p_kd[2], round(d_kd, 2), round(t_kd, 4), round(t_ex, 4),
                      'sí' if abs(d_kd - d_ex) < 1e-6 else 'NO'])

    with open(os.path.join(RESULTADOS, 'componente1_busquedas.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['lugar', 'lat', 'lon', 'vertice', 'distancia_m', 't_kd_ms', 't_exhaustiva_ms', 'mismo_resultado'])
        w.writerows(filas)

    prom_kd = sum(r[5] for r in filas) / len(filas)
    prom_ex = sum(r[6] for r in filas) / len(filas)
    resumen = (
        f'Vértices en el grafo: {n}\n'
        f'Tiempo de construcción del árbol KD: {loc.t_construccion:.4f} s\n'
        f'Búsquedas: {len(filas)} ubicaciones, {REPETICIONES} repeticiones cada una\n'
        f'Tiempo promedio con árbol KD: {prom_kd:.4f} ms\n'
        f'Tiempo promedio exhaustiva: {prom_ex:.4f} ms\n'
        f'El árbol KD fue {prom_ex / prom_kd:.1f} veces más rápido\n'
        f'¿Mismo vértice en todas?: {"sí" if all(r[7] == "sí" for r in filas) else "NO"}\n'
        f'Búsquedas para amortizar la construcción: '
        f'{loc.t_construccion * 1000 / max(prom_ex - prom_kd, 1e-9):.0f}\n'
    )
    with open(os.path.join(RESULTADOS, 'componente1_resumen.txt'), 'w', encoding='utf-8') as f:
        f.write(resumen)

    print(f'{"Lugar":32} {"Vértice":>12} {"KD (ms)":>9} {"Exh. (ms)":>10} {"dist (m)":>9} {"¿igual?":>8}')
    for r in filas:
        print(f'{r[0][:32]:32} {r[3]:>12} {r[5]:>9.4f} {r[6]:>10.4f} {r[4]:>9.1f} {r[7]:>8}')
    print('\n' + resumen)


if __name__ == '__main__':
    main()
