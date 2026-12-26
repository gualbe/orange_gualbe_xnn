# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Widget «Class Splitter»: las clases grandes, partidas en zonas para que un modelo las aprenda mejor."""
from Orange.data import Table as Data
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Output

from ..core.space import SCALINGS
from ..core.split import BALANCE, EQUAL, LEAST, MODES, SEEN, Split, SplitLearner
from ..core.traits import trait_text, traits
from ..core.zones import flat
from ..i18n import say, tr
from ._common import Note, class_colors, esc, is_dark, num, number, one_of, percent, sanitize_settings
from ._enhancer import ALONE, EnhancerWidget, Findings, shades
from ._groups import GroupsWidget
from ._table import Column

MODE_NAMES = ((SEEN, "Where separate zones are seen"), (BALANCE, "The large ones, to match the smallest"),
              (EQUAL, "All of them, into as many"))


def _look(mode, parts, scaling, seed):
    def work(data, stop, _):
        r = Findings()
        r.split = s = Split(data, mode, parts, scaling, seed, stop)
        r.xy, r.kept = flat(s.x)
        r.traits = [trait_text(traits(data[s.part >= 0], (s.part == i)[s.part >= 0]))
                    if len(s.pieces(c)) > 1 else "" for i, c in enumerate(s.owner)]
        return r
    return work


#: clases partidas que se nombran en el resumen
MOST_TOLD = 4


class OWClassSplitter(GroupsWidget):
    name = "Class Splitter"
    description = "Splits classes into zones so that a Learner can learn each one apart. It always answers " \
                  "with the original classes."
    icon = "icons/owclasssplitter.svg"
    priority = 70
    keywords = ["class decomposition", "imbalance", "clusters", "subclasses", "learner", "xnn", "trocear"]

    class Outputs(EnhancerWidget.Outputs):
        data = Output("Data", Data)

    mode = Setting(SEEN)
    parts = Setting(4)
    seed = Setting(0)

    SUFFIX = ", split"

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(self.ENHANCER_RULES, scaling_key=one_of(SCALINGS), mode=one_of(MODES),
                                     parts=number(2, 20, int), seed=number(0, 9999, int)))
        self._begin()
        box = self.tbox(self.controlArea, "Split the classes")
        self.tradios(box, "mode", MODE_NAMES, self.run)
        self.parts_row, _ = self.spin_row(box, "Zones, at most", "parts", 2, 20)
        self.scaling_row(box)
        self.spin_row(box, "Seed", "seed", 0, 9999)
        box = self.tbox(self.controlArea, "In short")
        self.short_note = Note()
        box.layout().addWidget(self.short_note)
        self.stop_box()
        gui.rubber(self.controlArea)
        self._main()
        self.i18n_init("classsplitter")
        self.retranslate_dynamic()

    def looker(self):
        return _look(self.mode, self.parts, self.scaling_key, self.seed)

    def enhanced(self):
        return SplitLearner(self.base, self.mode, self.parts, self.scaling_key, self.seed)

    def lines(self):
        return [(ALONE, self.base.name if self.base is not None else ""), ("mine", tr("With its classes split"))]

    # -- lo que se ve

    def group_style(self, r):
        s = r.look.split
        colors, own = class_colors(s.var, is_dark(self)), []
        for c in s.classes:
            own += shades(colors[c], len(s.pieces(c)))
        return s.part, own

    def row_text(self, r, i):
        s = r.look.split
        return s.names[s.part[i]] if s.part[i] >= 0 else tr("without a class")

    def retranslate_dynamic(self):
        super().retranslate_dynamic()
        self.draw_map()
        r, t = self.found, self.groups_table
        if r is None or r.look is None:
            t.fill([], 0)
            self.short_note.setText(tr("Connect data with a categorical target.") if self.data is None else "")
            return
        s = r.look.split
        colors = self.group_style(r)[1]
        most = max(s.size)
        t.fill([Column(tr("Zone"), lambda i: s.names[i], ink=lambda i: colors[i]),
                Column(tr("Rows"), lambda i: num(s.size[i], 0), bar=lambda i: s.size[i] / most,
                       ink=lambda i: colors[i]),
                Column(tr("What sets it apart"), lambda i: r.look.traits[i] or tr("not split"))], len(s.owner))
        self.map_view.set_heading(tr("The rows, seen from where they differ the most: {} of the differences.")
                                  .format(percent(r.look.kept)))
        self.short_note.setText("<br>".join(self.short_lines()))

    def short_lines(self):
        s = self.found.look.split
        cut = [c for c in s.classes if len(s.pieces(c)) > 1]
        if not cut:
            return [tr("No class is split: {}").format(
                tr("no separate zones are seen in any of them.") if self.mode == SEEN else
                tr("they are of similar sizes.") if self.mode == BALANCE and
                max(s.size) >= 2 * LEAST else tr("some zone would have fewer than {} rows.").format(LEAST))]
        out = [say("{} classes are split:", num(len(cut), 0)) + " " + ", ".join(
            [tr("{} into {}").format(esc(s.var.values[c]), len(s.pieces(c))) for c in cut[:MOST_TOLD]]
            + ([tr("and {} more").format(len(cut) - MOST_TOLD)] if len(cut) > MOST_TOLD else [])) + "."]
        count = [sum(s.size[i] for i in s.pieces(c)) for c in s.classes]
        out.append(tr("The largest class was {} times the smallest; now, the largest zone is {} times.").format(
            num(max(count) / min(count), 1), num(max(s.size) / min(s.size), 1)))
        if self.mode == EQUAL and any(len(s.pieces(c)) < self.parts for c in s.classes):
            out.append(tr("Not all of them reach {} zones: one with fewer than {} rows is joined to the nearest.").format(
                self.parts, LEAST))
        return out

    def worth_comparing(self):
        r = self.found
        return r is None or r.look is None or r.look.split.split

    def verdict_lines(self):
        if self.found is not None and self.found.versus is not None and not self.worth_comparing():
            return [tr("Nothing is split, so the model is the same one.")]
        return super().verdict_lines()

    def send_look(self, r):
        self.Outputs.data.send(None if r is None or r.look is None else r.look.split.table(r.data))

    def send_report(self):
        if self.found is None or self.found.look is None:
            return
        self.report_items([(tr("Learner"), esc(self.base.name if self.base is not None else "–")),
                           (tr("Split the classes"), tr(dict(MODE_NAMES)[self.mode]))])
        self.report_raw("<p>%s</p>" % "<br>".join(self.short_lines()))
        self.report_plot("", self.map_view.plotItem)
        self.report_table(self.groups_table)
        self.report_versus()


if __name__ == "__main__":  # pragma: no cover
    from Orange.classification import NaiveBayesLearner
    WidgetPreview(OWClassSplitter).run(set_data=Data("heart_disease"), set_learner=NaiveBayesLearner())
