# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Widget «Neighborhood Features»: lo que dice el vecindario de cada fila, como variables para un modelo."""
import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtWidgets import QSpinBox, QSplitter, QVBoxLayout, QWidget

from Orange.data import DiscreteVariable, Table as Data
from Orange.preprocess.preprocess import Preprocess
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Output

from ..core.features import NEAREST, REACH, SHARES, AddNeighborhood, Neighborhood
from ..core.neighbors import DISTANCE, UNIFORM
from ..core.profile import TYPES, types_of
from ..core.space import dense
from ..core.tables import add_metas, number as number_var
from ..core.tells import tells
from ..i18n import LocalizedError, LocalizedMessage, tr
from ._base import DISTANCE_RULES, XnnWidget, feed
from ._common import (BLUE, GREY, RED, Note, NumberAxis, boolean, brief, class_colors, dot, esc, is_dark, legible, num,
                      number, plot, sanitize_settings)
from ._table import Column, Table

PART_NAMES = (("use_shares", SHARES, "How its neighbors vote"), ("use_nearest", NEAREST, "How near each class is"),
              ("use_reach", REACH, "How far its neighborhood reaches"))


#: clases que se distinguen en el gráfico
MOST_DRAWN = 8


class Findings:
    """La tabla con las columnas nuevas y lo que dice cada columna de la clase."""


def _look(data, reference, k, parts, weights, metric, scaling, own, state):
    progress, stop = feed(state)
    r = Findings()
    r.source = data
    table = data if reference is None else reference
    if len(data) == 0:
        raise LocalizedError("There are no rows.")
    r.near = near = Neighborhood(table, k, parts, weights, metric, scaling, stop, lambda v: progress(.7 * v))
    r.known, r.lost = len(table), table.domain.class_var is None
    domain = near.extend(data.domain)
    r.data = data.transform(domain)
    r.new = [v.name for v in domain.attributes[len(data.domain.attributes):]]
    r.missing = [v.name for v in near.domain.attributes if v.name not in {a.name for a in data.domain.attributes}]
    if r.missing and len(r.missing) == len(near.domain.attributes):
        raise LocalizedError("Data and Reference Data have no variables in common.")
    var = data.domain.class_var
    r.var = var
    r.tells = None
    if var is not None:
        x = dense(r.data.X)
        y = np.asarray(data.Y, float).ravel()
        r.y, r.x = y, x
        present = np.unique(y[np.isfinite(y)]).astype(int) if var.is_discrete else None
        r.present = present
        r.tells = [tells(x[:, j], y, v.is_discrete, present) for j, v in enumerate(domain.attributes)]
    if own and near.discrete and SHARES in near.parts and var is not None and var.is_discrete:
        r.data = add_metas(r.data, _own_columns(r, near, table.domain.class_var))
    progress(1)
    return r


def _own_columns(r, near, var):
    """Lo que mira la clase de la propia fila: solo a las metas."""
    names = [var.values[c] for c in near.classes]
    share = np.full(len(r.y), np.nan)
    votes = near(r.source, alone=True)
    for i, y in enumerate(r.y):
        if np.isfinite(y) and r.var.values[int(y)] in names:
            share[i] = votes[i, names.index(r.var.values[int(y)])]
    return [(number_var("XNN Own Share"), share), (DiscreteVariable("XNN Row Type", values=TYPES), types_of(share))]


def _edges(x):
    """Los cortes del histograma. Si los valores van a saltos (votos de k vecinos), uno por salto."""
    step = float(np.median(np.diff(np.unique(x)))) if len(x) else 0
    if step > 0 and np.ptp(x) / step <= 40.5:
        n = int(round(np.ptp(x) / step))
        return x.min() + step * (np.arange(n + 2) - .5)
    return np.histogram_bin_edges(x, min(max(int(np.sqrt(len(x))), 8), 30))


