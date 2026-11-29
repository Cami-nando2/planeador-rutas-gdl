"""
Base común del proyecto (la usan las dos personas).

- Descarga el grafo de calles UNA sola vez y lo guarda en datos/grafo_proyectado.graphml.
- Lo proyecta a un sistema plano en metros (UTM). Ahí las distancias se calculan
  con Pitágoras, en vez de con fórmulas sobre la esfera.
- Convierte latitud/longitud (lo que da un GPS) a las coordenadas planas del grafo, y al revés.
"""
import os
import osmnx as ox
from pyproj import Transformer

LUGAR = 'Tec de Monterrey campus Guadalajara, Zapopan, Jalisco, 45201, México'
DIST = 10000                                   # metros alrededor del lugar

CARPETA = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(CARPETA, 'datos')
RESULTADOS = os.path.join(CARPETA, 'resultados')
ARCHIVO_GRAFO = os.path.join(DATOS, 'grafo_proyectado.graphml')

os.makedirs(DATOS, exist_ok=True)
os.makedirs(RESULTADOS, exist_ok=True)


def obtener_grafo():
    """Carga el grafo del archivo; si no existe, lo descarga, lo proyecta y lo guarda."""
    if os.path.exists(ARCHIVO_GRAFO):
        return ox.load_graphml(ARCHIVO_GRAFO)
    print('Descargando el grafo de OpenStreetMap (solo la primera vez)...')
    G = ox.graph_from_address(LUGAR, dist=DIST, network_type='drive')
    Gp = ox.project_graph(G)                   # lat/lon (grados) -> x/y (metros, UTM)
    ox.save_graphml(Gp, ARCHIVO_GRAFO)
    return Gp


_transf = {}

def _transformador(G, inverso=False):
    crs = G.graph['crs']
    clave = (str(crs), inverso)
    if clave not in _transf:
        # EPSG:4326 = latitud/longitud de GPS. always_xy=True -> el orden es (lon, lat)
        origen, destino = ('EPSG:4326', crs) if not inverso else (crs, 'EPSG:4326')
        _transf[clave] = Transformer.from_crs(origen, destino, always_xy=True)
    return _transf[clave]


def latlon_a_plano(G, lat, lon):
    """(lat, lon) en grados -> (x, y) en metros, en el mismo sistema que el grafo."""
    return _transformador(G).transform(lon, lat)


def plano_a_latlon(G, x, y):
    """(x, y) en metros -> (lat, lon) en grados."""
    lon, lat = _transformador(G, inverso=True).transform(x, y)
    return lat, lon


def puntos_del_grafo(G):
    """Lista de (x, y, id_nodo) con todos los vértices del grafo."""
    return [(d['x'], d['y'], n) for n, d in G.nodes(data=True)]


def peso(G, u, v):
    """Longitud en metros de la arista u->v (si hay varias paralelas, la más corta)."""
    return min(d.get('length', 1.0) for d in G[u][v].values())


def longitud_ruta(G, ruta):
    """Suma de metros de una ruta dada como lista de nodos."""
    if not ruta:
        return float('inf')
    return sum(peso(G, u, v) for u, v in zip(ruta, ruta[1:]))
