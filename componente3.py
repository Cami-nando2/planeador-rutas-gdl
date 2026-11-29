import csv
import math
import os
import time

import osmnx as ox
from simpleai.search import SearchProblem, uniform_cost
from shapely.geometry import MultiPoint, Point
from shapely.ops import voronoi_diagram

from base import (obtener_grafo, latlon_a_plano, longitud_ruta, peso,
                  LUGAR, DIST, DATOS, RESULTADOS)
from kdtree import construir, mas_cercano
from localizador import Localizador
from planeador import ruta, ALGORITMO_POR_DEFECTO, ORIGEN
from ubicaciones import obtener_ubicaciones


TIPOS_SALUD = ['hospital', 'clinic']
ARCHIVO_HOSP = os.path.join(DATOS, 'hospitales.csv')


def obtener_hospitales(G):
    if not os.path.exists(ARCHIVO_HOSP):
        print('Descargando hospitales de OpenStreetMap (solo la primera vez)...')
        centro = ox.geocode(LUGAR)
        gdf = ox.features_from_point(centro, tags={'amenity': TIPOS_SALUD}, dist=DIST)
        gdf = ox.projection.project_gdf(gdf, to_crs=G.graph['crs'])
        with open(ARCHIVO_HOSP, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['nombre', 'tipo', 'x', 'y'])
            for _, fila in gdf.iterrows():
                c = fila.geometry.centroid
                nombre = fila.get('name')
                if not isinstance(nombre, str) or not nombre.strip():
                    nombre = 'Sin nombre'
                w.writerow([nombre, fila.get('amenity'), c.x, c.y])
    with open(ARCHIVO_HOSP, encoding='utf-8') as f:
        return [{'nombre': r['nombre'], 'tipo': r['tipo'], 'x': float(r['x']), 'y': float(r['y'])}
                for r in csv.DictReader(f)]


class ProblemaHospitalCercano(SearchProblem):
    def __init__(self, G, origen, nodos_hospital):
        self.G = G
        self.metas = set(nodos_hospital)
        super().__init__(initial_state=origen)

    def actions(self, s):
        return list(self.G.successors(s))

    def result(self, s, a):
        return a

    def is_goal(self, s):
        return s in self.metas

    def cost(self, s, a, s2):
        return peso(self.G, s, s2)


def hospital_mas_cercano_por_calle(G, origen, nodos_hospital):
    r = uniform_cost(ProblemaHospitalCercano(G, origen, nodos_hospital), graph_search=True)
    if not r:
        return None, math.inf
    return r.state, r.cost


class ServicioEmergencias:
    def __init__(self, G, localizador=None):
        self.G = G
        self.loc = localizador or Localizador(G)

        vistos = set()
        self.hospitales = []
        for h in obtener_hospitales(G):
            nodo, d = self.loc.vertice_cercano_xy(h['x'], h['y'])
            if nodo in vistos:
                continue
            vistos.add(nodo)
            h.update(nodo=nodo, dist_vertice=d)
            self.hospitales.append(h)
        if len(self.hospitales) < 2:
            raise RuntimeError('Se necesitan al menos 2 hospitales para hacer Voronoi.')

        t0 = time.perf_counter()
        self.area = MultiPoint([(d['x'], d['y']) for _, d in G.nodes(data=True)]).convex_hull
        sitios = MultiPoint([(h['x'], h['y']) for h in self.hospitales])
        celdas = voronoi_diagram(sitios, envelope=self.area.envelope.buffer(1000))
        self.regiones = [None] * len(self.hospitales)
        for celda in celdas.geoms:
            for i, h in enumerate(self.hospitales):
                if self.regiones[i] is None and celda.covers(Point(h['x'], h['y'])):
                    self.regiones[i] = celda.intersection(self.area)
                    break
        self.t_voronoi = time.perf_counter() - t0

        self.kd_hosp = construir([(h['x'], h['y'], i) for i, h in enumerate(self.hospitales)])

    def hospital_de(self, x, y):
        p = Point(x, y)
        for i, reg in enumerate(self.regiones):
            if reg is not None and reg.covers(p):
                return i
        return mas_cercano(self.kd_hosp, (x, y))[0][2]

    def emergencia_xy(self, x, y, algoritmo=None):
        algoritmo = algoritmo or ALGORITMO_POR_DEFECTO
        origen, _ = self.loc.vertice_cercano_xy(x, y)
        i = self.hospital_de(x, y)
        h = self.hospitales[i]
        t0 = time.perf_counter()
        camino = ruta(self.G, origen, h['nodo'], algoritmo)
        t_ruta = time.perf_counter() - t0
        return {'origen': origen, 'indice_hospital': i, 'hospital': h['nombre'],
                'ruta': camino, 'metros': longitud_ruta(self.G, camino), 't_ruta_s': t_ruta}

    def emergencia(self, lat, lon, algoritmo=None):
        return self.emergencia_xy(*latlon_a_plano(self.G, lat, lon), algoritmo=algoritmo)


