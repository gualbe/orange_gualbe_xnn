# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Widget «Support & Confidence»: cuánto se acierta si solo se contesta cuando se está seguro."""
import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtWidgets import QComboBox, QDoubleSpinBox, QSizePolicy, QSplitter, QVBoxLayout, QWidget

from Orange.data import ContinuousVariable, DiscreteVariable, Table as Data
from Orange.evaluation import Results
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Output

from ..core.support import ACCURACY, CONFIDENCE, RULES, SHARE, Trust
from ..core.tables import add_metas, number as number_var
from ..i18n import LocalizedError, LocalizedMessage, tr
from ._base import XnnWidget
from ._common import (GREY, RED, Note, NumberAxis, boolean, class_colors, dark_ink, dot, esc, is_dark, num, number,
                      one_of, percent, plot, rule, sanitize_settings)
from ._table import Column, Table

RULE_NAMES = ((CONFIDENCE, "It is at least this sure"), (SHARE, "The surest rows, about"),
              (ACCURACY, "It gets right at least"))
OTHERS = ("#3F78B8", "#3B8F5A", "#E08A2B", "#8A5CB8", "#4FA3A5", "#A86B3C")


class OWSupportConfidence(XnnWidget):
    name = "Support & Confidence"
    description = "How often a model is right if it only answers when it is sure, for any model tested in Orange."
    icon = "icons/owsupportconfidence.svg"
    priority = 100
    keywords = ["reject option", "abstention", "coverage", "risk", "threshold", "evaluation", "xnn", "soporte"]

    class Inputs:
        results = Input("Evaluation Results", Results)

    class Outputs:
        accepted = Output("Accepted Data", Data, default=True)
        doubtful = Output("Doubtful Data", Data)

    rule = Setting(CONFIDENCE)
    sure_percent = Setting(80.)
    share_percent = Setting(80.)
    right_percent = Setting(95.)
    #: el modelo que se mira, por su nombre
    model_name = Setting("", schema_only=True)
    auto_apply = Setting(True)

    want_main_area = True
    ATTRS = {CONFIDENCE: "sure_percent", SHARE: "share_percent", ACCURACY: "right_percent"}

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(
            rule=one_of(RULES), sure_percent=number(0, 100), share_percent=number(0, 100),
            right_percent=number(0, 100), model_name=one_of([self.model_name])
            if isinstance(self.model_name, str) else one_of([""]), auto_apply=boolean))
        self.results, self.trusts, self.names = None, [], []
        self.which = -1
        box = self.tbox(self.controlArea, "Model")
        self.model_combo = QComboBox()
        self.model_combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.model_combo.activated.connect(self._model_changed)
        box.layout().addWidget(self.model_combo)
        box = self.tbox(self.controlArea, "Answer when")
        self.rule_buttons = self.tradios(box, "rule", RULE_NAMES, self._rule_changed)
        self.spin = QDoubleSpinBox(minimum=0, maximum=100, decimals=1, singleStep=1, keyboardTracking=False)
        self.spin.setSuffix(" %")
        self.spin.setValue(getattr(self, self.ATTRS[self.rule]))
        self.spin.valueChanged.connect(self._value_changed)
        box.layout().addWidget(self.spin)
        box = self.tbox(self.controlArea, "In short")
        self.verdict = Note()
        box.layout().addWidget(self.verdict)
        gui.rubber(self.controlArea)
        self.send_box("auto_apply", self.commit)

        self.curve = plot(NumberAxis("left"), NumberAxis("bottom"))
        self.curve.setMinimumSize(300, 220)
        self.curve.scene().sigMouseClicked.connect(self._clicked)
        self.list, self.title = Table(), Note()
        self.list.setMinimumHeight(90)
        low = QWidget()
        lay = QVBoxLayout(low)
        lay.setContentsMargins(0, 2, 0, 0)
        lay.addWidget(self.title)
        lay.addWidget(self.list, 1)
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(self.curve.framed())
        split.addWidget(low)
        split.setSizes([430, 190])
        split.setStretchFactor(0, 1)
        self.mainArea.layout().addWidget(split)
        self.i18n_init("supportconfidence")
        self.retranslate_dynamic()

    # -- entrada

    @Inputs.results
    def set_results(self, results):
        self.clear_notes()
        self.results, self.trusts, self.names, notes = results, [], [], []
        if results is not None:
            n = 0 if results.predicted is None else len(results.predicted)
            given = getattr(results, "learner_names", None) or [getattr(x, "name", None) for x in (
                results.learners or [])]
            for i in range(n):
                name = str(given[i]) if i < len(given) and given[i] else tr("Model {}").format(i + 1)
                try:
                    trust = Trust(results, i)
                except LocalizedError as ex:
                    notes.append(LocalizedMessage("{}: {}.", name, ex))
                    continue
                self.trusts.append(trust)
                self.names.append(name)
            if notes:
                self.say_all(self.Warning.note if self.trusts else self.Error.failure, notes)
            if self.trusts and results.data is None:
                self.say(self.Information.note, "The results come without their rows, so there is no data to send.")
            if not n:
                self.say(self.Error.failure, "There are no models in these results.")
        self.model_combo.clear()
        self.model_combo.addItems(self.names)
        self.which = self.names.index(self.model_name) if self.model_name in self.names else \
            0 if self.trusts else -1
        self.model_combo.setCurrentIndex(self.which)
        self.retranslate_dynamic()
        self.commit.now()

    def _model_changed(self, i):
        self.which, self.model_name = i, self.names[i]
        self._refresh()

    def _rule_changed(self):
        self.spin.blockSignals(True)
        self.spin.setValue(getattr(self, self.ATTRS[self.rule]))
        self.spin.blockSignals(False)
        self._refresh()

    def _value_changed(self, value):
        setattr(self, self.ATTRS[self.rule], value)
        self._refresh()

    def _refresh(self):
        self.retranslate_dynamic()
        self.commit.deferred()

    def _clicked(self, ev):
        """Pulsar en la curva pone el listón ahí."""
        box, t = self.curve.getViewBox(), self.trust()
        if t is None or ev.button() != Qt.MouseButton.LeftButton or not box.sceneBoundingRect().contains(ev.scenePos()):
            return
        i = t.pick(SHARE, box.mapSceneToView(ev.scenePos()).x() / 100)
        value = {CONFIDENCE: t.threshold, SHARE: t.support, ACCURACY: t.confidence}[self.rule][i]
        # hacia abajo, para que el sitio pulsado quede dentro
        self.spin.setValue(np.floor(value * 1000) / 10 if self.rule != SHARE else round(value * 100, 1))

    # -- lo que se ve

    def trust(self):
        return self.trusts[self.which] if 0 <= self.which < len(self.trusts) else None

    def at(self):
        return self.trust().pick(self.rule, getattr(self, self.ATTRS[self.rule]) / 100)

    def _color(self, i):
        """El que se mira, en rojo; los demás, cada uno el suyo."""
        rest = [j for j in range(len(self.trusts)) if j != self.which]
        return RED if i == self.which else OTHERS[rest.index(i) % len(OTHERS)]

    def retranslate_dynamic(self):
        v, t = self.curve, self.trust()
        v.clear()
        v.getAxis("bottom").setLabel(tr("Support: rows it answers (%)"))
        v.getAxis("left").setLabel(tr("Confidence: right among them (%)"))
        self.verdict.setText("<br>".join(self.verdict_lines()))
        if t is None:
            v.set_heading("")
            self.title.setText("")
            self.list.fill([], 0)
            return
        i = self.at()
        low = min(float(x.confidence[x.n >= min(20, len(x))].min()) for x in self.trusts) * 100
        for j, x in enumerate(self.trusts):
            if j != self.which:
                v.addItem(self._line(x, self._color(j), 1.5))
        band = pg.mkColor(RED)
        band.setAlpha(28)
        s = np.r_[0, t.support, 1] * 100 if t.support[-1] < 1 else np.r_[0, t.support] * 100
        ends = [pg.PlotCurveItem(s, np.r_[a[0], a][:len(s)] * 100, pen=pg.mkPen(None)) for a in (t.low, t.high)]
        for e in ends:
            v.addItem(e)
        v.addItem(pg.FillBetweenItem(*ends, brush=band))
        v.addItem(self._line(t, RED, 2.8))
        v.addItem(rule(100 * t.accuracy, GREY, angle=0, width=1.5))
        if i >= 0:
            v.addItem(rule(100 * t.support[i], dark_ink(self, 120), width=1))
            v.addItem(pg.ScatterPlotItem([100 * t.support[i]], [100 * t.confidence[i]], size=14, brush=RED,
                                         pen=pg.mkPen(dark_ink(self), width=1.5)))
        gap = max((100 - low) * .06, .5)
        v.setXRange(0, 104, padding=0)
        v.setYRange(max(low - gap, 0), 100 + gap / 2, padding=0)
        v.set_heading(" &nbsp; ".join("%s %s" % (dot(self._color(j)), esc(n)) for j, n in enumerate(self.names[:8]))
                      + " &nbsp; %s %s" % (dot(GREY, "- -"), tr("answering all the rows")))
        self._fill(t, t.accepted(i))

    @staticmethod
    def _line(t, color, width):
        x, y = np.r_[0, t.support] * 100, np.r_[t.confidence[0], t.confidence] * 100
        return pg.PlotDataItem(x, y, pen=pg.mkPen(color, width=width), symbol="o" if len(t.support) < 25 else None,
                               symbolSize=5, symbolBrush=color, symbolPen=None)

    def _fill(self, t, taken):
        n, answered, right = t.by_class(taken)
        shown = [c for c in np.argsort(-n, kind="stable") if n[c]]
        colors = class_colors(t.var, is_dark(self))
        every = np.bincount(t.y[t.hit], minlength=len(n))
        self.title.setText("<b>%s</b>" % tr("Class by class"))
        self.list.fill([
            Column(t.var.name, lambda j: t.var.values[shown[j]], ink=lambda j: colors[shown[j]]),
            Column(tr("Rows"), lambda j: num(n[shown[j]], 0)),
            Column(tr("It answers"), lambda j: percent(answered[shown[j]] / n[shown[j]]),
                   bar=lambda j: answered[shown[j]] / n[shown[j]], ink=lambda j: colors[shown[j]]),
            Column(tr("Right among them"), lambda j: percent(right[shown[j]] / answered[shown[j]], 1)
                   if answered[shown[j]] else "–",
                   bar=lambda j: right[shown[j]] / max(answered[shown[j]], 1), ink=lambda j: colors[shown[j]]),
            Column(tr("Answering them all"), lambda j: percent(every[shown[j]] / n[shown[j]], 1))], len(shown))

    def verdict_lines(self):
        t = self.trust()
        if t is None:
            return [tr("Connect the Evaluation Results of Test and Score or Predictions.")
                    if self.results is None else ""]
        i = self.at()
        if i < 0:
            return [tr("No row reaches that: it would answer none.")]
        out = [tr("It answers <b>{}</b> of the rows ({} of {}) and gets <b>{}</b> of them right.").format(
            percent(t.support[i], 1), num(t.n[i], 0), num(len(t), 0), percent(t.confidence[i], 1)),
            "<small>%s</small>" % tr("The true figure may well be between {} and {}.").format(
                percent(t.low[i], 1), percent(t.high[i], 1)),
            tr("Answering them all, {}.").format(percent(t.accuracy, 1))]
        if t.support[i] < 1:
            rest = len(t) - t.n[i]
            out.append(tr("Of the {} it leaves out, it would have got {} right.").format(
                num(rest, 0), percent((t.hit.sum() - t.hits[i]) / rest, 1)))
        if self.rule != CONFIDENCE:
            out.append(tr("That means answering from a probability of {}.").format(percent(t.threshold[i], 1)))
        if np.isfinite(t.ordering):
            text = tr("It is surer when it is right than when it is wrong {} of the times; 50 % would be chance.")
            out.append(text.format(percent(t.ordering)))
            if t.ordering < .55:
                out.append("<b>%s</b>" % tr("Its confidence says nothing about whether it is right."))
        if self.rule == ACCURACY:
            out.append("<small>%s</small>" % tr("The bar was set with these same rows: with new ones, expect a little "
                                                "less."))
        return out

    # -- salidas

    @gui.deferred
    def commit(self):
        t = self.trust()
        data = None if self.results is None else self.results.data
        if t is None or data is None:
            self.Outputs.accepted.send(None)
            self.Outputs.doubtful.send(None)
            return
        taken = t.accepted(self.at())
        out = add_metas(data[t.row], [
            (DiscreteVariable("XNN Answer", values=t.var.values), t.value),
            (ContinuousVariable("XNN Confidence", 3), t.sure), (number_var("XNN Right", 0), t.hit.astype(float))])
        for rows, channel in ((taken, self.Outputs.accepted), (~taken, self.Outputs.doubtful)):
            channel.send(out[rows] if rows.any() else None)

    def send_report(self):
        if self.trust() is None:
            return
        self.report_items([(tr("Model"), esc(self.names[self.which])), (
            tr("Answer when"), "%s %s" % (tr(dict(RULE_NAMES)[self.rule]), percent(getattr(self, self.ATTRS[self.rule]) / 100, 1)))])
        self.report_raw("<p>%s</p>" % "<br>".join(self.verdict_lines()))
        self.report_plot("", self.curve.plotItem)
        self.report_table(self.list)

    def forget_found(self):
        self.set_results(None)

    def sizeHint(self):
        return QSize(980, 700)


if __name__ == "__main__":  # pragma: no cover
    from Orange.classification import LogisticRegressionLearner, TreeLearner
    from Orange.evaluation import CrossValidation
    WidgetPreview(OWSupportConfidence).run(set_results=CrossValidation(k=5)(
        Data("heart_disease"), [LogisticRegressionLearner(), TreeLearner()]))
