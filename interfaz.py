import time
import matplotlib.pyplot as plt
from matplotlib.widgets import Button, RadioButtons

from base import obtener_grafo, longitud_ruta, plano_a_latlon
from localizador import Localizador
from planeador import ruta, ALGORITMOS, ALGORITMO_POR_DEFECTO, ORIGEN
from componente3 import ServicioEmergencias, dibujar_calles, dibujar_regiones


class App:
    def __init__(self, G):
        self.G = G
        print('Construyendo árbol KD y Voronoi...')
        self.loc = Localizador(G)
        self.srv = ServicioEmergencias(G, self.loc)
        self.modo = 'Ruta'
        self.algoritmo = ALGORITMO_POR_DEFECTO
        self.origen = None
        self.ultima_ruta = None          # (origen, destino) para recalcular al cambiar de algoritmo
        self.ultima_emergencia = None    # (x, y) para recalcular al cambiar de algoritmo
        self.dibujos = []
        self.capa_voronoi = []

        self.fig = plt.figure(figsize=(13, 9))
        self.fig.canvas.manager.set_window_title('Planeador de rutas y servicio de emergencias')
        self.ax = self.fig.add_axes([0.24, 0.08, 0.75, 0.88])
        dibujar_calles(self.ax, G)
        self._dibujar_voronoi()

        self.fig.text(0.02, 0.95, 'Modo', fontsize=11, weight='bold')
        self.radio_modo = RadioButtons(self.fig.add_axes([0.02, 0.84, 0.18, 0.1]), ['Ruta', 'Emergencia'])
        self.radio_modo.on_clicked(self._cambiar_modo)

        self.fig.text(0.02, 0.80, 'Algoritmo', fontsize=11, weight='bold')
        alto = 0.035 * len(ALGORITMOS)
        self.radio_alg = RadioButtons(self.fig.add_axes([0.02, 0.79 - alto, 0.18, alto]), ALGORITMOS,
                                      active=ALGORITMOS.index(ALGORITMO_POR_DEFECTO))
        self.radio_alg.on_clicked(self._cambiar_algoritmo)

        self.btn_vor = Button(self.fig.add_axes([0.02, 0.30, 0.085, 0.05]), 'Voronoi')
        self.btn_vor.on_clicked(self._alternar_voronoi)
        self.btn_limpiar = Button(self.fig.add_axes([0.115, 0.30, 0.085, 0.05]), 'Limpiar')
        self.btn_limpiar.on_clicked(self._limpiar)

        self.info = self.fig.text(0.02, 0.27, '', fontsize=9, va='top', wrap=True)
        self.fig.text(0.02, 0.02, f'Planeador: {ORIGEN}', fontsize=7, color='#666')
        self._mensaje('Clic en el mapa para elegir el ORIGEN.')
        self.fig.canvas.mpl_connect('button_press_event', self._clic)

    def _dibujar_voronoi(self):
        self.capa_voronoi = dibujar_regiones(self.ax, self.srv, alfa=0.25)

    def _alternar_voronoi(self, _):
        for a in self.capa_voronoi:
            a.set_visible(not a.get_visible())
        self.fig.canvas.draw_idle()

    def _borrar_dibujos(self):
        for a in self.dibujos:
            a.remove()
        self.dibujos = []

    def _limpiar(self, _=None):
        self._borrar_dibujos()
        self.origen, self.ultima_ruta, self.ultima_emergencia = None, None, None
        self._mensaje('Clic en el mapa para elegir el ORIGEN.' if self.modo == 'Ruta'
                      else 'Clic donde está la emergencia.')
        self.fig.canvas.draw_idle()

    def _marcar(self, nodo, color, marcador='o', tam=90):
        x, y = self.G.nodes[nodo]['x'], self.G.nodes[nodo]['y']
        self.dibujos.append(self.ax.scatter([x], [y], s=tam, color=color, marker=marcador,
                                            edgecolor='black', zorder=8))

    def _trazar(self, camino, color='#0047ab'):
        xs = [self.G.nodes[n]['x'] for n in camino]
        ys = [self.G.nodes[n]['y'] for n in camino]
        self.dibujos += self.ax.plot(xs, ys, color=color, linewidth=3, zorder=7)

    def _mensaje(self, texto):
        self.info.set_text(texto)
        self.fig.canvas.draw_idle()

    def _mensaje_ya(self, texto):
        # Dibuja el mensaje de inmediato (draw_idle esperaría a que termine la búsqueda).
        self.info.set_text(texto)
        self.fig.canvas.draw()
        self.fig.canvas.flush_events()

    def _cambiar_modo(self, etiqueta):
        self.modo = etiqueta
        self._limpiar()

    def _cambiar_algoritmo(self, etiqueta):
        self.algoritmo = etiqueta
        if self.modo == 'Ruta' and self.ultima_ruta and self.origen is None:
            self._calcular_ruta(*self.ultima_ruta)
        elif self.modo == 'Emergencia' and self.ultima_emergencia:
            self._clic_emergencia(*self.ultima_emergencia)

    def _clic(self, ev):
        if ev.inaxes is not self.ax or ev.xdata is None:
            return
        if self.modo == 'Ruta':
            self._clic_ruta(ev.xdata, ev.ydata)
        else:
            self._clic_emergencia(ev.xdata, ev.ydata)

    def _clic_ruta(self, x, y):
        nodo, _ = self.loc.vertice_cercano_xy(x, y)
        if self.origen is None:
            self._limpiar()
            self.origen = nodo
            self._marcar(nodo, '#2e8b57')
            self._mensaje('Origen listo. Ahora clic en el DESTINO.')
            return
        self.ultima_ruta = (self.origen, nodo)
        self.origen = None
        self._calcular_ruta(*self.ultima_ruta)

    def _calcular_ruta(self, origen, destino):
        self._borrar_dibujos()
        self._marcar(origen, '#2e8b57')
        self._marcar(destino, '#c00')
        self._mensaje_ya(f'Buscando ruta con {self.algoritmo}...')
        t0 = time.perf_counter()
        camino = ruta(self.G, origen, destino, self.algoritmo)
        t = time.perf_counter() - t0
        if camino:
            self._trazar(camino)
            self._mensaje(f'Algoritmo: {self.algoritmo}\nDistancia: {longitud_ruta(self.G, camino) / 1000:.2f} km\n'
                          f'Vértices en la ruta: {len(camino)}\nTiempo de búsqueda: {t * 1000:.1f} ms\n\n'
                          f'Elige otro algoritmo para comparar\no haz clic para un nuevo origen.')
        else:
            self._mensaje(f'No se encontró ruta con {self.algoritmo}.\nTiempo: {t * 1000:.1f} ms')

    def _clic_emergencia(self, x, y):
        self._borrar_dibujos()
        self.ultima_emergencia = (x, y)
        self._mensaje_ya(f'Buscando ruta al hospital con {self.algoritmo}...')
        r = self.srv.emergencia_xy(x, y, self.algoritmo)
        h = self.srv.hospitales[r['indice_hospital']]
        reg = self.srv.regiones[r['indice_hospital']]
        for g in getattr(reg, 'geoms', [reg]):
            if g.geom_type == 'Polygon':
                xs, ys = g.exterior.xy
                self.dibujos += self.ax.fill(xs, ys, facecolor='none', edgecolor='#c00', linewidth=2.5, zorder=4)
        self.dibujos.append(self.ax.scatter([x], [y], s=160, marker='*', color='gold', edgecolor='black', zorder=9))
        self._marcar(h['nodo'], '#c00', 'P', 160)
        lat, lon = plano_a_latlon(self.G, x, y)
        if r['ruta']:
            self._trazar(r['ruta'], '#d2042d')
            self._mensaje(f'EMERGENCIA en\n({lat:.5f}, {lon:.5f})\n\nHospital asignado:\n{h["nombre"]}\n\n'
                          f'Distancia: {r["metros"] / 1000:.2f} km\nAlgoritmo: {self.algoritmo}\n'
                          f'Tiempo: {r["t_ruta_s"] * 1000:.1f} ms')
        else:
            self._mensaje(f'Hospital asignado: {h["nombre"]}\nNo se encontró ruta por calle.')


if __name__ == '__main__':
    App(obtener_grafo())
    plt.show()