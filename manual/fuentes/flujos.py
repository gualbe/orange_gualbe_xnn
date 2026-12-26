# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Dibujos del manual: los workflows, los iconos, los esquemas y los ejemplos.

    python flujos.py CARPETA_DE_CAPTURAS        (con el Python de Orange, en macOS o Windows)
"""
import glob
import os

from lienzo import CAPTURAS, DATA, RAIZ, REGISTRO, _oculta, dibuja, errores, pausa

from AnyQt.QtCore import QPointF, QRectF, Qt
from AnyQt.QtGui import QColor, QFont, QImage, QPainter, QPen, QPolygonF
from AnyQt.QtSvg import QSvgRenderer
from AnyQt.QtWidgets import QWidget
from orangecanvas.preview import previewdialog, previewmodel
from orangecanvas.registry import set_global_registry

SUAVES = QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing
LEA, PRE, RES = "Learner", "Preprocessor", "Evaluation Results"
ROJO, CLARO, GRIS, AZUL, AZULITO = "#D64545", "#FBE9E9", "#E3E3E3", "#3F78B8", "#9DBCE2"
OSCURO = "#A82E2E"
IZQ = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


def icono(nombre):
    svg = QSvgRenderer(os.path.join(RAIZ, "orangecontrib", "orange_gualbe_xnn", "widgets", "icons",
                                    "ow%s.svg" % nombre))
    assert svg.isValid(), nombre
    im = QImage(360, 360, QImage.Format.Format_ARGB32)
    im.fill(0)
    p = QPainter(im)
    p.setRenderHints(SUAVES)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(ROJO))
    p.drawEllipse(4, 4, 352, 352)
    svg.render(p, QRectF(62, 62, 236, 236))
    p.end()
    im.save(os.path.join(CAPTURAS, "icono_%s.png" % nombre))


class Lamina:
    """Un dibujo con cajas, flechas y textos, a tres veces su tamaño."""

    def __init__(self, ancho, alto, k=3):
        self.im = QImage(ancho * k, alto * k, QImage.Format.Format_RGB32)
        self.im.fill(QColor("white"))
        self.p = QPainter(self.im)
        self.p.setRenderHints(SUAVES)
        self.p.scale(k, k)

    def texto(self, x, y, w, h, t, tam=15, negrita=False, color="#1B1B1B",
              donde=Qt.AlignmentFlag.AlignCenter):
        f = QFont("Arial")
        f.setPixelSize(tam)
        f.setBold(negrita)
        self.p.setFont(f)
        self.p.setPen(QColor(color))
        self.p.drawText(QRectF(x, y, w, h), donde | Qt.TextFlag.TextWordWrap, t)

    def caja(self, x, y, w, h, color, borde=OSCURO, radio=10):
        self.p.setPen(QPen(QColor(borde), 1.5) if borde else Qt.PenStyle.NoPen)
        self.p.setBrush(QColor(color))
        self.p.drawRoundedRect(QRectF(x, y, w, h), radio, radio)

    def flecha(self, x0, x1, y):
        self.p.setPen(QPen(QColor("#555555"), 3))
        self.p.drawLine(QPointF(x0, y), QPointF(x1 - 10, y))
        self.p.setPen(Qt.PenStyle.NoPen)
        self.p.setBrush(QColor("#555555"))
        self.p.drawPolygon(QPolygonF([QPointF(x1, y), QPointF(x1 - 12, y - 7),
                                      QPointF(x1 - 12, y + 7)]))

    def punto(self, x, y, color, r=8, forma="o", borde=None):
        self.p.setPen(QPen(QColor(borde), 2) if borde else Qt.PenStyle.NoPen)
        self.p.setBrush(QColor(color))
        if forma == "o":
            self.p.drawEllipse(QPointF(x, y), r, r)
        else:
            self.p.drawRect(QRectF(x - r * .88, y - r * .88, r * 1.76, r * 1.76))

    def aro(self, x, y, r, color="#555555", estilo=Qt.PenStyle.DashLine):
        self.p.setPen(QPen(QColor(color), 1.6, estilo))
        self.p.setBrush(Qt.BrushStyle.NoBrush)
        self.p.drawEllipse(QPointF(x, y), r, r)

    def guarda(self, nombre):
        self.p.end()
        self.im.save(os.path.join(CAPTURAS, nombre + ".png"))


def idea():
    cajas = (("Tu tabla", "filas con su clase", GRIS), ("Vecindario", "las más parecidas a cada una", CLARO),
             ("Perfil", "de qué clases son", CLARO), ("Uso", "ver, revisar o ayudar a un modelo", CLARO),
             ("Prueba", "¿mejora de verdad?", ROJO))
    ancho, alto, hueco = 206, 100, 38
    d = Lamina(len(cajas) * (ancho + hueco) - hueco + 8, alto + 8)
    for i, (titulo, texto, color) in enumerate(cajas):
        x, tinta = 4 + i * (ancho + hueco), "#FFFFFF" if color == ROJO else "#1B1B1B"
        d.caja(x, 4, ancho, alto, color)
        d.texto(x, 12, ancho, 32, titulo, 20, True, tinta)
        d.texto(x + 10, 46, ancho - 20, 46, texto, 15, False, tinta)
        if i:
            d.flecha(x - hueco + 5, x - 4, 4 + alto / 2)
    d.guarda("idea")


def perfil():
    """De los diez vecinos al perfil de clase."""
    d = Lamina(1000, 300)
    cx, cy = 190, 150
    d.aro(cx, cy, 118)
    dentro = ((-60, -30, 0), (-38, 48, 0), (-92, 18, 0), (12, -62, 0), (-20, -88, 0), (34, 70, 0), (-70, 74, 0),
              (66, -40, 1), (88, 26, 1), (56, 88, 1))
    fuera = ((-150, -70, 0), (-168, 30, 0), (-110, 122, 0), (150, -80, 1), (176, 0, 1), (140, 90, 1), (168, 60, 1),
             (90, -118, 1))
    for x, y, c in fuera:
        d.punto(cx + x, cy + y, "#F0BCBC" if c else "#C6D7EC", 8, "o" if not c else "s")
    d.p.setPen(QPen(QColor("#999999"), 1.2))
    for x, y, c in dentro:
        d.p.setPen(QPen(QColor("#999999"), 1.2))
        d.p.drawLine(QPointF(cx, cy), QPointF(cx + x, cy + y))
    for x, y, c in dentro:
        d.punto(cx + x, cy + y, ROJO if c else AZUL, 9, "o" if not c else "s")
    d.punto(cx, cy, AZUL, 12, borde="#1B1B1B")
    d.texto(380, 20, 280, 26, "Sus 10 vecinos", 18, True, OSCURO, IZQ)
    d.texto(380, 50, 270, 90, "Las 10 filas más parecidas a la del centro. Ella misma no cuenta.", 15, donde=IZQ)
    d.punto(390, 170, AZUL, 9)
    d.texto(410, 156, 240, 28, "7 de la clase azul, la suya", 15, donde=IZQ)
    d.punto(390, 206, ROJO, 9, "s")
    d.texto(410, 192, 240, 28, "3 de la clase roja", 15, donde=IZQ)
    d.flecha(640, 700, 150)
    d.texto(720, 20, 260, 26, "Su perfil", 18, True, OSCURO, IZQ)
    d.caja(720, 92, 182, 44, AZUL, None, 4)
    d.caja(902, 92, 78, 44, ROJO, None, 4)
    d.texto(720, 92, 182, 44, "70 %", 18, True, "#FFFFFF")
    d.texto(902, 92, 78, 44, "30 %", 18, True, "#FFFFFF")
    d.texto(720, 150, 260, 96, "El mismo dato sirve para situarla en un mapa, saber si es dudosa o ayudar a un "
            "modelo.", 15, donde=IZQ | Qt.AlignmentFlag.AlignTop)
    d.guarda("perfil")


def escala():
    """La misma pregunta, sin escalar y escalando."""
    d = Lamina(1000, 250)
    for x0, titulo, sub, ancho, alto in (
            (20, "Sin escalar", "La renta manda: 100 euros pesan como 100 años", 420, 5),
            (540, "Escalando cada variable", "Cada una cuenta según lo que varía", 300, 110)):
        d.texto(x0, 0, 440, 26, titulo, 18, True, OSCURO, IZQ)
        d.texto(x0, 28, 440, 24, sub, 15, donde=IZQ)
        y = 196
        d.p.setPen(QPen(QColor("#555555"), 2))
        d.p.drawLine(QPointF(x0 + 10, y), QPointF(x0 + 10 + ancho, y))
        d.p.setPen(QPen(QColor(ROJO), 4))
        d.p.drawLine(QPointF(x0 + 10 + ancho, y), QPointF(x0 + 10 + ancho, y - alto))
        d.p.setPen(QPen(QColor("#999999"), 1.6, Qt.PenStyle.DashLine))
        d.p.drawLine(QPointF(x0 + 10, y), QPointF(x0 + 10 + ancho, y - alto))
        d.punto(x0 + 10, y, AZUL, 8)
        d.punto(x0 + 10 + ancho, y - alto, AZUL, 8)
        d.texto(x0, y + 12, ancho, 24, "diferencia de renta", 15)
        d.texto(x0 + ancho - 170 if alto < 50 else x0 + ancho + 20, 156 if alto < 50 else 118, 180 if alto < 50 else 90, 40, "diferencia de edad", 15, color=OSCURO)
    d.guarda("escala")


def tipos():
    """Los cuatro tipos de fila."""
    d = Lamina(1000, 236)
    casos = (("Segura", "10 de 10", 10), ("De frontera", "6 de 10", 6), ("Rara", "2 de 10", 2),
             ("Aislada", "0 de 10", 0))
    import math
    for i, (nombre, texto, n) in enumerate(casos):
        cx, cy = 125 + 250 * i, 116
        d.texto(cx - 120, 0, 240, 28, nombre, 18, True, OSCURO)
        d.aro(cx, cy, 78)
        for j in range(10):
            a, r = 2 * math.pi * j / 10 + .3, 38 if j % 2 else 62
            suyo = j < n
            d.punto(cx + r * math.cos(a), cy + r * math.sin(a), AZUL if suyo else ROJO, 8, "o" if suyo else "s")
        d.punto(cx, cy, AZUL, 11, borde="#1B1B1B")
        d.texto(cx - 120, 204, 240, 28, texto + " son de su clase", 15)
    d.guarda("tipos")


def trampa():
    """Limpiar antes de repartir y limpiar dentro de cada parte."""
    d = Lamina(1000, 292)
    raras = {3, 8, 14, 19, 22, 27, 33, 37}
    n, lado = 40, 20

    def fila(y, prueba, quita):
        for i in range(n):
            x, dentro = 4 + i * (lado + 4), i in prueba
            if i in raras and (quita == "todas" or not dentro):
                d.caja(x, y, lado, 30, "#FFFFFF", "#BBBBBB", 3)
            else:
                d.caja(x, y, lado, 30, "#F2A65A" if dentro else AZULITO, None, 3)
            if i in raras:
                d.texto(x, y, lado, 30, "?", 16, True, "#B0336B")
    d.texto(0, 2, 1000, 26, "Con la tabla ya limpia: las filas difíciles tampoco están en el examen", 16, True,
            "#B0336B", IZQ)
    fila(34, set(range(20, 30)), "todas")
    d.texto(0, 70, 1000, 24, "El modelo parece mejor, aunque no haya aprendido nada nuevo.", 15, donde=IZQ)
    d.texto(0, 120, 1000, 26, "Con el Preprocessor: se limpia solo lo que sirve para aprender", 16, True, "#2F5D96", IZQ)
    fila(152, set(range(20, 30)), "entrenamiento")
    d.texto(0, 188, 1000, 24, "Las difíciles siguen en el examen, como en la vida real. Esta es la cifra que vale.", 15,
            donde=IZQ)
    for x, color, t, borde in ((4, AZULITO, "aprender", None), (150, "#F2A65A", "probar", None),
                               (280, "#FFFFFF", "apartada", "#BBBBBB")):
        d.caja(x, 254, 18, 18, color, borde, 3)
        d.texto(x + 26, 250, 220, 26, t, 15, donde=IZQ)
    d.texto(420, 250, 24, 26, "?", 16, True, "#B0336B")
    d.texto(444, 250, 220, 26, "fila difícil", 15, donde=IZQ)
    d.guarda("trampa")


def partes():
    """De dónde salen las columnas de cada fila."""
    d = Lamina(1000, 200)
    d.texto(0, 0, 1000, 26, "Las columnas de las filas de la parte 2 se calculan con las otras cuatro", 17, True, OSCURO, IZQ)
    for i in range(5):
        mia = i == 1
        d.caja(10 + 196 * i, 44, 180, 60, ROJO if mia else AZULITO, None, 8)
        d.texto(10 + 196 * i, 44, 180, 60, "Parte %d" % (i + 1), 18, True, "#FFFFFF" if mia else "#1B1B1B")
        d.texto(10 + 196 * i, 110, 180, 26, "sus filas reciben" if mia else "sus filas votan", 15)
    d.texto(0, 150, 1000, 44, "Se repite con cada parte. Así, la etiqueta de una fila nunca llega a sus columnas, ni por "
            "ella ni por sus casi iguales de la misma parte.", 15, donde=IZQ)
    d.guarda("partes")


def ejemplos():
    """El cuadro Help → Example Workflows con los del add-on, sin la ruta de este ordenador."""
    set_global_registry(REGISTRO)               # con él dibuja las miniaturas
    d = previewdialog.PreviewDialog()
    d.setModel(previewmodel.PreviewModel(items=[previewmodel.PreviewItem(path=p) for p in sorted(
        glob.glob(os.path.join(RAIZ, "orangecontrib", "orange_gualbe_xnn", "tutorials", "*.ows")))]))
    _oculta(d)
    d.model().delayedScanUpdate()
    pausa(3)
    d.setCurrentIndex(1)
    pausa(1)
    for nombre in ("path-label", "path-text"):
        d.findChild(QWidget, nombre).hide()     # si Orange les cambia el nombre, falla aquí
    pausa(.3)
    d.grab().toImage().save(os.path.join(CAPTURAS, "ejemplos.png"))
    d.hide()


def workflows():
    d = ("File", 0, 0)
    dibuja("wf_mapa", {
        "d": ("File", 0, 130), "m": ("Spa", 230, -230), "e": ("Exp", 230, -115), "r": ("Rel", 230, 0),
        "f": ("Fea", 230, 130), "v": ("Var", 230, 250), "t": ("Tree", 230, 400), "x": ("Xnn", 470, 60),
        "h": ("Enh", 470, 300), "s": ("Spl", 470, 420), "g": ("Sub", 470, 540), "ts": ("TS", 740, 200),
        "c": ("Sup", 960, 200)},
           [("d", DATA, "m", DATA), ("d", DATA, "e", DATA), ("d", DATA, "r", DATA), ("d", DATA, "f", DATA),
            ("d", DATA, "v", DATA), ("r", PRE, "x", PRE), ("t", LEA, "h", LEA), ("t", LEA, "s", LEA),
            ("t", LEA, "g", LEA), ("x", LEA, "ts", LEA), ("h", LEA, "ts", LEA), ("s", LEA, "ts", LEA),
            ("g", LEA, "ts", LEA), ("ts", RES, "c", RES)])
    dibuja("wf1", {"d": d, "m": ("Spa", 210, 0)}, [("d", DATA, "m", DATA)])
    dibuja("wf2", {"d": ("File", 0, 60), "m": ("Spa", 210, 0), "e": ("Exp", 430, 80)},
           [("d", DATA, "m", DATA), ("d", DATA, "e", DATA), ("m", "Selected Data", "e", "New Data")])
    dibuja("wf3", {"d": ("File", 0, 100), "x": ("Xnn", 220, 0), "k": ("Xnn", 220, 100, "kNN normal"),
                   "c": ("Con", 220, 200), "ts": ("TS", 460, 100)},
           [("d", DATA, "x", DATA), ("d", DATA, "k", DATA), ("d", DATA, "ts", DATA), ("x", LEA, "ts", LEA),
            ("k", LEA, "ts", LEA), ("c", LEA, "ts", LEA)])
    dibuja("wf4", {"d": ("File", 0, 60), "r": ("Rel", 200, 150), "t": ("Tree", 200, 340), "l": ("Tree", 440, 130, "Clean tree"),
                   "b": ("TS", 700, 40, "Bien probado"), "m": ("TS", 700, 300, "Mal probado")},
           [("d", DATA, "r", DATA), ("r", PRE, "l", PRE), ("d", DATA, "b", DATA), ("l", LEA, "b", LEA), ("t", LEA, "b", LEA),
            ("r", "Reliable Data", "m", DATA), ("t", LEA, "m", LEA)])
    ayuda = [("d", DATA, "e", DATA), ("t", LEA, "e", LEA)]
    prueba = [("d", DATA, "ts", DATA), ("t", LEA, "ts", LEA), ("e", LEA, "ts", LEA)]
    sitio = {"d": ("File", 0, 0), "t": ("Tree", 0, 170), "ts": ("TS", 480, 170)}
    dibuja("wf5", {**sitio, "e": ("Enh", 240, 0)}, ayuda + prueba)
    dibuja("wf6", {"d": ("File", 0, 0), "t": ("Tree", 0, 130), "e": ("Sub", 230, 65)}, ayuda)
    dibuja("wf7", {**sitio, "e": ("Sub", 240, 0), "lr": ("LR", 240, 260), "c": ("Sup", 700, 170)},
           ayuda + prueba + [("lr", LEA, "ts", LEA), ("ts", RES, "c", RES)])
    dibuja("wf8", {"d": ("File", 0, 60), "v": ("Var", 220, 0), "a": ("Azar", 220, 130), "w": ("Var", 440, 130, "Con las clases barajadas")},
           [("d", DATA, "v", DATA), ("d", DATA, "a", DATA), ("a", DATA, "w", DATA)])
    dibuja("wf9", {"d": ("File", 0, 60), "f": ("Fea", 210, 0), "n": ("Tree", 420, 0, "Tree, new columns"),
                   "t": ("Tree", 420, 140), "ts": ("TS", 650, 60)},
           [("d", DATA, "f", DATA), ("f", PRE, "n", PRE), ("n", LEA, "ts", LEA), ("t", LEA, "ts", LEA),
            ("d", DATA, "ts", DATA)])
    dibuja("wf10", {"d": ("File", 0, 0), "t": ("NB", 0, 130), "e": ("Spl", 230, 65)}, ayuda)


if __name__ == "__main__":
    for n_ in ("classspace", "neighborhoodexplorer", "xnn", "rowreliability", "neighborhoodfeatures", "enhancedlearner",
               "classsplitter", "subproblemlearner", "neighborhoodsubset", "supportconfidence"):
        icono(n_)
    for lamina in (idea, perfil, escala, tipos, trampa, partes, workflows, ejemplos):
        lamina()
    assert not errores
