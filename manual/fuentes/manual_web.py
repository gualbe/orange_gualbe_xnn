# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""El manual en la web: el mismo contenido que generar_manual.py pone en Word, en docs/.

    manual_web.py CARPETA_DE_CAPTURAS [CARPETA_DE_LA_WEB]

Los textos salen de generar_manual.py y los *_texto.py, la ayuda (doc/) y los workflows de
ejemplo. Aquí solo están la portada y los resúmenes de las tarjetas. Lo llama generar.sh, después
del Word y el PDF, que también se ofrecen para descargar.
"""
import glob
import os
import re
import sys
import tempfile
from xml.etree import ElementTree

import generar_manual as texto
from maquetacion import ANCHO, RECUADROS, compone
from web import Html, Sitio, rico
from web.rst import ayuda

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
PAQUETE = os.path.join(RAIZ, "orangecontrib", "orange_gualbe_xnn")
ICONOS = os.path.join(PAQUETE, "widgets", "icons")
MANUAL = os.path.join(RAIZ, "manual", texto.NOMBRE)
GITHUB = "https://github.com/gualbe/orange_gualbe_xnn"
CM = 48                     # píxeles de pantalla por cada centímetro del Word
TONOS = dict(nota="azul", consejo="verde", atencion="rojo", objetivo="acento", observa="violeta",
             reto="acento", solucion="gris")

CONFIG = dict(
    nombre="orange_gualbe_xnn", titulo="Extended Nearest Neighbors", version=texto.VERSION,
    autor="Gualberto Asencio Cortés", anio=2026,
    licencia="Software libre con licencia [GPL-3.0 o posterior](%s/blob/main/LICENSE) y los "
             "términos adicionales de su [NOTICE](%s/blob/main/NOTICE). Orange Data Mining y sus "
             "iconos son del Laboratorio de Bioinformática de la Universidad de Liubliana. "
             % (GITHUB, GITHUB),
    acento="#d64545", acento_texto="#a82e2e", icono=os.path.join(ICONOS, "category.svg"),
    descargas=[("Descargar PDF", MANUAL + ".pdf"), ("Descargar Word", MANUAL + ".docx")],
    enlaces=[("Código en GitHub", GITHUB),
             ("Paquete en PyPI", "https://pypi.org/project/orange-gualbe-xnn/")],
    url_publica="https://gualbe.github.io/orange_gualbe_xnn/")

CAPITULOS = {
    "1": "Qué dicen los vecinos de una fila, y qué no hay que esperar de ellos.",
    "2": "Instalar el add-on, conocer los diez widgets y abrir los seis ejemplos.",
    "3": "Vecindario, distancia, tipos de fila y cómo probar sin hacer trampa.",
    "4": "Cada widget, con sus controles numerados, cuándo ayuda y cuándo no.",
    "5": "Once ejercicios guiados, con sus pantallas, sus cifras y sus soluciones.",
    "6": "Qué widget usar para cada cosa, medido con 15 conjuntos de datos.",
    "7": "Las medidas, los veredictos, las clases barajadas y las curvas.",
    "8": "Diez maneras de creer que un modelo es mejor de lo que es.",
    "9": "Qué significa cada aviso y qué hacer.",
    "Apéndice A": "Lo mismo que hacen los widgets, desde un programa.",
    "Apéndice B": "Los términos del manual, en una línea cada uno.",
    "Apéndice C": "Autoría, licencias y referencias."}


def etiquetas(t):
    """Como en el Word, las «etiquetas de la pantalla» van en el color del add-on y en negrita."""
    if isinstance(t, Html):
        return t
    return Html(re.sub("«(?:[^«»]|«[^»]*»)+»", r'<strong style="color:var(--accent-text)">\g<0></strong>', rico(t)))


class ManualWeb:
    """Los mismos métodos que maquetacion.Manual, sobre un Sitio. Lo que solo tiene sentido en
    papel (cuerpos, anchos de columna, saltos de página) se ignora."""

    def __init__(self, capturas, salida, trabajo):
        self.capturas, self.trabajo, self.usadas = capturas, trabajo, {}
        self.iconos = {n: os.path.join(ICONOS, "ow%s.svg" % i) for i, n, _ in texto.WIDGETS}
        self.resumen = {n: d for _, n, d in texto.WIDGETS}
        self._al_cerrar = None
        self.s = Sitio(salida, {**CONFIG, "portada": dict(
            titulo="Extended Nearest Neighbors para Orange",
            lema="Dime con quién andas y te diré quién eres: lo que los vecinos de cada fila dicen de su clase. Manual "
                 "práctico del add-on **orange_gualbe_xnn**: diez widgets control a control, once ejercicios paso a paso "
                 "y, medido, **cuándo ayuda y cuándo no**.",
            imagen=(self._imagen("e1_mapa"), "Class Space con los datos iris: cada fila, donde dicen sus vecinos"),
            datos=["Versión " + texto.VERSION, "Diciembre de 2026", "Gualberto Asencio Cortés"],
            empezar="capítulo 1")})

    # - páginas -
    def h1(self, t, **_):
        self.cierra()
        self.s.capitulo(t, CAPITULOS[t.split(".")[0]])

    def h2(self, t, **_):
        widget = re.sub(r"^4\.\d+\. ", "", t)
        if widget in self.iconos:
            self._pagina(t, self.resumen[widget], self.iconos[widget])
            self._al_cerrar = lambda: self._ayuda(re.sub(r"\W", "", widget).lower())
        elif t.endswith("Workflows de ejemplo"):
            self._pagina(t, "Seis workflows ya montados, con su captura y para descargar.")
            self._al_cerrar = self._ejemplos
        else:
            self.s.h(2, t)

    def h3(self, t, **_):
        # en una página propia, que ya se lleva el nivel 2, sube uno
        self.s.h(2 if self.s.pag.padre else 3, t)

    def _pagina(self, *args):
        self.cierra()
        self.s.pagina(*args)

    def cierra(self):
        """Añade a la página que se acaba lo que solo tiene la web."""
        f, self._al_cerrar = self._al_cerrar, None
        if f:
            f()

    def _ayuda(self, widget):
        s = self.s
        s.h(2, "Ayuda completa")
        s.p("Es la página que abre **F1** dentro de Orange.")
        ayuda(s, os.path.join(RAIZ, "doc", "widgets", widget + ".rst"), negritas=True)

    def _ejemplos(self):
        s = self.s
        s.h(2, "Uno a uno")
        s.p("También puedes descargarlos y abrirlos con **File → Open**. Hace falta tener instalado el "
            "add-on.")
        for ruta in sorted(glob.glob(os.path.join(PAQUETE, "tutorials", "*.ows"))):
            flujo = ElementTree.parse(ruta).getroot()
            nombre = os.path.basename(ruta)[:-4]
            s.h(3, flujo.get("title"), referencia=False)
            s.p(etiquetas(flujo.get("description").split(" / ")[1]))
            s.figura(os.path.join(self.capturas, nombre + ".png"), "El ejemplo %s en el lienzo, con "
                     "sus notas en inglés y en español." % nombre[0], numerada=False)
            s.descarga(ruta, "Descargar el workflow")

    # - texto -
    def p(self, t, **_):
        self.s.p(etiquetas(t))

    def lista(self, *items):
        self.s.puntos([etiquetas(x) for x in items])

    def pasos(self, *items, desde=1):
        self.s.pasos([(etiquetas(x[0]), [etiquetas(y) for y in x[1]]) if isinstance(x, tuple)
                      else etiquetas(x) for x in items], desde)

    def recuadro(self, tipo, *textos, titulo=None):
        self.s.caja(TONOS[tipo], titulo or RECUADROS[tipo][0], *[
            [etiquetas(y) for y in x] if isinstance(x, list) else etiquetas(x) for x in textos])
        if tipo == "objetivo":
            self.s.pag.resumen = textos[0]

    def tabla(self, cabecera, filas, *_):
        self.s.tabla(cabecera, [[etiquetas(x) for x in f] for f in filas])

    def leyenda(self, *filas):
        self.tabla(["N.º", "Elemento", "Para qué sirve"],
                   [[str(i), *f] for i, f in enumerate(filas, 1)])

    def ficha(self, n, titulo, nivel, minutos, datos):
        self._pagina("Ejercicio %d. %s" % (n, titulo))
        self.s.ficha([("Nivel:", nivel), ("Duración:", minutos), ("Datos:", datos)])

    def codigo(self, t):
        self.s.codigo(t.strip("\n"))

    def con_icono(self, filas):
        self.s.iconos([(self.iconos[n], n, d) for _, n, d in filas])

    # - figuras -
    @staticmethod
    def _png(name):
        return name

    def _imagen(self, name, ancho=ANCHO - .6, **como):
        """La captura ya compuesta, igual que en el Word. Si sale dos veces igual, vale la misma."""
        clave = name, repr(sorted(como.items()))
        if clave not in self.usadas:
            n = sum(k[0] == name for k in self.usadas)
            self.usadas[clave] = os.path.join(self.trabajo, name + ("-%d" % (n + 1) if n else "")
                                              + ".png")
            compone(self.capturas, name, ancho, **como).save(self.usadas[clave])
        return self.usadas[clave]

    def figura(self, name, pie, ancho=ANCHO - .6, recorte=None, marcas=(), margen=16, borde=True):
        como = dict(recorte=recorte, marcas=marcas, margen=margen) if recorte or marcas else {}
        self.s.figura(self._imagen(name, ancho, **como), etiquetas(pie), ancho=ancho * CM, borde=borde)


def main():
    capturas = os.path.abspath(sys.argv[1])
    salida = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(RAIZ, "docs")
    with tempfile.TemporaryDirectory() as trabajo:
        m = ManualWeb(capturas, salida, trabajo)
        texto.contenido(m)
        m.cierra()
        m.s.escribe()
    print("web: %d páginas, %d figuras del manual" % (len(m.s.paginas) + 1, m.s.nfig))


if __name__ == "__main__":
    main()
