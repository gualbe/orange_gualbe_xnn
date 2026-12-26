# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Qué filas son de fiar según sus vecinos y cuáles conviene revisar. No quita nada por su cuenta."""
import numpy as np
from AnyQt.QtCore import QItemSelection, QItemSelectionModel, QPointF, QRectF, QSize, Qt
from AnyQt.QtGui import QColor, QPainter
from AnyQt.QtWidgets import (QFrame, QHBoxLayout, QPushButton, QScrollArea, QSizePolicy, QSpinBox, QSplitter,
                             QToolTip, QVBoxLayout, QWidget)

from Orange.data import DiscreteVariable, Table as Data
from Orange.preprocess.preprocess import Preprocess
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Output

from ..core.profile import BORDERLINE, NEIGHBORS, OUTLIER, RARE, TYPES, Study
from ..core.reliability import Reliability, RemoveDoubtful, by_chance, count_types, set_aside, suspicious
from ..core.tables import add_metas, number as number_var
from ..i18n import say, tr
from ._base import DISTANCE_RULES, XnnWidget, feed
from ._chart import SIGNS, mark, naming, row_name
from ._common import (BLUE, GREY, RED, Note, boolean, class_colors, dark_ink, dot, esc, is_dark, num, number,
                      one_of, percent, sanitize_settings)
from ._table import Column, Table
from .owclassspace import categorical

#: de más a menos fiar: se distinguen también en gris
TYPE_COLORS = ("#3F78B8", "#E9CB72", "#E08A2B", "#A8322B")
WRONG, UNUSUAL, UNSAFE, ASIDE, ALL = SHOW = ("wrong", "unusual", "unsafe", "aside", "all")
SHOW_NAMES = ((WRONG, "Labels that look wrong"), (UNUSUAL, "Outliers and rare rows"),
              (UNSAFE, "All but the safe ones"), (ASIDE, "Those set aside"), (ALL, "All the rows"))
BY_KIND = (("take_outliers", OUTLIER, "Outliers"), ("take_rare", RARE, "Rare rows"),
           ("take_borderline", BORDERLINE, "Borderline rows"))


class Findings:
    """La fiabilidad de cada fila y lo que saldría con las clases barajadas."""


def _look(table, k, metric, scaling, state):
    progress, stop = feed(state)
    r = Findings()
    r.table = table
    r.var, r.present = categorical(table)
    s = r.study = Study(table, k, metric, scaling, should_stop=stop, progress=lambda v: progress(.6 * v))
    r.rel = Reliability(s, k)
    r.count = count_types(r.rel.kind, s.y, s.classes)
    r.kinds_by_chance = by_chance(s, k)
    r.mean, r.chance = float(np.nanmean(r.rel.own)), s.by_chance(NEIGHBORS, k)
    return r


