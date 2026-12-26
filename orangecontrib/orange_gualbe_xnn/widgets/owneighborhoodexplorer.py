# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Una fila y sus vecinos: quiénes son, qué votan y qué variables los acercan o los separan."""
import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtGui import QColor
from AnyQt.QtWidgets import QHBoxLayout, QPushButton, QSpinBox, QSplitter, QVBoxLayout, QWidget

from Orange.data import Table as Data
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Output

from ..core.around import Around, join, wheel
from ..core.neighbors import DISTANCE, UNIFORM
from ..core.profile import TYPES, Study, types_of
from ..core.tables import add_metas, number as number_var
from ..i18n import LocalizedMessage, say, tr
from ._base import DISTANCE_RULES, XnnWidget, feed
from ._chart import SIGNS, PointsPlot, label, naming, row_name, spokes, spread_text, value_text
from ._common import (BLUE, GREY, RED, Note, boolean, class_colors, dark_ink, dot, esc, is_dark, legible, num,
                      number, percent, sanitize_settings, short)
from ._table import Column, Table

MOST_DRAWN = 200                # vecinos que se dibujan como mucho
FAR = 2.5                       # hasta dónde se dibuja: veces la distancia del vecino más lejano


class Findings:
    """La tabla (con las filas nuevas al final) y su estudio."""


def _look(data, extra, k, metric, scaling, state):
    progress, stop = feed(state)
    r = Findings()
    new = None
    r.data, r.at, r.own = data, np.arange(len(data)), len(data)
    if extra is not None:
        r.data, new, r.at = join(data, extra)
    r.study = Study(r.data, k, metric, scaling, should_stop=stop, progress=progress, new=new)
    r.reach = r.study.reach(k)
    r.usual = np.sort(r.reach[r.study.trained])
    r.kind = types_of(r.study.own_share(k)) if r.study.discrete else None
    return r


