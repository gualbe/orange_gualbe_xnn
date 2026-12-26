# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""XNN como modelo de Orange, junto al kNN normal con los mismos vecinos."""
import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtWidgets import QLineEdit, QSizePolicy, QSpinBox, QSplitter

from Orange.base import Learner, Model
from Orange.data import Table
from Orange.preprocess.preprocess import Preprocess
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Output

from ..core.xnn import AUTO, EXTENDED, FIXED, GEOMETRIC, K_MODES, LABELS, PLAIN, ROW, XNNLearner
from ..i18n import LocalizedMessage, tr
from ._base import DISTANCE_RULES, XnnWidget, feed
from ._common import (BLUE, GREY, RED, Note, boolean, dark_ink, dot, esc, num, number, one_of, percent, plot,
                      rule, sanitize_settings, short, text)

LABEL_NAMES = ((PLAIN, "Its label (ordinary kNN)"),
               (EXTENDED, "Its label and its neighborhood"),
               (GEOMETRIC, "Its label and how near each class is"))
MODE_NAMES = ((FIXED, "Always the same"), (AUTO, "The best for all rows"), (ROW, "One for each row"))
CHOOSE = (("quadratic", "Probabilities (Brier)"), ("accuracy", "Accuracy"))


class Findings:
    """Lo que enseña la ventana: las curvas y lo que ha salido."""


def _fit(learner, data, curve_to, state):
    progress, stop = feed(state)
    r = Findings()
    watched = learner.watched(stop, progress)
    r.model = watched(data)
    r.model.name = learner.name
    t = watched.training
    r.discrete, r.kind, r.left_out, r.rows = t.discrete, t.kind, t.left_out, len(t.y)
    xnn, plain = t.curve(curve_to), t.plain_curve()
    r.ks, r.k = xnn.ks, r.model.k
    r.at = int(np.clip(r.k, 1, len(r.ks))) - 1
    # el rival justo: con k fijo, el mismo; con k elegido, el que elegiría el kNN normal
    hits = t.discrete and learner.choose_by == "accuracy"
    r.plain_at = r.at if learner.k_mode == FIXED else \
        plain.best(hits, "second" if hits else "quadratic") - 1
    r.xnn = {w: xnn.mean(w) for w in ("quadratic", "second")}
    r.plain = {w: plain.mean(w) for w in ("quadratic", "second")}
    # ¿la diferencia con el kNN normal es mayor que su ruido?
    gain = plain.quadratic[:, r.plain_at].astype(float) - xnn.quadratic[:, r.at]
    r.gain = gain.mean()
    # …y al menos del 1 %: con muchas filas, hasta lo que da igual supera el ruido
    r.noise = max(2 * gain.std() / np.sqrt(max(len(gain), 1)), .01 * r.plain["quadratic"][r.plain_at])
    # contestar siempre lo mismo: la media de las demás filas
    h = t.h
    rest = (h.sum(axis=0) - h) / max(len(h) - 1, 1)
    r.dull = {"quadratic": float(((rest - h) ** 2).sum(axis=1).mean()),
              "second": float(h.mean(axis=0).max()) if t.discrete else np.nan}
    r.per_row = None
    if learner.k_mode == ROW:
        k = r.model.look(t.encoded, stop, True)[0]
        r.per_row = np.bincount(k, minlength=len(r.ks) + 1)[1:]
    return r


