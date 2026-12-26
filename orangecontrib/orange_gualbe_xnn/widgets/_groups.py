# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Lo común de los dos widgets que reparten filas: un mapa por grupos, su tabla y la comparación."""
import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtWidgets import QHBoxLayout, QScrollArea, QFrame, QSplitter, QWidget

from ._chart import SHAPES, PointsPlot, naming, row_name
from ._common import dark_ink, is_dark, legible
from ._enhancer import EnhancerWidget
from ._table import Table

#: formas de los grupos, para distinguirlos también sin color
FORMS = SHAPES[:3] + ("s", "star", "p", "h", "t", "+", "t2")


class GroupsWidget(EnhancerWidget, openclass=True):
    """Las subclases definen ``group_style(r)``: grupo y color de cada fila del mapa."""

    def _main(self):
        self.map_view = PointsPlot()
        self.map_view.setMinimumSize(210, 180)
        self.map_view.picked.connect(self._picked_row)
        self.map_view.pointed.connect(self._pointed)
        self.groups_table = Table(wrap=True)
        self.groups_table.pointed.connect(self._picked_group)
        self.groups_table.setMinimumSize(170, 90)
        self.focus = -1                             # el grupo que se destaca
        self.naming = None
        top = QWidget()
        lay = QHBoxLayout(top)
        lay.setContentsMargins(0, 0, 0, 0)
        across = QSplitter(Qt.Orientation.Horizontal)
        across.addWidget(self.map_view.framed())
        across.addWidget(self.groups_table)
        across.setSizes([300, 570])
        lay.addWidget(across)
        area = QScrollArea(widgetResizable=True, frameShape=QFrame.Shape.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setWidget(self.versus_box)
        area.setMinimumHeight(150)
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(top)
        split.addWidget(area)
        split.setSizes([400, 260])
        split.setStretchFactor(0, 1)
        self.mainArea.layout().addWidget(split)

    def group_style(self, r):
        """``(grupo de cada fila, color de cada grupo)``."""
        raise NotImplementedError

    def show_look(self, r):
        self.focus = -1
        look = None if r is None else r.look
        self.naming = None if r is None else naming(r.data)
        self.map_view.on = -1
        if look is None:
            self.map_view.set_points(np.zeros((0, 2)))
            return
        low, high = look.xy.min(axis=0), look.xy.max(axis=0)
        gap = np.maximum((high - low) * .05, 1e-9)
        self.map_view.home = (low[0] - gap[0], high[0] + gap[0]), (low[1] - gap[1], high[1] + gap[1])
        self.map_view.go_home()

    def draw_map(self):
        r = self.found
        look = None if r is None else r.look
        if look is None:
            self.map_view.set_points(np.zeros((0, 2)))
            self.map_view.set_heading("")
            return
        group, colors = self.group_style(r)
        dark = is_dark(self)
        soft = self.focus >= 0
        brushes, pens = [], []
        for color in colors:
            c = pg.mkColor(color)
            c.setAlpha(190)
            brushes.append(pg.mkBrush(c))
            pens.append(pg.mkPen(legible(color, dark), width=1))
        faint = dark_ink(self, 28)
        off, none = pg.mkBrush(faint), pg.mkPen(None)
        shown = (group >= 0) & (~soft | (group == self.focus))
        few = len(group) <= 5000
        self.map_view.set_points(
            look.xy, symbol=[FORMS[g % len(FORMS)] if g >= 0 else "o" for g in group],
            size=8 if few else 5, brush=[brushes[g] if on else off for g, on in zip(group, shown)],
            pen=[pens[g] if on and few else none for g, on in zip(group, shown)])

    def _pointed(self, i):
        r = self.found
        if r is None or r.look is None or i < 0:
            self.map_view.setToolTip("")
            return
        self.map_view.setToolTip("%s · %s" % (row_name(r.data, i, self.naming), self.row_text(r, i)))

    def row_text(self, r, i):
        raise NotImplementedError

    def _picked_row(self, hit, _):
        r = self.found
        if r is None or r.look is None:
            return
        group, _ = self.group_style(r)
        self._focus(int(group[hit[0]]) if len(hit) else -1)

    def _picked_group(self, i):
        self._focus(i)

    def _focus(self, g):
        """Destaca un grupo; pulsar en un sitio vacío del mapa los enseña todos."""
        self.focus = g
        self.groups_table.go_to(g)
        self.draw_map()

    def sizeHint(self):
        return QSize(1180, 740)


__all__ = ["FORMS", "GroupsWidget"]