class OWNeighborhoodExplorer(XnnWidget):
    name = "Neighborhood Explorer"
    description = "One row and its neighbors: who they are, how they vote and which variables bring " \
                  "them together or keep them apart."
    icon = "icons/owneighborhoodexplorer.svg"
    priority = 20
    keywords = ["knn", "nearest neighbors", "distance", "explain", "vecinos", "xnn"]

    class Inputs:
        data = Input("Data", Data, default=True)
        new = Input("New Data", Data)

    class Outputs:
        neighbors = Output("Neighbors", Data, default=True)
        row = Output("Selected Row", Data)

    k = Setting(10)
    by_distance = Setting(False)
    auto_apply = Setting(True)
    #: qué fila se mira: su sitio en Data, o en New Data si la hay
    position = Setting(0, schema_only=True)

    want_main_area = True

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(DISTANCE_RULES, k=number(1, 200, int), by_distance=boolean,
                                     auto_apply=boolean, position=number(0, None, int)))
        self.data = self.extra = self.found = self.around = self.naming = None
        self.other = None                   # la fila con la que se compara
        self.drawn = np.zeros(0, int)
        self.items = []

        box = self.tbox(self.controlArea, "Row")
        self.row_spin = QSpinBox(minimum=1, maximum=1, keyboardTracking=False)
        self.row_spin.valueChanged.connect(lambda v: self.go(v - 1))
        self.back, self.next_ = (QPushButton(t, autoDefault=False) for t in ("‹", "›"))
        self.back.clicked.connect(lambda: self.go(self.position - 1))
        self.next_.clicked.connect(lambda: self.go(self.position + 1))
        line = QHBoxLayout()
        for w, part in ((self.back, 0), (self.row_spin, 1), (self.next_, 0)):
            line.addWidget(w, part)
        for b in (self.back, self.next_):
            b.setFixedWidth(44)
        box.layout().addLayout(line)
        self.who = Note()
        box.layout().addWidget(self.who)

        box = self.tbox(self.controlArea, "Neighbors")
        row = self.trow(box, "How many")
        self.k_spin = QSpinBox(minimum=1, maximum=200, value=self.k, keyboardTracking=False)
        self.k_spin.valueChanged.connect(self._k_changed)
        row.layout().addWidget(self.k_spin)
        self.tcheck(box, "by_distance", "The nearer, the more it counts", callback=self._around)
        self.distance_box(self.run)
        box = self.tbox(self.controlArea, "In short")
        self.verdict = Note()
        box.layout().addWidget(self.verdict)
        self.stop_box()
        gui.rubber(self.controlArea)
        self.send_box("auto_apply", self.commit)

        self.wheel = PointsPlot()
        self.wheel.setMinimumSize(220, 180)
        self.wheel.setAspectLocked(True)
        self.wheel.picked.connect(self._picked)
        self.wheel.pointed.connect(self._pointed)
        self.near_table, self.foe_table, self.part_table = Table(), Table(), Table()
        self.titles = []
        right = QSplitter(Qt.Orientation.Vertical)
        for t in (self.near_table, self.foe_table):
            right.addWidget(self._titled(t))
        left = QSplitter(Qt.Orientation.Vertical)
        left.addWidget(self.wheel.framed())
        left.addWidget(self._titled(self.part_table))
        left.setStretchFactor(0, 3)
        left.setStretchFactor(1, 2)
        right.setStretchFactor(0, 5)
        right.setStretchFactor(1, 3)
        self.foe_frame = right.widget(1)
        whole = QSplitter(Qt.Orientation.Horizontal)
        whole.addWidget(left)
        whole.addWidget(right)
        whole.setSizes([500, 460])
        whole.setStretchFactor(0, 3)
        whole.setStretchFactor(1, 2)
        self.mainArea.layout().addWidget(whole)
        self.near_table.pointed.connect(lambda i: self.compare(int(self.around.rows[i])))
        self.foe_table.pointed.connect(lambda i: self.compare(int(self.around.foe[self.shown_foes[i]])))
        self.shown_foes = []
        self.i18n_init("neighborhoodexplorer")
        self.retranslate_dynamic()

    def _titled(self, table):
        frame, title = QWidget(), Note()
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(0, 2, 0, 0)
        lay.setSpacing(2)
        lay.addWidget(title)
        lay.addWidget(table, 1)
        table.setMinimumSize(130, 70)
        table.title = title
        return frame

    # -- entradas

    @Inputs.data
    def set_data(self, data):
        self.data = data

    @Inputs.new
    def set_new(self, data):
        self.extra = data

    def handleNewSignals(self):
        self.naming = None if self.data is None else naming(self.data)
        self.other = None
        self.halt()
        self.forget_found()
        self.run()

    def _k_changed(self, value):
        self.k = value
        self.run()

    def run(self):
        self.halt()
        self.clear_notes()
        if self.data is None:
            self._show(None)
            if self.extra is not None:
                self.say(self.Information.note, "The neighbors are looked for in Data, which is missing.")
            return
        self.launch(_look, self.data, self.extra if self.extra is not None and len(self.extra) else None,
                    self.k, self.metric_key, self.scaling_key)

    def failed(self):
        self._show(None)

    def completed(self, r):
        if self.k >= len(r.study.trained):
            self.say_all(self.Information.note, [LocalizedMessage(
                "There are only {} rows: all of them are neighbors.", len(r.study.trained))])
        self._show(r)

    def _show(self, r):
        self._set_found(r)
        self.commit.deferred()

    def forget_found(self):
        self._set_found(None)

    def _set_found(self, r):
        self.found = r
        n = 1 if r is None else len(r.at)
        self.row_spin.blockSignals(True)
        self.row_spin.setRange(1, n)
        if r is not None:
            self.position = min(self.position, n - 1)
        self.row_spin.setValue(self.position + 1 if r is not None else 1)
        self.row_spin.blockSignals(False)
        self._look_around()

    def go(self, position):
        r = self.found
        if r is None or not 0 <= position < len(r.at):
            return
        self.position = position
        self.row_spin.blockSignals(True)
        self.row_spin.setValue(position + 1)
        self.row_spin.blockSignals(False)
        self.other = None
        self._around()

    def _around(self):
        self._look_around()
        self.commit.deferred()

    def _look_around(self):
        r = self.found
        on = r is not None
        self.row_spin.setEnabled(on)
        self.back.setEnabled(on and self.position > 0)
        self.next_.setEnabled(on and self.position < len(r.at) - 1)
        if on:
            a = self.around = Around(r.study, int(r.at[self.position]), self.k,
                                     DISTANCE if self.by_distance else UNIFORM)
            known = list(a.rows) + ([] if a.foe is None else [f for f in a.foe if f >= 0])
            if self.other not in known:
                self.other = self._rival()
        else:
            self.around = self.other = None
        self.retranslate_dynamic()

    def _rival(self):
        """Con quién se compara de entrada: el más cercano de otra clase, o el primer vecino."""
        a, y = self.around, self.found.study.y[self.around.i]
        if a.foe is not None and np.isfinite(y):
            d = a.foe_dist.copy()
            d[int(y)] = np.inf
            if np.isfinite(d.min()):
                return int(a.foe[d.argmin()])
        return int(a.rows[0]) if len(a.rows) else None

    def compare(self, row):
        if row != self.other:
            self.other = row
            self._fill_parts()
            self._draw()

    # -- nombres y colores

    def _name(self, i):
        r = self.found
        if i >= r.own:
            return row_name(r.data, i, self.naming, tr("New row {}"), np.flatnonzero(r.at == i)[0])
        return row_name(self.data, i, self.naming)

    def _color(self, i):
        s = self.found.study
        if not s.discrete or not np.isfinite(s.y[i]):
            return QColor(GREY if s.discrete else BLUE)
        return self.colors[int(s.y[i])]

    def _class_text(self, i):
        var, y = self.data.domain.class_var, self.found.study.y[i]
        return "?" if var is None or not np.isfinite(y) else value_text(var, y)

    # -- lo que se ve

    def retranslate_dynamic(self):
        r = self.found
        self.colors = class_colors(self.data.domain.class_var, is_dark(self)) \
            if r is not None and r.study.discrete else []
        self._fill_near()
        self._fill_foes()
        self._fill_parts()
        self._draw()
        self._tell()

    def _fill_near(self):
        a, t = self.around, self.near_table
        if a is None:
            t.title.setText("")
            t.fill([], 0)
            return
        s = self.found.study
        far = a.dist.max(initial=0) or 1
        most = a.vote.max(initial=0) or 1
        columns = [Column("#", lambda i: str(i + 1)),
                   Column(tr("Row"), lambda i: self._name(int(a.rows[i])))]
        if self.data.domain.class_var is not None:
            columns.append(Column(self.data.domain.class_var.name,
                                  lambda i: self._class_text(int(a.rows[i])),
                                  ink=(lambda i: self._color(int(a.rows[i]))) if s.discrete else None))
        columns += [Column(tr("Distance"), lambda i: short(a.dist[i]), bar=lambda i: a.dist[i] / far,
                           ink=lambda i: GREY),
                    Column(tr("Vote"), lambda i: percent(a.vote[i], 1), bar=lambda i: a.vote[i] / most,
                           ink=lambda i: self._color(int(a.rows[i])))]
        t.fill(columns, len(a.rows))
        out = "<b>%s</b>" % say("Its {} neighbors", num(min(self.k, len(a.rows)), 0))
        if len(a.rows) > self.k:
            out += " (%s)" % tr("the last ones are tied and share the vote")
        t.title.setText(out)

    def _fill_foes(self):
        a, t = self.around, self.foe_table
        self.foe_frame.setVisible(a is None or a.foe is not None)
        if a is None or a.foe is None:
            t.title.setText("")
            t.fill([], 0)
            return
        order = self.shown_foes = [int(c) for c in np.argsort(a.foe_dist, kind="stable") if a.foe[c] >= 0]
        names, first = self.data.domain.class_var.values, a.foe_dist[order[0]] if order else 1
        far = a.foe_dist[order[-1]] if order else 1

        def times(i):
            d = a.foe_dist[order[i]]
            return "×" + num(d / first, 2) if first > 0 else "–"
        t.fill([Column(tr("Class"), lambda i: names[order[i]], ink=lambda i: self.colors[order[i]]),
                Column(tr("Row"), lambda i: self._name(int(a.foe[order[i]]))),
                Column(tr("Distance"), lambda i: short(a.foe_dist[order[i]]),
                       bar=lambda i: a.foe_dist[order[i]] / (far or 1), ink=lambda i: GREY),
                Column(tr("Times"), times,
                       tip=lambda i: tr("How many times as far as the first one"))], len(order))
        t.title.setText("<b>%s</b>" % tr("The nearest row of each class"))

    def _fill_parts(self):
        a, r, t, o = self.around, self.found, self.part_table, self.other
        if a is None or o is None:
            t.title.setText("")
            t.fill([], 0)
            return
        space, i = r.study.space, a.i
        part = space.shares(r.study.x[i], r.study.x[o])[0]
        order = np.argsort(-part, kind="stable")
        names = [space.names[j] for j in order]
        variables = [self.data.domain[n] for n in names]

        def value(row):
            return lambda j: value_text(variables[j], r.data[int(row)][variables[j]])
        most = part.max(initial=0) or 1
        t.fill([Column(tr("Variable"), lambda j: names[j]),
                Column(tr("This row"), value(i)),
                Column(self._name(o), value(o)),
                Column(tr("Part of the distance"), lambda j: percent(part[order[j]], 1),
                       bar=lambda j: part[order[j]] / most, ink=lambda j: RED)], len(names))
        cls = "" if self.data.domain.class_var is None else " (%s)" % esc(self._class_text(o))
        t.title.setText("<b>%s</b>" % tr("What separates it from {}").format(
            esc(self._name(o)) + cls))

    def _draw(self):
        v, a, r = self.wheel, self.around, self.found
        for item in self.items:
            v.removeItem(item)
        self.items = []
        v.on = -1
        if a is None:
            v.set_points(np.zeros((0, 2)))
            v.set_heading("")
            return
        edge = a.dist.max(initial=0) or 1.
        seen = min(len(a.rows), MOST_DRAWN)         # con muchos empates no cabrían
        rows, dist = list(a.rows[:seen]), list(a.dist[:seen])
        for c in range(0 if a.foe is None else len(a.foe)):
            if a.foe[c] >= 0 and a.foe[c] not in a.rows and a.foe_dist[c] <= FAR * edge:
                rows.append(int(a.foe[c]))
                dist.append(a.foe_dist[c])
        self.drawn, dist = np.array(rows, int), np.array(dist, float)
        # las idénticas se dibujan pegadas al centro, no encima
        xy = wheel(r.study.x[a.i], r.study.x[self.drawn], np.maximum(dist, .09 * edge))
        size = max(edge, dist.max(initial=0)) * 1.12
        v.home = (-size, size), (-size, size)
        turn = np.linspace(0, 2 * np.pi, 121)
        for radius, dashed in ((edge, True), (edge / 2, False)):
            self._put(pg.PlotCurveItem(radius * np.cos(turn), radius * np.sin(turn), pen=pg.mkPen(
                dark_ink(self, 150 if dashed else 45), width=1,
                style=Qt.PenStyle.DashLine if dashed else Qt.PenStyle.SolidLine)))
        self._put(label("<small style='color:%s'>%s</small>" % (GREY, short(a.dist.max(initial=0))),
                        (0, -edge), (.5, 0)))
        most = a.vote.max(initial=0) or 1
        for j in range(seen):
            ink = QColor(self._color(int(a.rows[j])))
            ink.setAlpha(150)
            line = spokes((0, 0), xy[j:j + 1])
            self._put(pg.PlotCurveItem(line[:, 0], line[:, 1],
                                       pen=pg.mkPen(ink, width=.6 + 2.4 * a.vote[j] / most)))
        inside = np.arange(len(self.drawn)) < seen
        dark = is_dark(self)
        v.set_points(
            xy, symbol="o", size=[11 if i else 9 for i in inside],
            brush=[pg.mkBrush(self._color(int(i)) if on else None) for i, on in zip(self.drawn, inside)],
            pen=[pg.mkPen(legible(self._color(int(i)), dark), width=1.6) for i in self.drawn])
        me = pg.ScatterPlotItem([0], [0], symbol="star", size=20, brush=pg.mkBrush(self._color(a.i)),
                                pen=pg.mkPen(dark_ink(self), width=1.2))
        me.setZValue(15)
        self._put(me)
        hit = np.flatnonzero(self.drawn == self.other)
        if len(hit):
            ring = pg.ScatterPlotItem(xy[hit, 0], xy[hit, 1], size=18, brush=None,
                                      pen=pg.mkPen(dark_ink(self), width=1.8))
            ring.setZValue(14)
            self._put(ring)
        v.go_home()
        text = tr("The distance to the center is real; the angle only puts similar rows together.")
        if seen < len(a.rows):
            text += "<br>" + tr("{} of its {} neighbors are drawn.").format(num(seen, 0),
                                                                           num(len(a.rows), 0))
        if len(self.drawn) > seen:
            text += "<br>" + tr("Hollow: the nearest of a class that is not among the neighbors.")
        v.set_heading(text)

    def _put(self, item):
        self.wheel.addItem(item, ignoreBounds=True)
        self.items.append(item)

    def _pointed(self, i):
        self.wheel.setToolTip("" if i < 0 else "%s · %s" % (
            self._name(int(self.drawn[i])), self._class_text(int(self.drawn[i]))))

    def _picked(self, hit, _):
        if len(hit) and self.around is not None:
            self.compare(int(self.drawn[hit[0]]))

    def _tell(self):
        a, r = self.around, self.found
        if a is None:
            self.who.setText(tr("No data."))
            self.verdict.setText(tr("Connect data to look at its rows one by one. New Data can bring other "
                                    "rows, or some of the same ones.") if self.data is None else "")
            return
        s, var = r.study, self.data.domain.class_var
        name, y = "<b>%s</b>" % esc(self._name(a.i)), s.y[a.i]
        if s.discrete and np.isfinite(y):
            name += "<br>%s %s" % (dot(self.colors[int(y)]), esc(var.values[int(y)]))
            if np.isfinite(r.kind[a.i]):
                t = int(r.kind[a.i])
                name += " &nbsp; %s %s" % (SIGNS[t], tr(TYPES[t]))
        elif var is not None:
            name += "<br>%s = %s" % (esc(var.name), esc(self._class_text(a.i)))
        if len(r.at) != len(self.data) or r.own < len(r.data) or self.extra is not None:
            name += "<br>" + tr("{} of {} in New Data").format(num(self.position + 1, 0), num(len(r.at), 0))
        self.who.setText(name)
        self.verdict.setText("<br>".join(self.verdict_lines()))

    def verdict_lines(self):
        a, r = self.around, self.found
        s, y = r.study, r.study.y[a.i]
        out = []
        if s.discrete:
            out.append(tr("Its neighbors vote:") + " <b>%s</b>." % spread_text(
                a.support, self.data.domain.class_var.values))
            same = np.flatnonzero(a.dist <= 0)
            if len(same) > 1:
                own = float((s.y[a.rows[same]] == y).mean()) if np.isfinite(y) else 0
                out.append(tr("{} rows are identical to it.").format(num(len(same), 0))
                           if not np.isfinite(y) else
                           tr("{} rows are identical to it: {} of them are of its class.").format(
                               num(len(same), 0), percent(own)))
            elif np.isfinite(y) and a.foe[int(y)] >= 0:
                other = a.foe_dist.copy()
                other[int(y)] = np.inf
                c = int(other.argmin())
                if np.isfinite(other[c]):
                    ratio = other[c] / a.foe_dist[int(y)] if a.foe_dist[int(y)] > 0 else np.inf
                    said = esc(self.data.domain.class_var.values[c])
                    out.append(
                        tr("There is a row of {} at the same distance as the nearest of its own class.")
                        .format(said) if .995 < ratio < 1.005 else
                        tr("The nearest row of its own class is closer than any other: {} is {} times as "
                           "far.").format(said, num(ratio, 1)) if 1 < ratio < np.inf else
                        tr("There is an identical row of its own class.") if ratio == np.inf else
                        tr("The nearest row is of {}: its own class is {} times as far.")
                        .format(said, num(1 / ratio, 1)) if ratio > 0 else
                        tr("There is an identical row of {}.").format(said))
        elif self.data.domain.class_var is not None:
            var = self.data.domain.class_var
            out.append(tr("The average of its neighbors is <b>{}</b>.").format(
                esc(value_text(var, a.guess))))
        far = np.searchsorted(r.usual, r.reach[a.i] * (1 - 1e-9)) / len(r.usual)
        edge = a.dist.max(initial=0)
        out.append(tr("All its neighbors are identical to it.") if edge <= 0 else
                   tr("Its neighborhood reaches {}: it is one of the tightest.").format(short(edge))
                   if far < .05 else
                   tr("Its neighborhood reaches {}: farther than that of {} of the rows.").format(
                       short(edge), percent(far)))
        if far >= .95:
            out.append(tr("It is an isolated row: its neighbors are not very like it."))
        return out

    # -- salidas

    @gui.deferred
    def commit(self):
        a, r = self.around, self.found
        if a is None:
            self.Outputs.neighbors.send(None)
            self.Outputs.row.send(None)
            return
        self.Outputs.row.send(r.data[[a.i]])
        near = r.data[a.rows]
        self.Outputs.neighbors.send(add_metas(near, [
            (number_var("XNN Rank", 0), np.arange(1, len(a.rows) + 1)),
            (number_var("XNN Distance", 4), a.dist), (number_var("XNN Vote", 4), a.vote)])
            if len(near) else None)

    def send_report(self):
        if self.around is None:
            return
        self.report_items([(tr("Row"), esc(self._name(self.around.i))), (tr("Neighbors"), num(self.k, 0)),
                           (tr("Distance"), self.distance_text())])
        self.report_raw("<p>%s</p>" % "<br>".join(self.verdict_lines()))
        self.report_plot("", self.wheel.plotItem)
        for t in (self.near_table, self.foe_table, self.part_table):
            if t.rows.rowCount():
                self.report_raw(t.title.text())
                self.report_table(t)

    def sizeHint(self):
        return QSize(1200, 760)




if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWNeighborhoodExplorer).run(Data("iris"))