class OWXNN(XnnWidget):
    name = "XNN"
    description = "Nearest neighbors that vote with their label and with what their own neighborhood " \
                  "says, next to ordinary kNN."
    icon = "icons/owxnn.svg"
    priority = 30
    keywords = ["knn", "nearest neighbors", "k", "classification", "regression", "vecinos", "xnn"]

    class Inputs:
        data = Input("Data", Table)
        preprocessor = Input("Preprocessor", Preprocess)

    class Outputs:
        learner = Output("Learner", Learner, dynamic=False)
        model = Output("Model", Model, dynamic=False)

    given_name = Setting("", schema_only=True)
    label = Setting(EXTENDED)
    own_percent = Setting(50)
    profile_k = Setting(10)
    k_mode = Setting(FIXED)
    k_value = Setting(5)
    k_most = Setting(30)
    choose_by = Setting("quadratic")
    by_distance = Setting(False)

    want_main_area = True

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(
            DISTANCE_RULES, given_name=text, label=one_of(LABELS), own_percent=number(0, 100, int),
            profile_k=number(1, 200, int), k_mode=one_of(K_MODES), k_value=number(1, 500, int),
            k_most=number(2, 200, int), choose_by=one_of(k for k, _ in CHOOSE), by_distance=boolean))
        self.data = self.preprocessor = self.found = None

        box = self.tbox(self.controlArea, "Name in other widgets")
        self.name_edit = QLineEdit(self.given_name, placeholderText="XNN")
        self.name_edit.editingFinished.connect(self._name_changed)
        box.layout().addWidget(self.name_edit)

        box = self.tbox(self.controlArea, "Each neighbor votes with")
        self.label_buttons = self.tradios(box, "label", LABEL_NAMES, self.run)
        self.own_row, self.own_spin = self._spin(box, "Weight of the label", "own_percent", 0, 100, 10)
        self.own_spin.setSuffix(" %")
        self.near_row, self.near_spin = self._spin(box, "Its neighborhood: rows", "profile_k", 1, 200)
        self.tcheck(box, "by_distance", "The nearer, the more it counts", callback=self.run)

        box = self.tbox(self.controlArea, "Number of neighbors (k)")
        self.tradios(box, "k_mode", MODE_NAMES, self.run)
        self.k_row, self.k_spin = self._spin(box, "Neighbors", "k_value", 1, 500)
        self.most_row, self.most_spin = self._spin(box, "Try up to", "k_most", 2, 200)
        self.choose_combo = self.tchoice("choose_by", CHOOSE, self.run)
        self.choose_combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.choose_row = self.trow(box, "Compare by")
        self.choose_row.layout().addWidget(self.choose_combo, 1)

        self.distance_box(self.run)
        self.stop_box()
        gui.rubber(self.controlArea)

        self.curve = plot()
        self.curve.setMinimumSize(300, 200)
        self.shares = plot()
        self.shares.setMinimumSize(300, 90)
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(self.curve.framed())
        self.shares_box = self.shares.framed()
        split.addWidget(self.shares_box)
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 1)
        self.mainArea.layout().addWidget(split, 1)
        self.verdict = Note()
        self.mainArea.layout().addWidget(self.verdict)
        self.i18n_init("xnn")
        self._tell_controls()
        self.retranslate_dynamic()
        self._later(self.run)

    def _spin(self, box, title, attr, low, high, step=1):
        row = self.trow(box, title)
        spin = QSpinBox(minimum=low, maximum=high, singleStep=step, value=getattr(self, attr),
                        keyboardTracking=False)

        def changed(value):
            setattr(self, attr, value)
            self.run()
        spin.valueChanged.connect(changed)
        row.layout().addWidget(spin)
        return row, spin

    # -- entradas

    @Inputs.data
    def set_data(self, data):
        self.data = data
        self.halt()
        self.forget_found()

    @Inputs.preprocessor
    def set_preprocessor(self, preprocessor):
        self.preprocessor = preprocessor

    def handleNewSignals(self):
        self._soon.stop()
        self.run()

    def _name_changed(self):
        name = self.name_edit.text().strip()
        if name != self.given_name:
            self.given_name = name
            self.run()

    def _tell_controls(self):
        extended = self.label != PLAIN
        numeric = self._numeric()
        self.own_row.setVisible(extended)
        self.near_row.setVisible(self.label == EXTENDED or self.label == GEOMETRIC and numeric)
        self.k_row.setVisible(self.k_mode == FIXED)
        self.most_row.setVisible(self.k_mode != FIXED)
        self.choose_row.setVisible(not numeric)

    def _numeric(self):
        var = None if self.data is None else self.data.domain.class_var
        return var is not None and var.is_continuous

    def learner(self):
        out = XNNLearner(
            self.label, self.k_value, self.k_mode, self.k_most,
            "distance" if self.by_distance else "uniform", self.own_percent / 100, self.profile_k,
            self.metric_key, self.scaling_key, self.choose_by, self.preprocessor)
        out.name = self.given_name or "XNN"
        return out

    def run(self):
        self.halt()
        self.clear_notes()
        self._tell_controls()
        learner = self.learner()
        self.Outputs.learner.send(learner)
        if self.data is None:
            self._show(None)
            return
        if self.data.domain.class_var is None:
            self._show(None)
            self.say(self.Error.failure, "The data need one target variable.")
            return
        self.launch(_fit, learner, self.data,
                    max(self.k_most, self.k_value + 5) if self.k_mode == FIXED else self.k_most)

    def failed(self):
        self._show(None)

    def completed(self, r):
        notes = []
        if r.left_out:
            notes.append(LocalizedMessage("{} rows without a class are left out.", r.left_out))
        if self.label == GEOMETRIC and not r.discrete:
            notes.append(LocalizedMessage("A numeric target has no classes: the neighborhood is used."))
        if self.k_mode == FIXED and self.k_value >= r.rows:
            notes.append(LocalizedMessage("There are only {} rows: all of them are neighbors.", r.rows))
        if notes:
            self.say_all(self.Information.note, notes)
        self._show(r)

    def _show(self, r):
        self.found = r
        self.retranslate_dynamic()
        self.Outputs.model.send(None if r is None else r.model)

    def forget_found(self):
        self.found = None
        self.retranslate_dynamic()

    # -- lo que se ve

    def _which(self):
        return "second" if self.found.discrete and self.choose_by == "accuracy" else "quadratic"

    def _shown(self, v):
        """En lo que se enseña: el error de una clase numérica va en sus unidades (RMSE)."""
        return np.asarray(v) if self.found.discrete else np.sqrt(v)

    def retranslate_dynamic(self):
        r = self.found
        for p in (self.curve, self.shares):
            p.clear()
            p.getAxis("bottom").setLabel("k")
        self.shares_box.setVisible(r is not None and r.per_row is not None)
        if r is None:
            self.curve.set_heading("")
            self.verdict.setText(tr("Connect data to train the model and see how k changes it. The "
                                    "Learner is already available.") if self.data is None else "")
            return
        which = self._which()
        mine, plain, dull = (self._shown(v[which]) for v in (r.xnn, r.plain, r.dull))
        both = r.kind != PLAIN
        for v, color, width in ((plain, BLUE, 2), (mine, RED, 2.5))[:2 if both else 1]:
            self.curve.addItem(pg.PlotDataItem(
                r.ks, v, pen=pg.mkPen(color, width=width), symbol="o" if len(r.ks) < 60 else None,
                symbolSize=5, symbolBrush=color, symbolPen=None))
        self.curve.addItem(rule(float(dull), GREY, angle=0, width=1.5))
        self.curve.addItem(rule(r.ks[r.at], dark_ink(self, 130), width=1))
        all_ = np.r_[mine, plain, dull]
        gap = np.ptp(all_) or abs(all_[0]) or 1
        self.curve.setYRange(all_.min() - .04 * gap, all_.max() + .04 * gap, padding=0)
        self.curve.setXRange(.5, r.ks[-1] + .5, padding=0)
        what = tr("Accuracy: the higher, the better") if which == "second" else \
            tr("Error of the probabilities (Brier): the lower, the better") if r.discrete else \
            tr("Error (RMSE): the lower, the better")
        legend = [dot(RED) + " XNN"] if both else []
        legend += [dot(BLUE) + " " + tr("ordinary kNN"),
                   dot(GREY, "- -") + " " + (tr("always the usual frequencies") if which == "quadratic"
                                             and r.discrete else tr("always the most common class")
                                             if r.discrete else tr("always the mean"))]
        self.curve.set_heading("%s<br>%s" % (what, " &nbsp; ".join(legend)))
        if r.per_row is not None:
            self.shares.addItem(pg.BarGraphItem(x=np.arange(1, len(r.per_row) + 1), height=r.per_row,
                                                width=.8, brush=RED, pen=pg.mkPen(None)))
            self.shares.setXRange(.5, r.ks[-1] + .5, padding=0)
            self.shares.setYRange(0, max(r.per_row.max() * 1.05, 1), padding=0)
            self.shares.set_heading(tr("How many training rows would get each k"))
        self.verdict.setText(self.verdict_text())

    def _measures(self, v):
        if self.found.discrete:
            return tr("accuracy {}, Brier {}").format(percent(v["second"], 1), short(v["quadratic"]))
        return "RMSE " + short(float(self._shown(v["quadratic"])))

    def verdict_text(self):
        r = self.found
        k = r.ks[r.at]
        mine, plain = ({w: float(v[i]) for w, v in c.items()}
                       for c, i in ((r.xnn, r.at), (r.plain, r.plain_at)))
        rows = []
        if r.per_row is not None:
            rows.append(tr("Each new row will use the k that worked best around it. With the best k for "
                           "all of them, {}:").format(k))
        else:
            rows.append(tr("With k = {}, predicting each row without it:").format(k))
        parts = ["%s <b>%s</b>" % (dot(RED), self._measures(mine))] if r.kind != PLAIN else []
        name = tr("ordinary kNN") if r.plain_at == r.at else \
            tr("ordinary kNN with its best k, {}").format(r.ks[r.plain_at])
        parts.append("%s %s: %s" % (dot(BLUE), name, self._measures(plain)))
        dull = self._measures(r.dull)
        parts.append("%s %s: %s" % (dot(GREY), tr("always the same answer"), dull))
        rows[0] += " " + "; ".join(parts) + "."
        if min(mine["quadratic"], plain["quadratic"]) >= r.dull["quadratic"] * .98:
            rows.append("<b>%s</b>" % tr("It does not improve on always giving the same answer: these "
                                         "variables say little about the target."))
        elif r.kind != PLAIN:
            way = 0 if r.gain > r.noise else 2 if r.gain < -r.noise else 1
            rows.append((
                (tr("Its probabilities are better than those of ordinary kNN."),
                 tr("Its probabilities are about as good as those of ordinary kNN."),
                 tr("Its probabilities are worse than those of ordinary kNN.")) if r.discrete else
                (tr("Its error is lower than that of ordinary kNN."),
                 tr("Its error is about the same as that of ordinary kNN."),
                 tr("Its error is higher than that of ordinary kNN.")))[way])
        rows.append("<small>%s</small>" % (
            tr("These are the training rows. To know what to expect with new ones, use Test and Score.")
            if self.k_mode == FIXED else
            tr("These are the training rows, and they were used to choose. To know what to expect with new "
               "ones, use Test and Score.")))
        return "<br>".join(rows)

    def send_report(self):
        items = [(tr("Name"), esc(self.given_name or "XNN")),
                 (tr("Each neighbor votes with"), tr(dict(LABEL_NAMES)[self.label])),
                 (tr("Number of neighbors (k)"), tr(dict(MODE_NAMES)[self.k_mode])),
                 (tr("Distance"), self.distance_text())]
        if self.k_mode == FIXED:
            items[2] = (items[2][0], num(self.k_value, 0))
        self.report_items(items)
        if self.found is not None:
            self.report_plot("", self.curve.plotItem)
            self.report_raw("<p>%s</p>" % self.verdict_text())

    def sizeHint(self):
        return QSize(900, 660)



if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWXNN).run(Table("heart_disease"))