def dibujar_calles(ax, G):
    aristas = ox.graph_to_gdfs(G, nodes=False)
    aristas.plot(ax=ax, linewidth=0.3, color='#9a9a9a', zorder=1)
    ax.set_aspect('equal')
    ax.set_axis_off()


def dibujar_regiones(ax, servicio, alfa=0.35):
    import matplotlib.pyplot as plt
    cmap = plt.get_cmap('tab20')
    elementos = []
    for i, reg in enumerate(servicio.regiones):
        if reg is None or reg.is_empty:
            continue
        for g in getattr(reg, 'geoms', [reg]):
            if g.geom_type == 'Polygon':
                xs, ys = g.exterior.xy
                elementos += ax.fill(xs, ys, color=cmap(i % 20), alpha=alfa, zorder=0, linewidth=0)
                elementos += ax.plot(xs, ys, color='#333', linewidth=0.6, zorder=2)
    elementos.append(ax.scatter([h['x'] for h in servicio.hospitales], [h['y'] for h in servicio.hospitales],
                                marker='P', s=60, color='#c00', edgecolor='white', linewidth=0.6, zorder=5,
                                label='Hospitales y centros de salud'))
    return elementos


def dibujar_base(ax, G, servicio=None, alfa=0.35):
    dibujar_calles(ax, G)
    if servicio is not None:
        dibujar_regiones(ax, servicio, alfa)


def dibujar_ruta(ax, G, camino, color='#0047ab', ancho=2.5, etiqueta=None):
    if not camino:
        return
    xs = [G.nodes[n]['x'] for n in camino]
    ys = [G.nodes[n]['y'] for n in camino]
    ax.plot(xs, ys, color=color, linewidth=ancho, zorder=6, label=etiqueta)