class OWRowReliability(XnnWidget):
    name = "Row Reliability"
    description = "Safe, borderline, rare and outlying rows, and labels that look wrong. You decide " \
                  "what to set aside."
    icon = "icons/owrowreliability.svg"
    priority = 40
    keywords = ["outliers", "noise", "mislabeled", "cleaning", "hardness", "editing", "xnn", "fiabilidad"]

    class Inputs:
        data = Input("Data", Data)

    class Outputs:
        reliable = Output("Reliable Data", Data, default=True)
        doubtful = Output("Doubtful Data", Data)
        preprocessor = Output("Preprocessor", Preprocess, dynamic=False)

    k = Setting(10)
    #: ventaja de otra clase, en %, desde la que una etiqueta parece equivocada
    threshold = Setting(60)
    show_rows = Setting(WRONG)
    take_wrong = Setting(False)
    take_outliers = Setting(False)
    take_rare = Setting(False)
    take_borderline = Setting(False)
    auto_apply = Setting(True)
    #: lo que ha marcado o desmarcado el usuario a mano: huella y pares (fila, apartada)
    by_hand = Setting(None, schema_only=True)

    want_main_area = True

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(
            DISTANCE_RULES, k=number(1, 200, int), threshold=number(5, 100, int), show_rows=one_of(SHOW),
            take_wrong=boolean, take_outliers=boolean, take_rare=boolean, take_borderline=boolean,
            auto_apply=boolean, by_hand=_by_hand))
        self.data = self.found = self.naming = None
        self.hand = {}
        self.aside, self.spared = np.zeros(0, bool), []
        self.listed = np.zeros(0, int)

        box = self.tbox(self.controlArea, "Neighbors")
        self.k_spin = self._spin(self.trow(box, "How many"), "k", 1, 200, self.run)
        self.distance_box(self.run)

        box = self.tbox(self.controlArea, "Set aside")
        self.tcheck(box, "take_wrong", "Labels that look wrong", callback=self._rules_changed)
        self.sure_spin = self._spin(self.trow(box, "Another class leads by"), "threshold", 5, 100,
                                    self._rules_changed, 5)
        self.sure_spin.setSuffix(" %")
        for attr, _, title in BY_KIND:
            self.tcheck(box, attr, title, callback=self._rules_changed)
        self.hand_note = Note()
        box.layout().addWidget(self.hand_note)
        self.forget_button = QPushButton(autoDefault=False)
        self.bind(self.forget_button.setText, "Undo what was marked by hand")
        self.forget_button.clicked.connect(self.forget)
        box.layout().addWidget(self.forget_button)
        self.stop_box()
        gui.rubber(self.controlArea)
        self.send_box("auto_apply", self.commit)

        top = QWidget()
        lay = QVBoxLayout(top)
        lay.setContentsMargins(0, 2, 0, 0)
        self.legend = Note()
        lay.addWidget(self.legend)
        self.bars = Bars(self)
        area = QScrollArea(widgetResizable=True, frameShape=QFrame.Shape.NoFrame)
        area.setWidget(self.bars)
        lay.addWidget(area, 1)
        self.verdict = Note()
        lay.addWidget(self.verdict)
        low = QWidget()
        lay = QVBoxLayout(low)
        lay.setContentsMargins(0, 2, 0, 0)
        line = QHBoxLayout()
        self.table_title = Note()
        self.table_title.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.show_combo = self.tchoice("show_rows", SHOW_NAMES, self._fill)
        self.mark_button = QPushButton(autoDefault=False)
        self.bind(self.mark_button.setText, "Set aside or put back the chosen ones")
        self.mark_button.clicked.connect(self.turn_chosen)
        line.addWidget(self.show_combo)
        line.addWidget(self.table_title, 1)
        line.addWidget(self.mark_button)
        lay.addLayout(line)
        self.list = Table(sortable=True, many=True)
        self.list.rows.checked.connect(lambda j, on: self.set_by_hand([self.listed[j]], on))
        self.list.selectionModel().selectionChanged.connect(self._tell_button)
        lay.addWidget(self.list, 1)
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(top)
        split.addWidget(low)
        split.setStretchFactor(0, 1)
        split.setStretchFactor(1, 1)
        self.mainArea.layout().addWidget(split)
        self.i18n_init("rowreliability")
        self.retranslate_dynamic()
        self._later(self._send_preprocessor)

    def _spin(self, row, attr, low, high, call, step=1):
        spin = QSpinBox(minimum=low, maximum=high, singleStep=step, value=getattr(self, attr),
                        keyboardTracking=False)

        def changed(value):
            setattr(self, attr, value)
            call()
        spin.valueChanged.connect(changed)
        row.layout().addWidget(spin)
        return spin

    # -- entrada

    @Inputs.data
    def set_data(self, data):
        self.data = data
        self.naming = None if data is None else naming(data)
        self.hand = {}
        if data is not None and self.by_hand and self.by_hand[0] == mark(data):
            self.hand = dict(map(tuple, self.by_hand[1]))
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
        self.launch(_look, self.data, self.k, self.metric_key, self.scaling_key)

    def failed(self):
        self._show(None)

    def completed(self, r):
        self._show(r)

    def _show(self, r):
        self._set_found(r)
        self.commit.now()

    def forget_found(self):
        self._set_found(None)

    def _set_found(self, r):
        self.found = r
        self._decide()
        self.retranslate_dynamic()

    # -- qué se aparta

    def rules(self):
        """Los tipos y el umbral que se quitan según las casillas."""
        return tuple(k for attr, k, _ in BY_KIND if getattr(self, attr)), \
            self.threshold / 100 if self.take_wrong else None

    def _decide(self):
        r = self.found
        self.aside, self.spared = np.zeros(0, bool), []
        if r is None:
            return
        self.aside, self.spared = set_aside(r.rel, r.study.y, *self.rules())
        for i, on in self.hand.items():
            self.aside[i] = on

    def _rules_changed(self):
        self._send_preprocessor()
        self._decided()

    def _decided(self):
        self._decide()
        self.retranslate_dynamic()
        self.commit.deferred()

    def set_by_hand(self, rows, on):
        if self.found is None:
            return
        rule, _ = set_aside(self.found.rel, self.found.study.y, *self.rules())
        for i in map(int, rows):
            if on == rule[i]:
                self.hand.pop(i, None)
            else:
                self.hand[i] = bool(on)
        self._keep_hand()

    def turn_chosen(self):
        rows = self.listed[self.list.chosen()]
        if len(rows):
            self.set_by_hand(rows, not self.aside[rows].all())

    def forget(self):
        self.hand = {}
        self._keep_hand()

    def _keep_hand(self):
        self.by_hand = [mark(self.data), sorted([i, on] for i, on in self.hand.items())] \
            if self.hand else None
        self._decided()

    # -- lo que se ve

    def retranslate_dynamic(self):
        r = self.found
        self.hand_note.setText("" if not self.hand else say("{} rows marked by hand.",
            num(len(self.hand), 0)))
        self.hand_note.setVisible(bool(self.hand))
        self.forget_button.setVisible(bool(self.hand))
        self.bars.refresh()
        self.legend.setText("" if r is None else " &nbsp; ".join(
            "%s %s" % (dot(TYPE_COLORS[i], SIGNS[i]), tr(TYPES[i])) for i in range(4))
            + " &nbsp; <span style='color:%s'>%s</span>" % (
                GREY, tr("Thin bar: with the classes shuffled.")))
        self.verdict.setText("<br>".join(self.verdict_lines()))
        self._fill()

    def verdict_lines(self):
        r = self.found
        if r is None:
            return [tr("Connect data with a categorical target to see how reliable its rows are.")
                    if self.data is None else ""]
        n = int(r.rel.known.sum())
        wrong = int(suspicious(r.rel, self.threshold / 100).sum())
        out = [tr("On average, {} of the neighbors are of the same class. With the classes shuffled it "
                  "would be {}.").format(percent(r.mean), percent(r.chance))]
        if (r.mean - r.chance) / max(1 - r.chance, 1e-9) < .05:
            out[0] += " <b>%s</b>" % tr("There is hardly any difference: here the neighbors say nothing "
                                        "about wrong labels.")
        out += [say("<b>{}</b> labels look wrong ({}): another class leads by {} or more among their "
                  "neighbors.", num(wrong, 0), percent(wrong / n, 1), percent(self.threshold / 100))]
        if wrong:
            out[1] += " " + tr("It is a hint, not a proof: look at them before deciding.")
        gone = int(self.aside.sum())
        if gone:
            out.append(say("<b>{}</b> rows are set aside and {} stay.",
                num(gone, 0), num(len(self.aside) - gone, 0)))
        else:
            out.append(tr("Nothing is set aside: tick a rule on the left or mark rows in the table."))
        if self.spared:
            out.append(tr("The rules would leave no rows of {}, so they do not touch it.").format(
                esc(", ".join(r.var.values[c] for c in self.spared))))
        if gone:
            out.append(tr("A model tested without the difficult rows always looks better. To compare "
                          "fairly, give the Preprocessor to the model: it only cleans the training rows."))
        return out

    def _rows(self):
        """Las filas de la tabla, las más sospechosas primero."""
        r = self.found
        rel, known = r.rel, r.rel.known
        with np.errstate(invalid="ignore"):
            hit = {WRONG: suspicious(rel, self.threshold / 100), UNUSUAL: rel.kind >= RARE,
                   UNSAFE: rel.kind >= BORDERLINE, ASIDE: self.aside, ALL: known}[self.show_rows]
        rows = np.flatnonzero(hit)
        return rows[np.argsort(-np.nan_to_num(rel.suspicion[rows], nan=-2), kind="stable")]

    def _fill(self):
        r = self.found
        kept = self.listed[self.list.chosen()] if r is not None and len(self.listed) else []
        bar = self.list.verticalScrollBar().value()
        if r is None:
            self.listed = np.zeros(0, int)
            self.list.fill([], 0)
            self.table_title.setText("")
            self._tell_button()
            return
        rows = self.listed = self._rows()
        rel, y, values = r.rel, r.study.y, r.var.values
        colors = class_colors(r.var, is_dark(self))

        def cls(j):
            return "?" if np.isnan(y[rows[j]]) else values[int(y[rows[j]])]

        def kind(j):
            t = rel.kind[rows[j]]
            return "?" if np.isnan(t) else "%s %s" % (SIGNS[int(t)], tr(TYPES[int(t)]))

        def lead(j):
            return np.nan_to_num(rel.suspicion[rows[j]], nan=-2)
        self.list.fill([
            Column(tr("Aside"), lambda j: "", lambda j: not self.aside[rows[j]],
                   check=lambda j: bool(self.aside[rows[j]]),
                   tip=lambda j: tr("Tick it to set the row aside")),
            Column(tr("Row"), lambda j: row_name(self.data, int(rows[j]), self.naming), lambda j: rows[j]),
            Column(r.var.name, cls, cls,
                   ink=lambda j: colors[int(y[rows[j]])] if np.isfinite(y[rows[j]]) else QColor(GREY)),
            Column(tr("Its neighbors say"), lambda j: values[rel.other[rows[j]]] if lead(j) > 0 else
                   tr("the same"), lambda j: values[rel.other[rows[j]]] if lead(j) > 0 else "",
                   ink=lambda j: colors[rel.other[rows[j]] if lead(j) > 0 or np.isnan(y[rows[j]])
                                        else int(y[rows[j]])]),
            Column(tr("Lead"), lambda j: percent(rel.suspicion[rows[j]]), lead,
                   bar=lambda j: max(lead(j), 0), ink=lambda j: RED),
            Column(tr("Type"), kind, lambda j: np.nan_to_num(rel.kind[rows[j]], nan=-1)),
            Column(tr("Difficulty"), lambda j: percent(rel.difficulty[rows[j]]),
                   lambda j: np.nan_to_num(rel.difficulty[rows[j]], nan=-1),
                   bar=lambda j: np.nan_to_num(rel.difficulty[rows[j]]), ink=lambda j: BLUE)], len(rows))
        self.table_title.setText("&nbsp;" + say("{} rows", num(len(rows), 0)))
        self._choose_again(kept)
        self.list.verticalScrollBar().setValue(bar)
        self._tell_button()

    def _choose_again(self, kept):
        """Al marcar una fila la tabla se rehace: lo elegido sigue elegido."""
        if not len(kept):
            return
        kept, chosen, m = set(map(int, kept)), QItemSelection(), self.list.rows
        for at, j in enumerate(m.order):
            if int(self.listed[j]) in kept:
                chosen.select(m.index(at, 0), m.index(at, m.columnCount() - 1))
        self.list.selectionModel().select(chosen, QItemSelectionModel.SelectionFlag.ClearAndSelect)

    def _tell_button(self, *_):
        self.mark_button.setEnabled(self.found is not None and bool(len(self.list.chosen())))

    # -- salidas

    def _send_preprocessor(self):
        kinds, threshold = self.rules()
        self.Outputs.preprocessor.send(RemoveDoubtful(self.k, kinds, threshold, self.metric_key,
                                                      self.scaling_key))

    @gui.deferred
    def commit(self):
        r = self.found
        if r is None:
            self.Outputs.reliable.send(None)
            self.Outputs.doubtful.send(None)
            return
        rel, var = r.rel, r.var
        out = add_metas(r.table, [
            (DiscreteVariable("XNN Row Type", values=TYPES), rel.kind),
            (number_var("XNN Difficulty"), rel.difficulty),
            (number_var("XNN Lead"), rel.suspicion),
            (DiscreteVariable("XNN Suggested Class", values=var.values),
             np.where(rel.known & (np.nan_to_num(rel.suspicion) <= 0), r.study.y, rel.other))])
        self.Outputs.reliable.send(out[~self.aside] if not self.aside.all() else None)
        self.Outputs.doubtful.send(out[self.aside] if self.aside.any() else None)

    def send_report(self):
        if self.found is None:
            return
        rules = [tr(t) for a, _, t in BY_KIND if getattr(self, a)]
        if self.take_wrong:
            rules.insert(0, "%s (%s)" % (tr("Labels that look wrong"), percent(self.threshold / 100)))
        self.report_items([(tr("Neighbors"), num(self.k, 0)), (tr("Distance"), self.distance_text()),
                           (tr("Set aside"), ", ".join(rules) or "–")])
        self.report_raw("<p>%s</p>" % "<br>".join(self.verdict_lines()))
        self.report_table(tr(dict(SHOW_NAMES)[self.show_rows]), self.list)

    def sizeHint(self):
        return QSize(1040, 740)


