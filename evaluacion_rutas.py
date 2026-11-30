import csv
import math
import os
import random
import statistics
import sys
import time

from base import obtener_grafo, RESULTADOS
from rutas import ALGORITMOS, buscar

SEMILLA = 2026            # misma semilla = mismas parejas cada vez que se corre
LIMITE_S = 60             # segundos max por corrida
OBLIGATORIAS = 5
EXTRA = 30
REPETICIONES = 3          # se repite y se toma la mediana, si la corrida tarda < 1 s
RANGOS = [('< 1 km', 0, 1000), ('1-5 km', 1000, 5000), ('> 5 km', 5000, math.inf)]

ARCH_PAREJAS = os.path.join(RESULTADOS, 'rutas_parejas.csv')
ARCH_CORRIDAS = os.path.join(RESULTADOS, 'rutas_corridas.csv')
COLUMNAS = ['grupo', 'rango', 'pareja', 'origen', 'destino', 'dist_recta_m', 'algoritmo', 'estado',
            'tiempo_ms', 'metros', 'optimo_m', 'exceso_pct', 'vertices', 'expandidos']


def recta(G, a, b):
    return math.hypot(G.nodes[a]['x'] - G.nodes[b]['x'], G.nodes[a]['y'] - G.nodes[b]['y'])


def medir(G, a, b, algoritmo):
    """Corre una vez; si fue rápido, repite y se queda con la mediana del tiempo."""
    r = buscar(G, a, b, algoritmo, LIMITE_S)
    tiempos = [r['segundos']]
    if r['estado'] == 'ok' and r['segundos'] < 1:
        for _ in range(REPETICIONES - 1):
            tiempos.append(buscar(G, a, b, algoritmo, LIMITE_S)['segundos'])
    r['segundos'] = statistics.median(tiempos)
    return r


def elegir_pareja(G, nodos, rng, minimo, maximo, usadas):
    """Pareja al azar con distancia en línea recta en [minimo, maximo) y con ruta."""
    while True:
        a, b = rng.sample(nodos, 2)
        if (a, b) in usadas or not (minimo <= recta(G, a, b) < maximo):
            continue
        ref = buscar(G, a, b, 'UCS', LIMITE_S)      # confirma que si existe la ruta
        if ref['estado'] == 'ok':
            usadas.add((a, b))
            return a, b, ref['metros']


def main():
    rapida = '--rapida' in sys.argv
    G = obtener_grafo()
    nodos = sorted(G.nodes)
    rng = random.Random(SEMILLA)
    usadas = set()

    parejas = []
    for rango, lo, hi in RANGOS:
        for k in range(OBLIGATORIAS + EXTRA):
            a, b, optimo = elegir_pareja(G, nodos, rng, lo, hi, usadas)
            grupo = 'obligatoria' if k < OBLIGATORIAS else 'extra'
            parejas.append((grupo, rango, k + 1, a, b, recta(G, a, b), optimo))
    if rapida:
        parejas = [p for p in parejas if p[0] == 'obligatoria']

    with open(ARCH_PAREJAS, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['grupo', 'rango', 'pareja', 'origen', 'destino', 'dist_recta_m', 'optimo_m'])
        for p in parejas:
            w.writerow(list(p[:5]) + [round(p[5], 1), round(p[6], 1)])

    total = len(parejas) * len(ALGORITMOS)
    print(f'{len(parejas)} parejas x {len(ALGORITMOS)} algoritmos = {total} corridas '
          f'(límite {LIMITE_S} s por corrida)')
    hechas, t_inicio = 0, time.perf_counter()
    with open(ARCH_CORRIDAS, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(COLUMNAS)
        for grupo, rango, k, a, b, d, optimo in parejas:
            for alg in ALGORITMOS:
                r = medir(G, a, b, alg)
                exceso = (r['metros'] / optimo - 1) * 100 if r['metros'] else ''
                w.writerow([grupo, rango, k, a, b, round(d, 1), alg, r['estado'],
                            round(r['segundos'] * 1000, 3), round(r['metros'], 1) if r['metros'] else '',
                            round(optimo, 1), round(exceso, 2) if exceso != '' else '',
                            r['vertices'] or '', r['expandidos']])
                f.flush()
                hechas += 1
                print(f'[{hechas:>3}/{total}] {rango:7} #{k:<2} {alg:17} {r["estado"]:15} '
                      f'{r["segundos"] * 1000:10.1f} ms  '
                      f'{(r["metros"] or 0) / 1000:7.2f} km  (óptimo {optimo / 1000:.2f} km)')
    print(f'\nListo en {(time.perf_counter() - t_inicio) / 60:.1f} min. Resultados en {ARCH_CORRIDAS}')
    print('Ahora corre: python graficas_rutas.py')


if __name__ == '__main__':
    main()
