"""
Las 20 ubicaciones de prueba (lat, lon) que se usan en el componente 1 y en el 3.

Se buscan lugares conocidos con el geocodificador de OpenStreetMap y se quedan solo
los que caen dentro del mapa descargado. Si no se juntan 20, se completa con puntos
aleatorios dentro del mapa. El resultado se guarda en datos/ubicaciones.csv para que
SIEMPRE se usen las mismas (y para poder ponerlas en el reporte).
"""
import csv
import os
import random
import osmnx as ox
from base import DATOS, latlon_a_plano, plano_a_latlon

ARCHIVO = os.path.join(DATOS, 'ubicaciones.csv')

CANDIDATOS = [
    'Tec de Monterrey campus Guadalajara, Zapopan, Jalisco',
    'Basílica de Zapopan, Zapopan, Jalisco',
    'Plaza Andares, Zapopan, Jalisco',
    'Estadio Akron, Zapopan, Jalisco',
    'Auditorio Telmex, Zapopan, Jalisco',
    'Plaza Patria, Zapopan, Jalisco',
    'Galerías Guadalajara, Zapopan, Jalisco',
    'Bosque Los Colomos, Guadalajara, Jalisco',
    'Universidad Panamericana, Zapopan, Jalisco',
    'Centro Universitario de Ciencias Económico Administrativas, Zapopan, Jalisco',
    'Plaza del Sol, Zapopan, Jalisco',
    'Glorieta Minerva, Guadalajara, Jalisco',
    'Centro Magno, Guadalajara, Jalisco',
    'Arcos Vallarta, Guadalajara, Jalisco',
    'Expo Guadalajara, Guadalajara, Jalisco',
    'Estadio Jalisco, Guadalajara, Jalisco',
    'Plaza Universidad, Zapopan, Jalisco',
    'La Gran Plaza Fashion Mall, Zapopan, Jalisco',
    'Parque Metropolitano de Guadalajara, Zapopan, Jalisco',
    'Catedral de Guadalajara, Guadalajara, Jalisco',
    'Mercado San Juan de Dios, Guadalajara, Jalisco',
    'Hospital Civil de Guadalajara, Guadalajara, Jalisco',
    'Plaza Galerías Zapopan, Zapopan, Jalisco',
    'Real Center, Zapopan, Jalisco',
]


def _dentro(G, lat, lon):
    x, y = latlon_a_plano(G, lat, lon)
    xs = [d['x'] for _, d in G.nodes(data=True)]
    ys = [d['y'] for _, d in G.nodes(data=True)]
    return min(xs) <= x <= max(xs) and min(ys) <= y <= max(ys)


def obtener_ubicaciones(G, n=20, semilla=42):
    if os.path.exists(ARCHIVO):
        with open(ARCHIVO, encoding='utf-8') as f:
            return [(r['nombre'], float(r['lat']), float(r['lon'])) for r in csv.DictReader(f)]

    lugares = []
    for nombre in CANDIDATOS:
        if len(lugares) == n:
            break
        try:
            lat, lon = ox.geocode(nombre)
        except Exception:
            print(f'  (no se encontró: {nombre})')
            continue
        if _dentro(G, lat, lon):
            lugares.append((nombre.split(',')[0], lat, lon))
        else:
            print(f'  (fuera del mapa: {nombre})')

    rnd = random.Random(semilla)
    xs = [d['x'] for _, d in G.nodes(data=True)]
    ys = [d['y'] for _, d in G.nodes(data=True)]
    k = 1
    while len(lugares) < n:
        x, y = rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys))
        lat, lon = plano_a_latlon(G, x, y)
        lugares.append((f'Punto aleatorio {k}', lat, lon))
        k += 1

    with open(ARCHIVO, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['nombre', 'lat', 'lon'])
        w.writerows(lugares)
    return lugares