class Bars(QWidget):
    """Una barra por clase, partida según el tipo de sus filas, y debajo, fina, la que saldría con las
    clases barajadas. A la derecha, cuántas se apartan."""
    HIGH = 40

    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.setMouseTracking(True)

    def refresh(self):
        r = self.owner.found
        self.setMinimumHeight(8 + self.HIGH * (0 if r is None else len(r.present)))
        self.update()

    def _place(self):
        """(margen izquierdo, ancho de las barras)"""
        fm, r = self.fontMetrics(), self.owner.found
        left = min(max(fm.horizontalAdvance(r.var.values[c]) for c in r.present) + 34, 190)
        right = fm.horizontalAdvance("−00.000 (100 %)") + 12
        return left, max(self.width() - left - right, 60)

    def paintEvent(self, _):
        o = self.owner
        r = o.found
        if r is None:
            return
        p = QPainter(self)
        p.setRenderHint(p.RenderHint.Antialiasing)
        ink, fm = dark_ink(o), self.fontMetrics()
        colors = class_colors(r.var, is_dark(o))
        left, wide = self._place()
        y_ = r.study.y
        for row, c in enumerate(r.present):
            top = 4 + row * self.HIGH
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(colors[c])
            p.drawEllipse(QPointF(10, top + 13), 4.5, 4.5)
            p.setPen(ink)
            p.drawText(QRectF(20, top, left - 28, 26), Qt.AlignmentFlag.AlignVCenter,
                       fm.elidedText(r.var.values[c], Qt.TextElideMode.ElideRight, left - 28))
            total = r.count[c].sum()
            for part, high, at, alpha in ((r.count[c], 20, top + 3, 255),
                                          (r.kinds_by_chance[c], 5, top + 25, 130)):
                x = float(left)
                for t in range(4):
                    w = wide * part[t] / max(part.sum(), 1)
                    fill = QColor(TYPE_COLORS[t])
                    fill.setAlpha(alpha)
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(fill)
                    p.drawRect(QRectF(x, at, w, high))
                    said = num(part[t], 0)
                    if high > 10 and w > fm.horizontalAdvance(said) + 6:
                        p.setPen(QColor("#222222" if t == 1 else "#ffffff"))
                        p.drawText(QRectF(x, at, w, high), Qt.AlignmentFlag.AlignCenter, said)
                    x += w
            gone = int((o.aside & (y_ == c)).sum())
            p.setPen(ink if gone else QColor(GREY))
            p.drawText(QRectF(left + wide + 8, top, 140, 26), Qt.AlignmentFlag.AlignVCenter,
                       "−%s (%s)" % (num(gone, 0), percent(gone / total)) if gone else "0")
        p.end()

    def mouseMoveEvent(self, ev):
        r = self.owner.found
        at = ev.position() if hasattr(ev, "position") else ev.pos()
        row = int((at.y() - 4) // self.HIGH)
        if r is None or not 0 <= row < len(r.present):
            QToolTip.hideText()
            return
        c = r.present[row]
        said = ["<b>%s</b>" % esc(r.var.values[c])]
        n, m = r.count[c], r.kinds_by_chance[c]
        for t in range(4):
            said.append("%s %s: %s (%s); %s %s" % (
                SIGNS[t], tr(TYPES[t]), num(n[t], 0), percent(n[t] / max(n.sum(), 1)), tr("shuffled"),
                percent(m[t] / max(m.sum(), 1))))
        QToolTip.showText(self.mapToGlobal(at.toPoint() if hasattr(at, "toPoint") else at),
                          "<br>".join(said), self)


def _by_hand(v):
    if v is None:
        return None
    (n, crc), pairs = v
    pairs = [[int(i), bool(on)] for i, on in pairs]
    if not all(0 <= i < n for i, _ in pairs):
        raise ValueError(v)
    return [[int(n), int(crc)], pairs]



if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWRowReliability).run(Data("iris"))