def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    G = obtener_grafo()
    srv = ServicioEmergencias(G)
    print(f'Planeador usado: {ORIGEN}')
    print(f'Hospitales/centros de salud (vértices distintos): {len(srv.hospitales)}')

    filas = []
    for nombre, lat, lon in obtener_ubicaciones(G):
        x, y = latlon_a_plano(G, lat, lon)
        r = srv.emergencia_xy(x, y)

        i_recta = mas_cercano(srv.kd_hosp, (x, y))[0][2]

        nodo_min, d_min = hospital_mas_cercano_por_calle(G, r['origen'], [h['nodo'] for h in srv.hospitales])
        j_min = next((j for j, h in enumerate(srv.hospitales) if h['nodo'] == nodo_min), None)
        filas.append([nombre, r['hospital'], round(r['metros'], 1), round(r['t_ruta_s'] * 1000, 2),
                      'sí' if r['indice_hospital'] == i_recta else 'NO',
                      srv.hospitales[j_min]['nombre'] if j_min is not None else 'Sin ruta', round(d_min, 1),
                      'sí' if j_min == r['indice_hospital'] else 'no',
                      round(r['metros'] - d_min, 1) if d_min != math.inf else 0.0])

    with open(os.path.join(RESULTADOS, 'componente3_emergencias.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['ubicacion', 'hospital_voronoi', 'metros_ruta', 't_ruta_ms', 'voronoi_igual_linea_recta',
                    'hospital_mas_cercano_por_calle', 'metros_por_calle', 'coincide', 'metros_extra'])
        w.writerows(filas)

    con_ruta = [f for f in filas if f[2] != math.inf]
    coinciden = sum(1 for f in filas if f[7] == 'sí')
    resumen = (
        f'Planeador usado: {ORIGEN} ({ALGORITMO_POR_DEFECTO})\n'
        f'Hospitales y centros de salud: {len(srv.hospitales)}\n'
        f'Tiempo para construir Voronoi: {srv.t_voronoi:.4f} s\n'
        f'Ubicaciones evaluadas: {len(filas)} (con ruta encontrada: {len(con_ruta)})\n'
        f'Voronoi dio el hospital más cercano en línea recta: '
        f'{sum(1 for f in filas if f[4] == "sí")}/{len(filas)}\n'
        f'El hospital de Voronoi también era el más cercano por calle: {coinciden}/{len(filas)}\n'
        f'Metros extra promedio cuando no coincidió: '
        f'{(sum(f[8] for f in filas if f[7] == "no" and f[8] != math.inf) / max(len(filas) - coinciden, 1)):.1f}\n'
        f'Tiempo promedio de ruta: {sum(f[3] for f in filas) / len(filas):.2f} ms\n'
    )
    with open(os.path.join(RESULTADOS, 'componente3_resumen.txt'), 'w', encoding='utf-8') as f:
        f.write(resumen)
    print(resumen)

    fig, ax = plt.subplots(figsize=(10, 10))
    dibujar_base(ax, G, srv)
    ax.set_title('Áreas de influencia de hospitales y centros de salud (Voronoi)')
    ax.legend(loc='lower left')
    fig.savefig(os.path.join(RESULTADOS, 'voronoi_hospitales.png'), dpi=200, bbox_inches='tight')
    plt.close(fig)

    nombre, lat, lon = obtener_ubicaciones(G)[0]
    x, y = latlon_a_plano(G, lat, lon)
    r = srv.emergencia_xy(x, y)
    h = srv.hospitales[r['indice_hospital']]
    fig, ax = plt.subplots(figsize=(10, 10))
    dibujar_base(ax, G, srv, alfa=0.2)
    dibujar_ruta(ax, G, r['ruta'], etiqueta=f'Ruta: {r["metros"] / 1000:.2f} km')
    ax.scatter([x], [y], s=120, marker='*', color='gold', edgecolor='black', zorder=7, label=nombre)
    ax.set_title(f'Emergencia desde {nombre} → {h["nombre"]}')
    ax.legend(loc='lower left')
    fig.savefig(os.path.join(RESULTADOS, 'ejemplo_emergencia.png'), dpi=200, bbox_inches='tight')
    plt.close(fig)
    print('Figuras guardadas en resultados/')


def consulta(lat, lon):
    G = obtener_grafo()
    srv = ServicioEmergencias(G)
    r = srv.emergencia(lat, lon)
    print(f'Ubicación: ({lat}, {lon})')
    print(f'Hospital asignado (región de Voronoi): {r["hospital"]}')
    if r['ruta']:
        print(f'Ruta: {len(r["ruta"])} vértices, {r["metros"] / 1000:.2f} km, '
              f'calculada en {r["t_ruta_s"] * 1000:.1f} ms')
        print('Vértices:', ' -> '.join(map(str, r['ruta'])))
    else:
        print('No se encontró ruta por calle hacia ese hospital.')


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 3:
        consulta(float(sys.argv[1]), float(sys.argv[2]))
    else:
        main()
