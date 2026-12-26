# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Widget «Subproblem Learner»: un modelo para cada grupo de filas y un reparto suave entre ellos."""
import numpy as np

from Orange.data import DiscreteVariable, Table as Data
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Output

from ..core.space import SCALINGS
from ..core.subproblems import FEW, PROFILE, SOURCES, VARIABLES, Gate, SubproblemLearner
from ..core.tables import add_metas, number as number_var
from ..core.traits import trait_text, traits
from ..core.zones import flat
from ..i18n import LocalizedMessage, say, tr
from ._common import Note, boolean, esc, is_dark, mix, num, number, one_of, percent, \
    sanitize_settings, short
from ._enhancer import ALONE, EnhancerWidget, Findings
from ._groups import GroupsWidget
from ._table import Column

SOURCE_NAMES = ((VARIABLES, "Rows with similar values"), (PROFILE, "Rows with similar neighborhoods"))
#: colores de los grupos, que no son los de las clases
COLORS = ("#5B6ABF", "#C2703D", "#2E8B7A", "#A8518A", "#8A8F2F", "#4C9ACF", "#B5485A", "#6E6E6E",
          "#7A5CC0", "#3F8F3F")


def _look(source, groups, soft, k, scaling, seed):
    def work(data, stop, _):
        r = Findings()
        y = np.asarray(data.Y, float).ravel()
        known = np.isfinite(y)
        r.gate = g = Gate(data[known], source, groups, soft, k, scaling, seed)
        r.share = np.zeros((len(data), len(g.centres)))
        r.share[known] = g.share
        if not known.all():
            r.share[~known] = g.belongs(g.where(data[~known]))
        r.group = r.share.argmax(axis=1)
        x = np.empty((len(data), g.x.shape[1]))
        x[known] = g.x
        if not known.all():
            x[~known] = g.where(data[~known])
        r.xy, r.kept = flat(x)
        r.rows = np.bincount(r.group, minlength=len(g.centres))
        r.traits = [trait_text(traits(data, r.group == i)) for i in range(len(g.centres))]
        r.y, r.known = y, known
        return r
    return work


