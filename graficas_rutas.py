import csv
import os
import statistics
from collections import defaultdict

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from base import RESULTADOS
from rutas import ALGORITMOS, LIMITE_POR_DEFECTO

RANGOS = ['< 1 km', '1-5 km', '> 5 km']
OPTIMOS = {'UCS', 'Bidireccional', 'A*'}      # garantizan la ruta más corta en metros
PAREJA_MAPA = 2                                # pareja obligatoria > 5 km que se dibuja en el mapa
AZUL, GRIS = '#257de0', '#9a9a9a'
TEXTO, TEXTO2 = '#191919', '#666666'
plt.rcParams.update({'font.size': 10, 'axes.edgecolor': '#cccccc', 'axes.labelcolor': TEXTO2,
                     'xtick.color': TEXTO2, 'ytick.color': TEXTO, 'axes.spines.top': False,
                     'axes.spines.right': False})


def leer():
    with open(os.path.join(RESULTADOS, 'rutas_corridas.csv'), encoding='utf-8') as f:
        filas = list(csv.DictReader(f))
    for r in filas:
        r['tiempo_ms'] = float(r['tiempo_ms'])
        r['expandidos'] = int(r['expandidos'])
        r['metros'] = float(r['metros']) if r['metros'] else None
        r['exceso_pct'] = float(r['exceso_pct']) if r['exceso_pct'] else None
    return filas


def resumir(filas):
    grupos = defaultdict(list)
    for r in filas:
        grupos[(r['rango'], r['algoritmo'])].append(r)
    res = []
    for rango in RANGOS:
        for alg in ALGORITMOS:
            g = grupos.get((rango, alg), [])
            if not g:
                continue
            ok = [r for r in g if r['estado'] == 'ok']
            res.append({
                'rango': rango, 'algoritmo': alg, 'parejas': len(g),
                'terminadas': len(ok),
                'pct_terminadas': 100 * len(ok) / len(g),
                'tiempo_mediano_ms': statistics.median(r['tiempo_ms'] for r in g),
                'tiempo_promedio_ms': statistics.mean(r['tiempo_ms'] for r in g),
                'pct_ruta_optima': 100 * sum(1 for r in ok if r['exceso_pct'] < 0.01) / len(g),
                'exceso_promedio_pct': statistics.mean(r['exceso_pct'] for r in ok) if ok else None,
                'veces_optimo_promedio': statistics.mean(1 + r['exceso_pct'] / 100 for r in ok) if ok else None,
                'exceso_maximo_pct': max(r['exceso_pct'] for r in ok) if ok else None,
                'expandidos_mediana': statistics.median(r['expandidos'] for r in g),
                # tiempo / vértices expandidos: cuánto cuesta cada vértice en esa implementación
                'us_por_vertice_mediana': statistics.median(r['tiempo_ms'] * 1000 / r['expandidos']
                                                            for r in ok if r['expandidos']) if ok else None,
            })
    return res