class OWNeighborhoodFeatures(XnnWidget):
    name = "Neighborhood Features"
    description = "New variables with what the neighbors of each row say, for any model. The class of the row " \
                  "itself is left out."
    icon = "icons/owneighborhoodfeatures.svg"
    priority = 50
    keywords = ["feature engineering", "neighbors", "knn features", "target encoding", "preprocess", "xnn",
                "columnas"]

    class Inputs:
        data = Input("Data", Data, default=True)
        reference = Input("Reference Data", Data)

    class Outputs:
        data = Output("Data", Data)
        preprocessor = Output("Preprocessor", Preprocess, dynamic=False)

    k = Setting(10)
    by_distance = Setting(False)
    use_shares = Setting(True)
    use_nearest = Setting(True)
    use_reach = Setting(True)
    with_own = Setting(False)
    auto_apply = Setting(True)

    want_main_area = True

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(
            DISTANCE_RULES, k=number(1, 200, int), by_distance=boolean, use_shares=boolean, use_nearest=boolean,
            use_reach=boolean, with_own=boolean, auto_apply=boolean))
        self.data = self.reference = self.found = None
        self.order, self.chosen_name = [], None
        box = self.tbox(self.controlArea, "New columns")
        for attr, _, title in PART_NAMES:
            self.tcheck(box, attr, title, callback=self._changed)
        self.tcheck(box, "with_own", "As metas, what its own class says", callback=self.run,
                    tooltip="The share of its neighbors that are of its class, and its type. A model must not use "
                            "them: they give the class away.")
        box = self.tbox(self.controlArea, "Neighbors")
        row = self.trow(box, "How many")
        spin = QSpinBox(minimum=1, maximum=200, value=self.k, keyboardTracking=False)
        spin.valueChanged.connect(self._k_changed)
        row.layout().addWidget(spin)
        self.tcheck(box, "by_distance", "The nearer, the more it counts", callback=self._changed)
        self.distance_box(self._changed)
        box = self.tbox(self.controlArea, "In short")
        self.verdict = Note()
        box.layout().addWidget(self.verdict)
        self.stop_box()
        gui.rubber(self.controlArea)
        self.send_box("auto_apply", self.commit)

        self.list, self.title = Table(sortable=True), Note()
        self.list.pointed.connect(self._pointed)
        side = QWidget()
        lay = QVBoxLayout(side)
        lay.setContentsMargins(0, 2, 0, 0)
        lay.addWidget(self.title)
        lay.addWidget(self.list, 1)
        self.view = plot(NumberAxis("left"), NumberAxis("bottom"))
        self.view.setMinimumSize(240, 180)
        split = QSplitter(Qt.Orientation.Horizontal)
        split.addWidget(side)
        split.addWidget(self.view.framed())
        split.setSizes([430, 430])
        self.mainArea.layout().addWidget(split)
        self.i18n_init("neighborhoodfeatures")
        self.retranslate_dynamic()
        self._later(self._send_preprocessor)

    def _k_changed(self, value):
        self.k = value
        self._changed()

    def _changed(self):
        if not self.parts():
            self.use_shares = True                  # sin ninguna no hay nada que añadir
        self.run()

    def parts(self):
        return tuple(p for attr, p, _ in PART_NAMES if getattr(self, attr))

    # -- entradas

    @Inputs.data
    def set_data(self, data):
        self.data = data
        self.halt()
        self.forget_found()

    @Inputs.reference
    def set_reference(self, data):
        self.reference = data
        self.halt()
        self.forget_found()

    def handleNewSignals(self):
        self.run()

    def _weights(self):
        return DISTANCE if self.by_distance else UNIFORM

    def _send_preprocessor(self):
        self.Outputs.preprocessor.send(AddNeighborhood(self.k, self.parts(), self._weights(), self.metric_key,
                                                       self.scaling_key))

    def run(self):
        self.halt()
        self.clear_notes()
        self._send_preprocessor()
        if self.data is None:
            self._show(None)
            return
        self.launch(_look, self.data, self.reference, self.k, self.parts(), self._weights(), self.metric_key,
                    self.scaling_key, self.with_own)

    def failed(self):
        self._show(None)

    def completed(self, r):
        notes = []
        if r.near.k < self.k:
            notes.append(LocalizedMessage(
                "There are only {} rows, so the number of neighbors is lowered to {}: with more, the class would be "
                "given away.",
                r.known, r.near.k))
        if r.lost:
            notes.append(LocalizedMessage("Without a target variable, only how far the neighborhood reaches can "
                                          "be measured."))
        if r.missing:
            notes.append(LocalizedMessage("These variables are missing in Data and count as unknown: {}.",
                                          ", ".join(r.missing[:5]) + ("…" if len(r.missing) > 5 else "")))
        if notes:
            self.say_all(self.Information.note, notes)
        self._show(r)

    def _show(self, r):
        self._set_found(r)
        self.commit.now()

    def forget_found(self):
        self._set_found(None)

    def _set_found(self, r):
        self.found = r
        if r is not None:
            names = [v.name for v in r.data.domain.attributes]
            if self.chosen_name not in names:
                self.chosen_name = names[self._best(r)] if r.tells is not None else r.new[0]
        self.retranslate_dynamic()

    @staticmethod
    def _best(r):
        """La columna nueva que más dice."""
        first = len(r.source.domain.attributes)
        return first + int(np.argmax(r.tells[first:]))

    # -- lo que se ve

    def retranslate_dynamic(self):
        r = self.found
        self.verdict.setText("<br>".join(self.verdict_lines()))
        if r is None:
            self.title.setText("")
            self.list.fill([], 0)
            self._draw()
            return
        attributes = r.data.domain.attributes
        first = len(r.source.domain.attributes)
        n = len(attributes)
        t = r.tells
        self.order = list(range(n)) if t is None else sorted(range(n), key=lambda j: -t[j])
        order, zero = self.order, .5 if r.var is not None and r.var.is_discrete else 0.
        columns = [Column(tr("Variable"), lambda i: attributes[order[i]].name, lambda i: attributes[order[i]].name,
                          ink=lambda i: RED if order[i] >= first else BLUE)]
        if t is not None:
            columns.append(Column(
                tr("What it tells on its own"), lambda i: num(t[order[i]], 3), lambda i: t[order[i]],
                bar=lambda i: max(t[order[i]] - zero, 0) / (1 - zero), ink=lambda i: RED if order[i] >= first else BLUE,
                tip=lambda i: tr("Area under the ROC curve: 0.5 tells nothing, 1 tells it all") if zero else
                tr("Correlation with the target, without its sign")))
        self.list.fill(columns, n)
        self.title.setText("%s %s &nbsp; %s %s" % (dot(RED), tr("new"), dot(BLUE), tr("the ones it had")))
        at = [i for i, j in enumerate(order) if attributes[j].name == self.chosen_name]
        self.list.go_to(at[0] if at else -1)
        self._draw()

    def _pointed(self, i):
        self.chosen_name = self.found.data.domain.attributes[self.order[i]].name
        self._draw()

    def _draw(self):
        v, r = self.view, self.found
        v.clear()
        bottom, left = v.getAxis("bottom"), v.getAxis("left")
        bottom.setTicks(None)
        names = [] if r is None else [a.name for a in r.data.domain.attributes]
        if r is None or self.chosen_name not in names:
            v.set_heading("")
            for a in (bottom, left):
                a.setLabel("")
                a.setStyle(showValues=False)
            return
        for a in (bottom, left):
            a.setStyle(showValues=True)
        j = names.index(self.chosen_name)
        attribute = r.data.domain.attributes[j]
        x = dense(r.data.X)[:, j]
        ok = np.isfinite(x)
        bottom.setLabel(esc(brief(attribute.name)))
        if not ok.any():
            for a in (bottom, left):
                a.setStyle(showValues=False)
            left.setLabel("")
            v.set_heading(tr("This column has no values"))
            return
        dark = is_dark(self)
        if r.var is None:
            groups = [(np.ones(len(x), bool), RED, None)]
        elif not r.var.is_discrete:
            v.addItem(pg.ScatterPlotItem(x[ok], r.y[ok], size=5, pen=None, brush=pg.mkBrush(63, 120, 184, 110)))
            left.setLabel(esc(brief(r.var.name)))
            self._range(x[ok], r.y[ok & np.isfinite(r.y)])
            v.set_heading(tr("Each point is a row"))
            return
        else:
            colors = class_colors(r.var, dark)
            groups = [(r.y == c, colors[c], r.var.values[c]) for c in self._drawn(r, attribute.name)]
            if len(groups) == 1 < len(r.present):       # la clase de la que habla la columna, y las demás
                groups.append((np.isfinite(r.y) & ~groups[0][0], GREY, tr("the other classes")))
        left.setLabel(tr("Part of the rows of each class") if r.var is not None else tr("Part of the rows"))
        high = 0
        if attribute.is_discrete:
            n = len(attribute.values)
            for i, (mine, color, _) in enumerate(groups):
                share = np.bincount(x[ok & mine].astype(int), minlength=n) / max((ok & mine).sum(), 1)
                v.addItem(pg.BarGraphItem(x=np.arange(n) - .4 + .8 * (i + .5) / len(groups), height=share,
                                          width=.8 / len(groups), brush=color, pen=pg.mkPen(None)))
                high = max(high, share.max())
            bottom.setTicks([[(i, s if len(s) <= 14 else s[:13] + "…") for i, s in enumerate(attribute.values)]])
            v.setXRange(-.6, n - .4, padding=0)
        else:
            big = np.abs(x[ok]).max()
            edges = _edges(x[ok]) if np.ptp(x[ok]) > 1e-12 * max(big, 1e-300) else \
                np.array([x[ok][0] - .5, x[ok][0] + .5])
            for mine, color, _ in groups:
                share = np.histogram(x[ok & mine], edges)[0] / max((ok & mine).sum(), 1)
                fill = pg.mkColor(color)
                fill.setAlpha(45 if len(groups) < 5 else 12)
                v.addItem(pg.PlotCurveItem(edges, share, stepMode="center", fillLevel=0, brush=fill,
                                           pen=pg.mkPen(legible(color, dark), width=2)))
                high = max(high, share.max())
            v.setXRange(edges[0], edges[-1], padding=.02)
        v.setYRange(0, high * 1.06 or 1, padding=0)
        v.set_heading(" &nbsp; ".join("%s&nbsp;%s" % (dot(c), esc(brief(t, 24)))
                                      for _, c, t in groups if t is not None)
                      + (" …" if r.var is not None and 1 < MOST_DRAWN == len(groups) < len(r.present) else ""))

    @staticmethod
    def _drawn(r, name):
        """Las clases que se dibujan: con muchas, la de la columna o las más frecuentes."""
        if len(r.present) <= MOST_DRAWN:
            return r.present
        mine = [c for c in r.present if name.endswith("(%s)" % r.var.values[c])]
        if mine:
            return mine[:1]
        size = np.bincount(r.y[np.isfinite(r.y)].astype(int), minlength=len(r.var.values))
        return sorted(r.present, key=lambda c: (-size[c], c))[:MOST_DRAWN]

    def _range(self, x, y):
        for v, put in ((x, self.view.setXRange), (y, self.view.setYRange)):
            if len(v):
                gap = np.ptp(v) * .04 or abs(v[0]) * .1 or 1
                put(v.min() - gap, v.max() + gap, padding=0)

    def verdict_lines(self):
        r = self.found
        if r is None:
            return [tr("Connect data to add columns to it. The Preprocessor is already available.")
                    if self.data is None else ""]
        out = [tr("{} new columns, measured with {} neighbors.").format(num(len(r.new), 0), num(r.near.k, 0))]
        if self.reference is not None:
            out.append(tr("The neighbors are looked for in Reference Data ({} rows).").format(num(r.known, 0)))
        if r.tells is not None:
            first = len(r.source.domain.attributes)
            names = [v.name for v in r.data.domain.attributes]
            best = self._best(r)
            text = tr("On its own, the one that tells the most is {} ({}).").format(
                "<b>%s</b>" % esc(names[best]), num(r.tells[best], 2))
            if first:
                old = int(np.argmax(r.tells[:first]))
                text += " " + tr("Of those it had, {} ({}).").format(esc(names[old]), num(r.tells[old], 2))
            out.append(text)
        out.append(tr("So as not to give its class away, each row is measured with the rows of the other four fifths of "
                      "the table. To test a model with these columns, give it the Preprocessor: with this table, the "
                      "test rows would have helped to compute the others."))
        return out

    # -- salidas

    @gui.deferred
    def commit(self):
        self.Outputs.data.send(None if self.found is None else self.found.data)

    def send_report(self):
        if self.found is None:
            return
        self.report_items([(tr("New columns"), ", ".join(esc(n) for n in self.found.new)),
                           (tr("Neighbors"), num(self.found.near.k, 0)), (tr("Distance"), self.distance_text())])
        self.report_raw("<p>%s</p>" % "<br>".join(self.verdict_lines()))
        self.report_table(self.list)
        self.report_plot(esc(self.chosen_name or ""), self.view.plotItem)

    def sizeHint(self):
        return QSize(1080, 660)


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWNeighborhoodFeatures).run(set_data=Data("heart_disease"))
