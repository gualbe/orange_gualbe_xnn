# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Widget «Enhanced Learner»: un modelo cualquiera, ayudado por el vecindario de cada fila."""
from AnyQt.QtCore import QSize

from Orange.data import Table as Data
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview

from ..core.enhance import COLUMNS, LABELS, WAYS, WEIGHTS, EnhancedLearner, learns_numbers
from ..core.features import NEAREST, REACH, SHARES
from ..core.models import MOST_COPIES
from ..core.neighbors import DISTANCE, UNIFORM
from ..i18n import LocalizedMessage, tr
from ._base import DISTANCE_RULES
from ._common import BLUE, RED, Note, boolean, esc, num, number, one_of, sanitize_settings
from ._enhancer import ALONE, EnhancerWidget
from ._strips import MEASURE_NAMES, said
from ._table import Column, Table

WAY_NAMES = ((LABELS, "It learns what its neighborhood says"), (COLUMNS, "It sees what its neighborhood says"),
             (WEIGHTS, "Reliable rows count more"))
SHORT_NAMES = {LABELS: "Extended labels", COLUMNS: "More columns", WEIGHTS: "Weights"}
WHAT = {
    LABELS: "Instead of the class of each row, the model learns a mix of its class and those of its neighbors.",
    COLUMNS: "The variables of the model get new ones: the votes of the neighbors, how near each class is and "
             "how far the neighborhood reaches.",
    WEIGHTS: "The more neighbors agree with the class of a row, the more it weighs."}


