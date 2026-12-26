# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""El dibujo de puntos que se señalan y se eligen con el ratón, y lo que comparten los widgets que
enseñan filas: su color, su forma, su nombre y la huella de su tabla."""
import zlib

import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QPointF, Qt, pyqtSignal

from Orange.data import StringVariable

from ..core.space import dense
from ..i18n import get_language, tr
from ._common import GREY, Plot, esc, percent

#: forma de cada tipo de fila (y de las que no tienen clase) en el dibujo y en los textos
SHAPES = ("o", "d", "t1", "x")
SIGNS = ("●", "◆", "▲", "✕")
SIZES = np.array((8., 10., 11., 11.))
NEW_SHAPE, NEW_SIGN = "s", "□"


class PointsBox(pg.ViewBox):
    """Arrastrar elige, la rueda amplía y el doble clic vuelve a enseñarlo todo."""
    boxed = pyqtSignal(object, object)          # rectángulo y teclas
    clicked = pyqtSignal(object, object)        # punto y teclas
    fit = pyqtSignal()

    def __init__(self):
        super().__init__(enableMenu=False)
        self._rubber = None

    def mouseDragEvent(self, ev, axis=None):
        if ev.button() != Qt.MouseButton.LeftButton:
            ev.ignore()
            return
        ev.accept()
        a, b = self.mapToView(ev.buttonDownPos()), self.mapToView(ev.pos())
        x0, x1 = sorted((a.x(), b.x()))
        y0, y1 = sorted((a.y(), b.y()))
        if self._rubber is not None:
            self.removeItem(self._rubber)
            self._rubber = None
        if ev.isFinish():
            self.boxed.emit((x0, x1, y0, y1), ev.modifiers())
            return
        self._rubber = pg.QtWidgets.QGraphicsRectItem(x0, y0, x1 - x0, y1 - y0)
        self._rubber.setPen(pg.mkPen(GREY, style=Qt.PenStyle.DashLine))
        self._rubber.setBrush(pg.mkBrush(63, 120, 184, 40))
        self._rubber.setZValue(90)
        self.addItem(self._rubber, ignoreBounds=True)

    def mouseClickEvent(self, ev):
        if ev.button() != Qt.MouseButton.LeftButton:
            return
        ev.accept()
        if ev.double():
            self.fit.emit()
        else:
            self.clicked.emit(self.mapToView(ev.pos()), ev.modifiers())


class PointsPlot(Plot):
    """Un punto por fila. ``pointed`` da la fila que hay bajo el ratón (−1, ninguna); ``picked``, las
    elegidas con un clic o un rectángulo y las teclas."""
    pointed = pyqtSignal(int)
    picked = pyqtSignal(object, object)
    REACH = 12                                  # píxeles

    def __init__(self):
        self.box = PointsBox()
        super().__init__(viewBox=self.box)
        self.hideButtons()
        for side in ("left", "bottom"):
            self.hideAxis(side)
        self.xy, self.on = np.zeros((0, 2)), -1
        self.home = (0, 1), (0, 1)
        self.dots = pg.ScatterPlotItem(pxMode=True)
        self.dots.setZValue(10)
        self.addItem(self.dots)
        self.box.boxed.connect(self._boxed)
        self.box.clicked.connect(self._clicked)
        self.box.fit.connect(self.go_home)
        self.scene().sigMouseMoved.connect(self._moved)

    def go_home(self):
        self.setRange(xRange=self.home[0], yRange=self.home[1], padding=0)

    def set_points(self, xy, **style):
        self.xy = np.asarray(xy, float).reshape(-1, 2)
        self.dots.setData(x=self.xy[:, 0], y=self.xy[:, 1], **style)

    def at(self, point):
        """La fila más cercana a un punto del dibujo, si está a mano."""
        if not len(self.xy):
            return -1
        px, py = self.box.viewPixelSize()
        d = np.hypot((self.xy[:, 0] - point.x()) / px, (self.xy[:, 1] - point.y()) / py)
        i = int(d.argmin())
        return i if d[i] <= self.REACH else -1

    def _moved(self, pos):
        i = self.at(self.box.mapSceneToView(pos)) if self.box.sceneBoundingRect().contains(pos) else -1
        self.point(i)

    def point(self, i):
        if i != self.on:
            self.on = i
            self.pointed.emit(i)

    def leaveEvent(self, ev):
        super().leaveEvent(ev)
        self.point(-1)

    def _clicked(self, point, keys):
        i = self.at(point)
        self.picked.emit(np.array([] if i < 0 else [i], int), keys)

    def _boxed(self, limits, keys):
        x0, x1, y0, y1 = limits
        x, y = self.xy.T
        self.picked.emit(np.flatnonzero((x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)), keys)


def choose(selected, hit, keys):
    """Lo elegido (máscara) tras elegir ``hit``: Mayúsculas añade; Control (Comando) cambia."""
    out = selected.copy()
    if keys & Qt.KeyboardModifier.ShiftModifier:
        out[hit] = True
    elif keys & Qt.KeyboardModifier.ControlModifier:
        out[hit] = ~out[hit]
    else:
        out[:] = False
        out[hit] = True
    return out


def spokes(centre, others):
    """Las líneas de un punto a otros, para dibujarlas de una vez."""
    x = np.empty((len(others) * 2, 2))
    x[::2], x[1::2] = centre, others
    return x


def label(html, xy, anchor, color=None):
    item = pg.TextItem(html=html, anchor=anchor, color=color)
    item.setPos(QPointF(*xy))
    item.setZValue(30)
    return item


# -- filas ----------------------------------------------------------------------------

def mark(table):
    """Huella de una tabla: lo que se eligió en una no vale para otra."""
    out = zlib.crc32(np.ascontiguousarray(dense(table.X)).tobytes())
    return [len(table), zlib.crc32(np.ascontiguousarray(np.asarray(table.Y, float)).tobytes(), out)]


def naming(table):
    """La meta de texto que mejor nombra las filas: la que menos se repite."""
    best, most = None, 0
    for var in table.domain.metas:
        if isinstance(var, StringVariable):
            n = len(set(map(str, table.get_column(var)[:2000])))
            if n > most and n > 1:
                best, most = var, n
    return best


def row_name(table, i, var=None, form=None, position=None):
    """«Fila 12 · nombre». ``form`` y ``position``, para las que se llaman de otra manera."""
    name = (form or tr("Row {}")).format((i if position is None else position) + 1)
    if var is not None:
        said = str(table[int(i)][var])
        if said not in ("", "?"):
            name += " · " + (said if len(said) <= 40 else said[:39] + "…")
    return name


def value_text(var, v):
    """El valor de una variable tal como lo enseña Orange, con la coma del idioma."""
    if not np.isfinite(v):
        return "?"
    out = var.str_val(v)
    return out.replace(".", ",") if var.is_continuous and not var.is_time \
        and get_language() == "es" else out


def spread_text(p, names, most=4):
    """Un perfil en palabras: «setosa 70 %, virginica 30 %»."""
    order = [i for i in np.argsort(-p, kind="stable") if p[i] > .0005][:most]
    return ", ".join("%s %s" % (esc(names[i]), percent(p[i])) for i in order)


__all__ = ["NEW_SHAPE", "NEW_SIGN", "PointsPlot", "SHAPES", "SIGNS", "SIZES", "choose", "label",
           "mark", "naming", "row_name", "spokes", "spread_text", "value_text"]
