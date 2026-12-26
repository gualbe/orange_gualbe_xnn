# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Widget «Neighborhood Subset»: las variables que bastan para que los vecinos digan la clase."""
import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtWidgets import QSpinBox, QSplitter, QVBoxLayout, QWidget

from Orange.data import ContinuousVariable, Domain, StringVariable, Table as Data
from Orange.preprocess.preprocess import Preprocess
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Output

from ..core.space import COSINE, EUCLIDEAN
from ..core.subset import SelectNeighborhoodSubset, Subsets
from ..i18n import LocalizedMessage, tr
from ._base import DISTANCE_RULES, XnnWidget, feed
from ._common import (BLUE, GREY, RED, Note, NumberAxis, boolean, dark_ink, dot, num, number, one_of, plot,
                      rule, sanitize_settings)
from ._table import Column, Table

AUTO, GIVEN = SIZES = ("auto", "given")
SIZE_NAMES = ((AUTO, "Those that are needed"), (GIVEN, "As many as I say"))


class Findings:
    """La búsqueda y la tabla en la que se ha hecho."""


def _look(data, k, metric, scaling, most, state):
    progress, stop = feed(state)
    r = Findings()
    r.data = data
    r.found = Subsets(data, k, metric, scaling, most, should_stop=stop, progress=progress)
    r.names = r.found.merit.names
    r.best = r.found.path.best()
    return r


