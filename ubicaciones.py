import csv
import os
import osmnx as ox
from base import DATOS, LUGAR, DIST, latlon_a_plano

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

    if len(lugares) < n:
        centro = ox.geocode(LUGAR)
        gdf = ox.features_from_point(centro, tags={'amenity': ['university', 'college', 'marketplace'],
                                                    'shop': 'mall', 'leisure': 'stadium'}, dist=DIST)
        gdf = gdf[gdf['name'].notna()].drop_duplicates(subset='name') if 'name' in gdf.columns else gdf.iloc[0:0]
        ya = {nombre for nombre, _, _ in lugares}
        for _, fila in gdf.sample(frac=1, random_state=semilla).iterrows():
            if len(lugares) == n:
                break
            c = fila.geometry.centroid
            if fila['name'] not in ya and _dentro(G, c.y, c.x):
                lugares.append((fila['name'], c.y, c.x))
                ya.add(fila['name'])

    if len(lugares) < n:
        raise RuntimeError(f'Solo se encontraron {len(lugares)} lugares dentro del mapa; agrega más a CANDIDATOS.')

    with open(ARCHIVO, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['nombre', 'lat', 'lon'])
        w.writerows(lugares)
    return lugares