def guardar_tablas(filas, res):
    with open(os.path.join(RESULTADOS, 'rutas_resumen.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(res[0].keys()))
        w.writeheader()
        for r in res:
            w.writerow({k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()})

    oblig = [r for r in filas if r['grupo'] == 'obligatoria']
    with open(os.path.join(RESULTADOS, 'rutas_obligatorias.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['rango', 'pareja', 'dist_recta_m', 'optimo_m'] +
                   [f'{a} (ms)' for a in ALGORITMOS] + [f'{a} (m)' for a in ALGORITMOS])
        claves = sorted({(r['rango'], int(r['pareja'])) for r in oblig}, key=lambda k: (RANGOS.index(k[0]), k[1]))
        for rango, p in claves:
            fs = {r['algoritmo']: r for r in oblig if r['rango'] == rango and int(r['pareja']) == p}
            uno = next(iter(fs.values()))
            w.writerow([rango, p, uno['dist_recta_m'], uno['optimo_m']] +
                       [fs[a]['tiempo_ms'] if fs[a]['estado'] == 'ok' else f'> {LIMITE_POR_DEFECTO * 1000}'
                        for a in ALGORITMOS] +
                       [round(fs[a]['metros']) if fs[a]['metros'] else 'no terminó' for a in ALGORITMOS])

    lineas = [f'Corridas: {len(filas)} ({len(filas) // len(ALGORITMOS)} parejas x {len(ALGORITMOS)} algoritmos)',
              f'Límite por corrida: {LIMITE_POR_DEFECTO} s', '']
    for rango in RANGOS:
        lineas.append(f'=== {rango} ===')
        lineas.append(f'{"Algoritmo":17} {"termina":>8} {"t mediana":>11} {"t prom":>11} '
                      f'{"óptima":>7} {"exceso":>8} {"expandidos":>11}')
        for r in res:
            if r['rango'] != rango:
                continue
            ex = f'{r["exceso_promedio_pct"]:7.1f}%' if r['exceso_promedio_pct'] is not None else '     -  '
            lineas.append(f'{r["algoritmo"]:17} {r["pct_terminadas"]:7.0f}% {r["tiempo_mediano_ms"]:9.2f}ms '
                          f'{r["tiempo_promedio_ms"]:9.2f}ms {r["pct_ruta_optima"]:6.0f}% {ex} '
                          f'{r["expandidos_mediana"]:11.0f}')
        lineas.append(f'{"µs por vértice (mediana)":>26}: ' + ', '.join(
            f'{r["algoritmo"]} {r["us_por_vertice_mediana"]:.1f}' for r in res
            if r['rango'] == rango and r['algoritmo'] in OPTIMOS))
        a = {int(r['pareja']): r for r in filas if r['rango'] == rango and r['algoritmo'] == 'A*'}
        b = {int(r['pareja']): r for r in filas if r['rango'] == rango and r['algoritmo'] == 'Bidireccional'}
        menos = sum(1 for p in a if a[p]['expandidos'] < b[p]['expandidos'])
        rapida = sum(1 for p in a if b[p]['tiempo_ms'] < a[p]['tiempo_ms'])
        veces = statistics.median(b[p]['expandidos'] / a[p]['expandidos'] for p in a)
        estimado = statistics.median(a[p]['expandidos'] * b[p]['tiempo_ms'] / b[p]['expandidos'] for p in a)
        lineas.append(f'A* expandió menos vértices que la bidireccional en {menos}/{len(a)} parejas '
                      f'(la bidireccional expandió {veces:.1f} veces más, mediana)')
        lineas.append(f'La bidireccional fue más rápida que A* en {rapida}/{len(a)} parejas')
        lineas.append(f'A* con el costo por vértice de la bidireccional: {estimado:.2f} ms estimados (mediana)')
        lineas.append('')
    texto = '\n'.join(lineas)
    with open(os.path.join(RESULTADOS, 'rutas_resumen.txt'), 'w', encoding='utf-8') as f:
        f.write(texto)
    print(texto)


def paneles(res, campo, titulo, etiqueta_x, archivo, log=True, formato='{:.1f}'):
    fig, ejes = plt.subplots(1, 3, figsize=(13, 4.2), sharey=True)
    for ax, rango in zip(ejes, RANGOS):
        datos = [r for r in res if r['rango'] == rango]
        if not datos:
            ax.set_visible(False)
            continue
        nombres = [r['algoritmo'] for r in datos][::-1]
        valores = [r[campo] if r[campo] is not None else 0 for r in datos][::-1]
        colores = [AZUL if n in OPTIMOS else GRIS for n in nombres]
        ax.barh(nombres, valores, color=colores, height=0.6)
        if log:
            ax.set_xscale('log')
        if campo == 'veces_optimo_promedio':
            ax.set_xlim(left=0.9)
        ax.set_title(rango, color=TEXTO, fontsize=11, loc='left')
        ax.set_xlabel(etiqueta_x)
        ax.grid(axis='x', color='#eeeeee', linewidth=0.8)
        ax.set_axisbelow(True)
        for y, (v, r) in enumerate(zip(valores, datos[::-1])):
            txt = formato.format(v)
            if campo == 'tiempo_mediano_ms' and r['pct_terminadas'] < 100:
                txt += f'  ({r["pct_terminadas"]:.0f}% terminó)'
            ax.text(v * (1.15 if log else 1) + (0 if log else max(valores) * 0.02), y, txt,
                    va='center', fontsize=8, color=TEXTO2)
        margen = max(valores) * (60 if log else 1.45)
        ax.set_xlim(right=margen)
    fig.suptitle(titulo, x=0.01, ha='left', fontsize=12, color=TEXTO)
    fig.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=AZUL), plt.Rectangle((0, 0), 1, 1, color=GRIS)],
               labels=['Garantiza la ruta más corta', 'No la garantiza'],
               loc='upper right', ncol=2, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(os.path.join(RESULTADOS, archivo), dpi=200, bbox_inches='tight')
    plt.close(fig)


def mapa_ejemplo(filas):
    """Ruta de cada algoritmo para la pareja obligatoria > 5 km donde más difieren."""
    from base import obtener_grafo
    from componente3 import dibujar_calles
    from rutas import buscar
    oblig = [r for r in filas if r['grupo'] == 'obligatoria' and r['rango'] == '> 5 km']
    pareja = PAREJA_MAPA
    del_csv = {r['algoritmo']: r for r in oblig if int(r['pareja']) == pareja}
    uno = del_csv['A*']
    G = obtener_grafo()
    o, d = int(uno['origen']), int(uno['destino'])

    fig, ejes = plt.subplots(2, 4, figsize=(16, 8.6))
    for ax, alg in zip(ejes.flat, ALGORITMOS):
        dibujar_calles(ax, G)
        fila = del_csv[alg]
        r = buscar(G, o, d, alg, LIMITE_POR_DEFECTO) if fila['estado'] == 'ok' else {'ruta': None}
        if r['ruta']:
            ax.plot([G.nodes[n]['x'] for n in r['ruta']], [G.nodes[n]['y'] for n in r['ruta']],
                    color=AZUL if alg in OPTIMOS else '#e76624', linewidth=2, zorder=5)
            t = fila['tiempo_ms']
            sub = f'{fila["metros"] / 1000:.1f} km · ' + (f'{t:,.0f} ms' if t >= 10 else f'{t:.1f} ms')
        else:
            sub = f'no terminó en {LIMITE_POR_DEFECTO} s'
        for n, c in ((o, '#008a17'), (d, '#ec4647')):
            ax.scatter(G.nodes[n]['x'], G.nodes[n]['y'], s=70, color=c, edgecolor='white', zorder=6)
        ax.set_title(f'{alg}\n{sub}', fontsize=10, color=TEXTO)
    ejes.flat[-1].axis('off')
    ejes.flat[-1].text(0.05, 0.5, f'Pareja > 5 km #{pareja}\n'
                                  f'Línea recta: {float(uno["dist_recta_m"]) / 1000:.1f} km\n'
                                  f'Ruta más corta: {float(uno["optimo_m"]) / 1000:.1f} km\n\n'
                                  'Punto verde: origen\nPunto rojo: destino\nLínea azul: ruta óptima\nLínea naranja: ruta no óptima',
                       fontsize=10, color=TEXTO2, va='center')
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTADOS, 'fig_rutas_mapa.png'), dpi=170, bbox_inches='tight')
    plt.close(fig)


def main():
    filas = leer()
    res = resumir(filas)
    guardar_tablas(filas, res)
    paneles(res, 'tiempo_mediano_ms', 'Tiempo mediano de búsqueda por algoritmo (escala logarítmica)',
            'milisegundos', 'fig_rutas_tiempo.png', formato='{:.1f} ms')
    paneles(res, 'veces_optimo_promedio', 'Largo de la ruta encontrada en veces la ruta más corta '
            '(promedio, escala logarítmica; 1.00× = óptima)',
            'veces la ruta más corta', 'fig_rutas_exceso.png', formato='{:.2f}×')
    paneles(res, 'expandidos_mediana', 'Vértices expandidos por búsqueda (mediana, escala logarítmica)',
            'vértices expandidos', 'fig_rutas_expandidos.png', formato='{:,.0f}')
    mapa_ejemplo(filas)
    print('Figuras guardadas en resultados/')


if __name__ == '__main__':
    main()