class OWEnhancedLearner(EnhancerWidget):
    name = "Enhanced Learner"
    description = "Any Learner, helped by the neighborhood of each row, and whether it is worth it."
    icon = "icons/owenhancedlearner.svg"
    priority = 60
    keywords = ["learner", "meta", "extended labels", "weights", "features", "xnn", "mejorar"]

    way = Setting(LABELS)
    k = Setting(10)
    own_percent = Setting(50)
    by_distance = Setting(False)
    use_shares = Setting(True)
    use_nearest = Setting(True)
    use_reach = Setting(True)

    SUFFIX = " + XNN"

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(
            self.ENHANCER_RULES, **DISTANCE_RULES, way=one_of(WAYS), k=number(1, 200, int),
            own_percent=number(0, 100, int), by_distance=boolean, use_shares=boolean, use_nearest=boolean,
            use_reach=boolean))
        self._begin()
        box = self.tbox(self.controlArea, "How the neighbors help")
        self.way_buttons = self.tradios(box, "way", WAY_NAMES, self._way_changed)
        self.what = Note()
        box.layout().addWidget(self.what)
        self.own_row, spin = self.spin_row(box, "Weight of its own class", "own_percent", 0, 100, 10)
        spin.setSuffix(" %")
        self.checks = [self.tcheck(box, attr, title, callback=self._parts_changed) for attr, title in (
            ("use_shares", "How its neighbors vote"), ("use_nearest", "How near each class is"),
            ("use_reach", "How far its neighborhood reaches"))]
        box = self.tbox(self.controlArea, "Neighbors")
        self.spin_row(box, "How many", "k", 1, 200)
        self.tcheck(box, "by_distance", "The nearer, the more it counts", callback=self.run)
        self.distance_box(self.run)
        self.stop_box()
        gui.rubber(self.controlArea)
        self.versus_box.strips.pickable = True
        self.versus_box.strips.picked.connect(self._picked)
        self.all_table = Table()
        self.all_table.pointed.connect(lambda i: self._later(lambda: self._picked(self.lines()[i][0])))
        self.mainArea.layout().addWidget(self.versus_box)
        self.mainArea.layout().addWidget(self.all_table, 1)
        self.i18n_init("enhancedlearner")
        self.tell_controls()
        self.retranslate_dynamic()

    def show_versus(self):
        """Debajo, todas las medidas a la vez."""
        super().show_versus()
        v = None if self.found is None else self.found.versus
        self.all_table.setVisible(v is not None)
        if v is None:
            self.all_table.fill([], 0)
            return
        lines = self.lines()

        def column(j, m):
            return Column(tr(MEASURE_NAMES[m]), lambda i: tr("it failed") if lines[i][0] in v.errors
                          else said(m, v.mean(lines[i][0], j)))
        self.all_table.fill([Column(tr("Model"), lambda i: lines[i][1], ink=lambda i: BLUE if not i else RED)]
                            + [column(j, m) for j, (m, _) in enumerate(v.measures)], len(lines))
        self.all_table.go_to([k for k, _ in lines].index(self.mine()) if self.mine() in dict(lines) else -1)

    def _parts_changed(self):
        if not (self.use_shares or self.use_nearest or self.use_reach):
            self.use_shares = True                  # sin ninguna columna no hay nada que añadir
        self.run()

    def _picked(self, key):
        if key in self.way_buttons:
            self.way_buttons[key].setChecked(True)

    def _way_changed(self):
        """Las tres formas ya están comparadas: solo cambia el modelo que sale."""
        self.run() if self.found is None else self._send_way()

    def _send_way(self):
        found, kept = self.found, self.found.versus
        self.halt()
        self.clear_notes()
        self.tell_controls()
        learner = self.send_learner()
        if self.base is None or kept is None:
            self.run()
            return
        self.launch(_refit, learner, found, self.data)

    def tell_controls(self):
        self.what.setText(tr(WHAT[self.way]))
        self.own_row.setVisible(self.way == LABELS)
        for c in self.checks:
            c.setVisible(self.way == COLUMNS)

    def _made(self, way):
        parts = [p for p, on in ((SHARES, self.use_shares), (NEAREST, self.use_nearest),
                                 (REACH, self.use_reach)) if on]
        return EnhancedLearner(self.base, way, self.k, parts, self.own_percent / 100,
                               DISTANCE if self.by_distance else UNIFORM, self.metric_key, self.scaling_key)

    def enhanced(self):
        return self._made(self.way)

    def _ways(self):
        return [w for w, _ in WAY_NAMES if w != WEIGHTS or not self._numeric()]

    def variants(self):
        return [(ALONE, self.base)] + [(w, self._made(w)) for w in self._ways()]

    def lines(self):
        return [(ALONE, self.base.name if self.base is not None else "")] + [
            (w, tr(SHORT_NAMES[w])) for w in self._ways()]

    def mine(self):
        return self.way

    def unfit(self):
        return "Weights need a categorical target. Choose another way of helping." \
            if self.way == WEIGHTS and self._numeric() else ""

    def notes(self, r):
        out = []
        if r.base is None or self._numeric():
            return out
        weighs = getattr(r.base, "supports_weights", False)
        if not weighs and (self.way == WEIGHTS or self.way == LABELS
                           and not learns_numbers(r.base, r.data.domain)):
            out.append(LocalizedMessage("This Learner takes no weights: rows are repeated, up to {} times.",
                                        MOST_COPIES))
        return out

    def retranslate_dynamic(self):
        self.what.setText(tr(WHAT[self.way]))
        super().retranslate_dynamic()

    def send_report(self):
        items = [(tr("Learner"), esc(self.base.name if self.base is not None else "–")),
                 (tr("How the neighbors help"), tr(dict(WAY_NAMES)[self.way])),
                 (tr("Neighbors"), num(self.k, 0)), (tr("Distance"), self.distance_text())]
        self.report_items(items)
        if self.found is not None:
            self.report_versus()

    def sizeHint(self):
        return QSize(960, 640)


def _refit(learner, r, data, state):
    """El modelo con todas las filas; lo comparado no cambia."""
    out = type(r)()
    out.__dict__.update(r.__dict__)
    out.model = out.failure = None
    try:
        out.model = learner(data)
        out.model.name = learner.name
    except Exception as ex:  # pylint: disable=broad-except
        out.failure = ex
    return out


if __name__ == "__main__":  # pragma: no cover
    from Orange.modelling import TreeLearner
    WidgetPreview(OWEnhancedLearner).run(set_data=Data("heart_disease"), set_learner=TreeLearner())