class OWSubproblemLearner(GroupsWidget):
    name = "Subproblem Learner"
    description = "Splits the rows into groups, trains a model for each one and blends their answers. It tells " \
                  "whether that beats a single model."
    icon = "icons/owsubproblemlearner.svg"
    priority = 80
    keywords = ["mixture of experts", "clusters", "groups", "local models", "learner", "xnn", "subproblemas"]

    class Outputs(EnhancerWidget.Outputs):
        data = Output("Data", Data)

    source = Setting(VARIABLES)
    groups = Setting(3)
    soft = Setting(True)
    k = Setting(10)
    seed = Setting(0)

    SUFFIX = ", by groups"

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(
            self.ENHANCER_RULES, scaling_key=one_of(SCALINGS), source=one_of(SOURCES), groups=number(2, 10, int),
            soft=boolean, k=number(1, 200, int), seed=number(0, 9999, int)))
        self._begin()
        box = self.tbox(self.controlArea, "Groups")
        self.tradios(box, "source", SOURCE_NAMES, self.run)
        self.spin_row(box, "How many", "groups", 2, 10)
        self.k_row, _ = self.spin_row(box, "Neighbors", "k", 1, 200)
        self.tcheck(box, "soft", "Rows in between belong to several", callback=self.run)
        self.scaling_row(box)
        self.spin_row(box, "Seed", "seed", 0, 9999)
        box = self.tbox(self.controlArea, "In short")
        self.short_note = Note()
        box.layout().addWidget(self.short_note)
        self.stop_box()
        gui.rubber(self.controlArea)
        self._main()
        self.i18n_init("subproblemlearner")
        self.tell_controls()
        self.retranslate_dynamic()

    def tell_controls(self):
        self.k_row.setVisible(self.source == PROFILE)

    def looker(self):
        return _look(self.source, self.groups, self.soft, self.k, self.scaling_key, self.seed)

    def enhanced(self):
        return SubproblemLearner(self.base, self.source, self.groups, self.soft, self.k, self.scaling_key, self.seed)

    def lines(self):
        return [(ALONE, tr("{}, a single model").format(self.base.name) if self.base is not None else ""),
                ("mine", tr("One for each group"))]

    def notes(self, r):
        out = []
        if r.model is not None and r.model.borrowed:
            out.append(LocalizedMessage("The model of all the rows is used in {} groups, where there are fewer than {} "
                                        "rows or it could not be trained.", len(r.model.borrowed), FEW))
        return out

    # -- lo que se ve

    def group_style(self, r):
        dark = is_dark(self)
        n = r.look.share.shape[1]
        return r.look.group, [mix(c, "#ffffff", .75 if dark else 1) for c in COLORS[:n]]

    def _group_name(self, i):
        return tr("Group {}").format(i + 1)

    def row_text(self, r, i):
        s = r.look.share[i]
        order = [g for g in np.argsort(-s, kind="stable") if s[g] >= .005]
        return ", ".join("%s: %s" % (self._group_name(int(g)), percent(s[g])) for g in order)

    def _hits(self, r, key, i):
        """Acierto (o RMSE) de un modelo en las filas de un grupo, predichas sin ellas."""
        v = r.versus
        if v is None or key in v.errors:
            return np.nan
        mine = r.look.group[v.rows] == i
        value = v.answers[key][0][mine]
        if not mine.any():
            return np.nan
        return float((value == v.y[mine]).mean()) if v.discrete else float(np.sqrt(((value - v.y[mine]) ** 2).mean()))

    def retranslate_dynamic(self):
        super().retranslate_dynamic()
        self.draw_map()
        r, t = self.found, self.groups_table
        if r is None or r.look is None:
            t.fill([], 0)
            self.short_note.setText(tr("Connect data with a target.") if self.data is None else "")
            return
        look, var = r.look, r.data.domain.class_var
        n = len(look.rows)
        colors = self.group_style(r)[1]
        most = max(look.rows.max(), 1)

        def classes(i):
            y = look.y[look.known & (look.group == i)]
            if not len(y):
                return "–"
            if not var.is_discrete:
                return var.str_val(y.mean())
            count = np.bincount(y.astype(int), minlength=len(var.values)) / len(y)
            return ", ".join("%s: %s" % (var.values[c], percent(count[c]))
                             for c in np.argsort(-count, kind="stable")[:2] if count[c] > 0)
        columns = [Column(tr("Group"), self._group_name, ink=lambda i: colors[i]),
                   Column(tr("Rows"), lambda i: num(look.rows[i], 0), bar=lambda i: look.rows[i] / most,
                          ink=lambda i: colors[i]),
                   Column(var.name, classes), Column(tr("What sets it apart"), lambda i: look.traits[i])]
        if r.versus is not None:
            show = percent if var.is_discrete else short
            for key, title in ((ALONE, "Single"), ("mine", "By groups")):
                columns.insert(-1, Column(tr(title), lambda i, key=key: show(self._hits(r, key, i)), tip=lambda i: tr(
                    "Accuracy in the rows of this group, predicted without them") if var.is_discrete else tr(
                    "Error (RMSE) in the rows of this group, predicted without them")))
        t.fill(columns, n)
        self.map_view.set_heading((tr("The rows, by what their neighbors say.") if self.source == PROFILE else
                                   tr("The rows, seen from where they differ the most: {} of the differences.").format(
                                       percent(look.kept))))
        self.short_note.setText("<br>".join(self.short_lines()))

    def short_lines(self):
        look = self.found.look
        n = len(look.rows)
        out = [say("{} groups, of {} to {} rows.", num(n, 0), num(look.rows.min(), 0), num(look.rows.max(), 0))]
        if n < self.groups:
            out.append(tr("There are not enough different rows for more."))
        if self.soft:
            between = float((look.share.max(axis=1) < .8).mean())
            out.append(tr("{} of the rows are in between: several models answer them.").format(percent(between)))
        if self.source == PROFILE:
            out.append(tr("These groups come from the classes of the neighbors, never from that of the row."))
        return out

    def send_look(self, r):
        if r is None or r.look is None:
            self.Outputs.data.send(None)
            return
        look = r.look
        names = ["Group %d" % (i + 1) for i in range(look.share.shape[1])]
        self.Outputs.data.send(add_metas(r.data, [(DiscreteVariable("XNN Group", values=names), look.group)] + [
            (number_var("XNN %s" % g), look.share[:, i]) for i, g in enumerate(names)]))

    def send_report(self):
        if self.found is None or self.found.look is None:
            return
        self.report_items([(tr("Learner"), esc(self.base.name if self.base is not None else "–")),
                           (tr("Groups"), "%s: %s" % (tr(dict(SOURCE_NAMES)[self.source]), num(self.groups, 0)))])
        self.report_raw("<p>%s</p>" % "<br>".join(self.short_lines()))
        self.report_plot("", self.map_view.plotItem)
        self.report_table(self.groups_table)
        self.report_versus()


if __name__ == "__main__":  # pragma: no cover
    from Orange.classification import LogisticRegressionLearner
    WidgetPreview(OWSubproblemLearner).run(set_data=Data("heart_disease"), set_learner=LogisticRegressionLearner())