class OWNeighborhoodSubset(XnnWidget):
    name = "Neighborhood Subset"
    description = "The variables that are enough for the neighbors of a row to tell its class, next to what " \
                  "would be found by chance."
    icon = "icons/owneighborhoodsubset.svg"
    priority = 90
    keywords = ["feature selection", "wrapper", "ranking", "merit", "knn", "xnn", "variables"]

    class Inputs:
        data = Input("Data", Data)

    class Outputs:
        data = Output("Data", Data, default=True)
        ranking = Output("Ranking", Data)
        preprocessor = Output("Preprocessor", Preprocess, dynamic=False)

    k = Setting(10)
    most = Setting(20)
    size_mode = Setting(AUTO)
    wanted = Setting(3)
    auto_apply = Setting(True)

    want_main_area = True

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(DISTANCE_RULES, k=number(1, 200, int), most=number(1, 100, int),
                                     size_mode=one_of(SIZES), wanted=number(1, 100, int), auto_apply=boolean))
        if self.metric_key == COSINE:
            self.metric_key = EUCLIDEAN
        self.data = self.found = None
        box = self.tbox(self.controlArea, "Neighbors")
        self._spin(self.trow(box, "How many"), "k", 1, 200, self.run)
        self.distance_box(self.run)
        # la distancia de coseno no se puede sumar variable a variable
        self.metric_combo.removeItem(self.metric_combo.findData(COSINE))
        self.metric_combo.setCurrentIndex(self.metric_combo.findData(self.metric_key))
        box = self.tbox(self.controlArea, "Variables to keep")
        self.size_buttons = self.tradios(box, "size_mode", SIZE_NAMES, self._size_changed)
        self.size_row = self.trow(box, "Variables")
        self.size_spin = self._spin(self.size_row, "wanted", 1, 100, self._size_changed)
        self._spin(self.trow(box, "Try up to"), "most", 1, 100, self.run)
        box = self.tbox(self.controlArea, "In short")
        self.verdict = Note()
        box.layout().addWidget(self.verdict)
        self.stop_box()
        gui.rubber(self.controlArea)
        self.send_box("auto_apply", self.commit)

        sizes = NumberAxis("bottom")
        sizes.whole = True
        self.curve = plot(NumberAxis("left"), sizes)
        self.curve.setMinimumSize(260, 200)
        self.curve.scene().sigMouseClicked.connect(self._clicked)
        self.list, self.title = Table(), Note()
        self.list.pointed.connect(self._pointed)
        side = QWidget()
        lay = QVBoxLayout(side)
        lay.setContentsMargins(0, 2, 0, 0)
        lay.addWidget(self.title)
        lay.addWidget(self.list, 1)
        split = QSplitter(Qt.Orientation.Horizontal)
        split.addWidget(self.curve.framed())
        split.addWidget(side)
        split.setSizes([400, 480])
        self.mainArea.layout().addWidget(split)
        self.i18n_init("neighborhoodsubset")
        self._tell_controls()
        self.retranslate_dynamic()
        self._later(self._send_preprocessor)

    def _spin(self, row, attr, low, high, call):
        spin = QSpinBox(minimum=low, maximum=high, value=getattr(self, attr), keyboardTracking=False)

        def changed(value):
            setattr(self, attr, value)
            call()
        spin.valueChanged.connect(changed)
        row.layout().addWidget(spin)
        return spin

    def _tell_controls(self):
        self.size_row.setVisible(self.size_mode == GIVEN)

    # -- entrada

    @Inputs.data
    def set_data(self, data):
        self.data = data
        self.halt()
        self.forget_found()
        self.run()

    def run(self):
        self.halt()
        self.clear_notes()
        self._send_preprocessor()
        if self.data is None:
            self._show(None)
            return
        self.launch(_look, self.data, self.k, self.metric_key, self.scaling_key, self.most)

    def failed(self):
        self._show(None)

    def completed(self, r):
        m = r.found.merit
        if m.rows > len(m.y):
            self.say_all(self.Information.note, [LocalizedMessage(
                "There are {} rows: the search uses a sample of {}.", m.rows, len(m.y))])
        self._show(r)

    def _show(self, r):
        self._set_found(r)
        self.commit.now()

    def forget_found(self):
        self._set_found(None)

    def _set_found(self, r):
        self.found = r
        self.retranslate_dynamic()

    # -- cuántas

    def kept(self):
        """Cuántas variables se quedan."""
        r = self.found
        return r.best if self.size_mode == AUTO else min(self.wanted, len(r.found.path.order))

    def _size_changed(self):
        self._tell_controls()
        self._send_preprocessor()
        self.retranslate_dynamic()
        self.commit.deferred()

    def choose(self, n):
        """El usuario señala cuántas quiere en la curva."""
        n = int(np.clip(n, 1, len(self.found.found.path.order)))
        self.wanted = n
        self.size_spin.blockSignals(True)
        self.size_spin.setValue(n)
        self.size_spin.blockSignals(False)
        if self.size_mode == GIVEN:
            self._size_changed()
        else:
            self.size_buttons[GIVEN].setChecked(True)

    def _clicked(self, ev):
        box = self.curve.getViewBox()
        if self.found is not None and ev.button() == Qt.MouseButton.LeftButton \
                and box.sceneBoundingRect().contains(ev.scenePos()):
            self.choose(round(box.mapSceneToView(ev.scenePos()).x()))

    def _pointed(self, i):
        """Una variable que ha entrado: hasta ella."""
        if i < len(self.found.found.path.order):
            self._later(lambda: self.choose(i + 1) if self.found is not None else None)

    # -- lo que se ve

    def _order(self):
        """Las que han entrado, en su orden, y luego las demás según lo que dicen solas."""
        s = self.found.found
        rest = [j for j in np.argsort(-s.path.alone, kind="stable") if j not in s.path.order]
        return s.path.order + [int(j) for j in rest]

    def retranslate_dynamic(self):
        r, v = self.found, self.curve
        v.clear()
        self.verdict.setText("<br>".join(self.verdict_lines()))
        v.getAxis("bottom").setLabel(tr("Number of variables"))
        v.getAxis("left").setLabel(tr("Merit"))
        if r is None:
            v.set_heading("")
            self.title.setText("")
            self.list.fill([], 0)
            return
        s, n = r.found, self.kept()
        x = np.arange(1, len(s.path.order) + 1)
        pale = pg.mkColor(GREY)
        pale.setAlpha(120 if len(s.shuffled) < 8 else 60)
        for p in s.shuffled:
            v.addItem(pg.PlotDataItem(np.arange(1, len(p.merit) + 1), p.merit, pen=pg.mkPen(pale, width=1.5),
                                      symbol="o" if len(p.merit) < 2 else None, symbolSize=5, symbolBrush=pale, symbolPen=None))
        v.addItem(pg.PlotDataItem(x, s.path.merit, pen=pg.mkPen(RED, width=2.5), symbol="o", symbolSize=6,
                                  symbolBrush=RED, symbolPen=None))
        v.addItem(rule(s.all, BLUE, angle=0, width=1.5))
        v.addItem(pg.ScatterPlotItem([n], [s.path.merit[n - 1]], size=15, brush=None,
                                     pen=pg.mkPen(dark_ink(self), width=2)))
        every = np.concatenate([s.path.merit, [s.all]] + [p.merit for p in s.shuffled])
        gap = np.ptp(every) * .06 or .05
        v.setYRange(every.min() - gap, every.max() + gap, padding=0)
        v.setXRange(.5, max(len(x), 2) + .5, padding=0)
        v.set_heading("%s&nbsp;%s &nbsp; %s&nbsp;%s &nbsp; %s&nbsp;%s" % (
            dot(RED), tr("the best found"), dot(BLUE, "- -"), tr("all the variables"), dot(GREY, "—"),
            tr("with the classes shuffled")))
        order, entered = self._order(), len(s.path.order)
        low = min(s.path.alone.min(), s.dull)
        span = max(s.path.alone.max() - low, 1e-9)
        self.list.fill([
            Column("#", lambda i: str(i + 1) if i < entered else "–"),
            Column(tr("Variable"), lambda i: r.names[order[i]], ink=lambda i: RED if i < n else GREY),
            Column(tr("Up to it"), lambda i: num(s.path.merit[i], 3) if i < entered else "–",
                   tip=lambda i: tr("With this variable and those above it")),
            Column(tr("On its own"), lambda i: num(s.path.alone[order[i]], 3),
                   bar=lambda i: max(s.path.alone[order[i]] - low, 0) / span, ink=lambda i: BLUE)], len(order))
        self.title.setText("%s %s &nbsp; %s %s" % (dot(RED), tr("kept"), dot(GREY), tr("left out")))

    def verdict_lines(self):
        r = self.found
        if r is None:
            return [tr("Connect data with a target to look for its variables. The Preprocessor is already available.")
                    if self.data is None else ""]
        s, n = r.found, self.kept()
        merit = s.path.merit[n - 1]
        out = [tr("<b>{}</b> of the {} variables, with a merit of {}.").format(num(n, 0), num(len(r.names), 0), num(merit, 3)),
               tr("With all of them, {}.").format(num(s.all, 3)),
               tr("Looking for them with the classes shuffled {} times, {} on average: to be trusted, more than {} is "
                  "needed.").format(num(len(s.shuffled), 0), num(s.by_chance(), 3), num(s.needed(), 3))]
        if not s.believable(n):
            out.append("<b>%s</b>" % tr("This could be chance: with these rows, the variables do not show that they "
                                        "say anything about the target."))
        elif n == len(r.names):
            out.append(tr("None is left over: with fewer, the merit drops.") if r.best == n > 1 else
                       tr("These are all the variables: none is left out."))
        elif merit < s.all - .005:
            out.append(tr("They do not reach what all of them give together."))
        elif merit < s.all + .005:
            out.append(tr("They do as well as all of them, with fewer variables."))
        elif not s.beats_all(n):
            out.append(tr("They seem to do better than all of them, but choosing among many already gives that much."))
        else:
            out.append(tr("They do better than all of them: the others blur the neighborhoods."))
        out.append("<small>%s</small>" % tr(
            "The best merit possible is 1, and it is what was used to choose. To know what to expect, give the "
            "Preprocessor to a model in Test and Score: it repeats the search with the training rows."))
        return out

    # -- salidas

    def _send_preprocessor(self):
        self.Outputs.preprocessor.send(SelectNeighborhoodSubset(
            self.k, self.metric_key, self.scaling_key, self.wanted if self.size_mode == GIVEN else None, self.most))

    @gui.deferred
    def commit(self):
        r = self.found
        if r is None:
            self.Outputs.data.send(None)
            self.Outputs.ranking.send(None)
            return
        names = {r.names[j] for j in r.found.path.order[:self.kept()]}
        d = r.data.domain
        self.Outputs.data.send(r.data.transform(Domain(
            [a for a in d.attributes if a.name in names], d.class_vars, d.metas)))
        self.Outputs.ranking.send(self._ranking())

    def _ranking(self):
        s, order = self.found.found, self._order()
        entered = len(s.path.order)
        domain = Domain([ContinuousVariable("Order", 0), ContinuousVariable("Merit up to it", 4),
                         ContinuousVariable("Merit on its own", 4)], metas=[StringVariable("Variable")])
        x = np.array([[i + 1 if i < entered else np.nan, s.path.merit[i] if i < entered else np.nan,
                       s.path.alone[j]] for i, j in enumerate(order)], float)
        out = Data.from_numpy(domain, x, metas=np.array([[self.found.names[j]] for j in order], object))
        out.name = "Neighborhood Subset"
        return out

    def send_report(self):
        if self.found is None:
            return
        self.report_items([(tr("Neighbors"), num(self.k, 0)), (tr("Distance"), self.distance_text())])
        self.report_raw("<p>%s</p>" % "<br>".join(self.verdict_lines()))
        self.report_plot("", self.curve.plotItem)
        self.report_table(self.list)

    def sizeHint(self):
        return QSize(1080, 660)


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWNeighborhoodSubset).run(set_data=Data("heart_disease"))
