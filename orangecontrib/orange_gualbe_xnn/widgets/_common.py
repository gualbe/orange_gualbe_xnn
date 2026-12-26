# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Piezas comunes de los widgets: formatos, ejes, gráficos y ajustes."""
import copy
import html
import math
import numbers

import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QEvent, QSize, Qt
from AnyQt.QtGui import QColor, QPalette
from AnyQt.QtWidgets import QLabel, QLineEdit, QVBoxLayout, QWidget

from Orange.widgets.visualize.utils.plotutils import PlotWidget

from ..i18n import get_language

BLUE, ORANGE, RED, GREY = "#3F78B8", "#E08A2B", "#D64545", "#8A8A8A"


# -- formatos -------------------------------------------------------------------------

def num(value, digits=2):
    """Número con ``digits`` decimales, separador de miles y la coma del idioma activo."""
    if value is None or not math.isfinite(value):
        return "–"
    text = "{:,.{}f}".format(round(value, digits) + 0., digits)         # sin «−0»
    if get_language() == "es":
        text = text.translate(str.maketrans(",.", ".,"))
    return text.replace("-", "−")


def short(value, digits=3):
    """Número con ``digits`` cifras significativas, sin notación científica."""
    if value is None or not math.isfinite(value):
        return "–"
    if not value:
        return "0"
    return num(value, max(digits - 1 - int(math.floor(math.log10(abs(value)))), 0))


def percent(value, digits=0):
    return "–" if value is None or not math.isfinite(value) else num(100 * value, digits) + "\u00a0%"


def esc(text):
    return html.escape(str(text))


def brief(text, most=40):
    """Un nombre largo, sin su parte de en medio: lo que distingue a dos suele estar en una punta."""
    text = str(text)
    head = (most - 1) // 2
    return text if len(text) <= most else text[:head] + "…" + text[head + 1 - most:]


def dot(color, sign="●"):
    """Un punto de color para las leyendas escritas."""
    return "<span style='color:%s'>%s</span>" % (pg.mkColor(color).name(), sign)


def is_dark(widget):
    return widget.palette().color(QPalette.ColorRole.Base).lightness() < 128


def class_colors(var, dark=False):
    """El color de cada clase, el que tenga en Orange. En oscuro, los más oscuros se aclaran."""
    out = []
    for rgb in var.colors[:len(var.values)]:
        c = QColor(*(int(v) for v in rgb))
        if dark and c.lightness() < 110:
            c = QColor.fromHsl(max(c.hslHue(), 0), c.hslSaturation(), 130)
        out.append(c)
    return out


def legible(color, dark=False):
    """El mismo color, para escribir con él: los claros se oscurecen si el fondo es blanco."""
    c = QColor(color)
    shine = .3 * c.red() + .59 * c.green() + .11 * c.blue()
    return c if dark or shine <= 140 else c.darker(int(100 * shine / 125))


def mix(color, other, part):
    """``part`` de ``color`` y el resto de ``other``."""
    a, b = QColor(color), QColor(other)
    return QColor(*(int(round(part * u + (1 - part) * v))
                    for u, v in zip(a.getRgb()[:3], b.getRgb()[:3])))


def dark_ink(widget, alpha=255):
    """Color del texto del tema activo."""
    ink = widget.palette().color(QPalette.ColorRole.Text)
    ink.setAlpha(alpha)
    return ink


def rule(value, color, angle=90, dash=True, width=2, movable=False):
    pen = pg.mkPen(color, width=width,
                   style=Qt.PenStyle.DashLine if dash else Qt.PenStyle.SolidLine)
    line = pg.InfiniteLine(value, angle=angle, pen=pen, movable=movable)
    line.setZValue(20)
    return line


# -- gráficos -------------------------------------------------------------------------

class NumberAxis(pg.AxisItem):
    """Eje lineal con la coma decimal del idioma activo. ``whole``: solo números enteros."""
    whole = False

    def tickSpacing(self, low, high, size):
        steps = super().tickSpacing(low, high, size)
        if not self.whole:
            return steps
        return [s for s in steps if s[0] >= 1 and float(s[0]).is_integer()] or [(1, 0)]

    def tickStrings(self, values, scale, spacing):
        digits = max(0, math.ceil(-math.log10(spacing))) if spacing > 0 else 0
        return [num(v * scale, digits) for v in values]


class Plot(PlotWidget):
    """Gráfico con el título fuera (``framed()``): dentro, uno largo ensancha el dibujo y lo
    corta."""

    def framed(self):
        self.heading = Note()
        self.heading.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        frame = QWidget()
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(0, 2, 0, 0)
        lay.setSpacing(2)
        lay.addWidget(self.heading)
        lay.addWidget(self, 1)
        return frame

    def set_heading(self, text, color=GREY):
        self.heading.setText("<span style='color:%s'>%s</span>" % (color, text) if text else "")


def plot(left=None, bottom=None, mouse=False):
    axes = {k: v for k, v in (("left", left or NumberAxis("left")),
                              ("bottom", bottom or NumberAxis("bottom"))) if v is not None}
    out = Plot(axisItems=axes)
    out.setMouseEnabled(mouse, mouse)
    out.hideButtons()
    out.setMenuEnabled(False)
    out.showGrid(True, True, .12)
    return out


# -- textos ---------------------------------------------------------------------------

NOTE_WIDTH = 270         # lo más ancho que pide una nota: el panel izquierdo no crece después


class Entry(QLineEdit):
    """Una línea para escribir. El tema oscuro de Orange no dice de qué color es la pista de lo que va
    dentro, y sale negra sobre negro."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._tint()

    def _tint(self):
        palette = self.palette()
        ink = palette.color(QPalette.ColorRole.Text)
        ink.setAlpha(120)
        if palette.color(QPalette.ColorRole.PlaceholderText) != ink:
            palette.setColor(QPalette.ColorRole.PlaceholderText, ink)
            self.setPalette(palette)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self._tint()


class Note(QLabel):
    """Texto con formato que ocupa lo que necesita y deja abrir sus enlaces."""

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setWordWrap(True)
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setOpenExternalLinks(True)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)

    def sizeHint(self):
        size = super().sizeHint()
        if size.width() > NOTE_WIDTH:
            size = QSize(NOTE_WIDTH, self.heightForWidth(NOTE_WIDTH))
        return size


# -- ajustes guardados ----------------------------------------------------------------

def one_of(values):
    values = list(values)

    def check(v):
        if v not in values:
            raise ValueError(v)
        return v
    return check


def number(low=None, high=None, kind=float):
    """Número finito recortado a ``[low, high]``."""
    def check(v):
        if isinstance(v, (bool, np.bool_)) or not isinstance(v, numbers.Real) \
                or not math.isfinite(v):
            raise ValueError(v)
        v = kind(v)
        v = v if low is None else max(kind(low), v)
        return v if high is None else min(kind(high), v)
    return check


def boolean(v):
    if isinstance(v, (bool, np.bool_)) or (isinstance(v, numbers.Integral) and v in (0, 1)):
        return bool(v)
    raise ValueError(v)


def text(v):
    if not isinstance(v, str):
        raise ValueError(v)
    return v


def sanitize_settings(widget, rules):
    """Un ajuste guardado que ya no vale vuelve a su valor por defecto, sin romper el widget."""
    settings = type(widget).settingsHandler.provider.settings
    for name, check in rules.items():
        try:
            setattr(widget, name, check(getattr(widget, name)))
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            setattr(widget, name, copy.deepcopy(settings[name].default))
