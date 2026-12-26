# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""El mapa de las clases: cada fila, en el sitio que le da su vecindario."""
import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtGui import QColor
from AnyQt.QtWidgets import QSizePolicy, QSpinBox

from Orange.data import Table
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.annotated_data import (ANNOTATED_DATA_SIGNAL_NAME, create_annotated_table)
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Output

from ..core.layout import SEGMENT, TRIANGLE, Layout, bloom, stacks
from ..core.neighbors import DISTANCE, UNIFORM
from ..core.profile import BLENDED, FORMS, GEOMETRIC, NEIGHBORS, TYPES, Study, margins, types_of
from ..core.tables import add_metas, profile_columns
from ..i18n import LocalizedError, LocalizedMessage, say, tr
from ._base import DISTANCE_RULES, XnnWidget, feed
from ._chart import (NEW_SHAPE, NEW_SIGN, SHAPES, SIGNS, SIZES, PointsPlot, choose, label, mark, naming,
                     row_name, spokes, spread_text)
from ._common import (GREY, Note, boolean, class_colors, dark_ink, dot, esc, is_dark, legible, num, number,
                      one_of, percent, sanitize_settings, text)

FORM_NAMES = ((NEIGHBORS, "The classes of its neighbors"),
              (BLENDED, "Its own class and its neighbors"),
              (GEOMETRIC, "How near each class is"))


class Findings:
    """Lo calculado: el perfil, el tipo y el sitio de cada fila."""


def categorical(table):
    var = table.domain.class_var
    if var is None or not var.is_discrete:
        raise LocalizedError("A categorical target is needed. For a numeric one, use Discretize first.")
    y = np.asarray(table.Y, float)
    present = np.unique(y[np.isfinite(y)]).astype(int)
    if len(present) < 2:
        raise LocalizedError("Rows of at least two classes are needed.")
    return var, present


def _look(table, form, k, weights, own, metric, scaling, state):
    progress, stop = feed(state)
    r = Findings()
    r.table = table
    r.var, r.present = categorical(table)
    s = r.study = Study(table, k, metric, scaling, should_stop=stop, progress=lambda v: progress(.7 * v))
    r.p = s.profile(form, k, weights, own, stop, lambda v: progress(.7 + .2 * v))
    r.margin = margins(r.p, s.y)
    r.kind = types_of(s.own_share(k))
    known = s.trained
    mine = r.p[known, s.y[known].astype(int)]
    r.mean = float(mine.mean())
    count = np.bincount(s.y[known].astype(int), minlength=s.classes)
    r.count = count
    r.each = np.bincount(s.y[known].astype(int), mine, s.classes) / np.maximum(count, 1)
    r.chance = s.by_chance(form, k, weights, own, stop)
    return r


class OWClassSpace(XnnWidget):
    name = "Class Space"
    description = "A map with a corner for each class: every row sits where its neighborhood says."
    icon = "icons/owclassspace.svg"
    priority = 10
    keywords = ["map", "class", "triangle", "ternary", "simplex", "neighborhood", "xnn", "mapa"]

    class Inputs:
        data = Input("Data", Table)

    class Outputs:
        selected = Output("Selected Data", Table, default=True)
        annotated = Output(ANNOTATED_DATA_SIGNAL_NAME, Table)

    form = Setting(NEIGHBORS)
    k = Setting(10)
    by_distance = Setting(False)
    own_percent = Setting(50)
    #: con cuatro clases o más: el nombre de la que se mira contra su rival, o "" para el polígono
    focus = Setting("", schema_only=True)
    auto_apply = Setting(True)
    #: filas elegidas, con la huella de su tabla
    chosen = Setting(None, schema_only=True)

    want_main_area = True

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(
            DISTANCE_RULES, form=one_of(FORMS), k=number(1, 200, int), by_distance=boolean,
            own_percent=number(0, 100, int), focus=text, auto_apply=boolean, chosen=_chosen))
        self.data = self.found = self.layout_ = self.naming = None
        self.selected = np.zeros(0, bool)

        box = self.tbox(self.controlArea, "Each row sits according to")
        self.tradios(box, "form", FORM_NAMES, self.run)
        self.k_row = self.trow(box, "Neighbors")
        self.k_spin = self._spin(self.k_row, "k", 1, 200)
        self.own_row = self.trow(box, "Weight of its own class")
        self.own_spin = self._spin(self.own_row, "own_percent", 0, 100, 10)
        self.own_spin.setSuffix(" %")
        self.near_check = self.tcheck(box, "by_distance", "The nearer, the more it counts",
                                      callback=self.run)
        self.distance_box(self.run)

        self.many_box = self.tbox(self.controlArea, "More than three classes")
        self.focus_combo = gui.QtWidgets.QComboBox()
        self.focus_combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.focus_combo.activated.connect(self._focused)
        self.many_box.layout().addWidget(self.focus_combo)
        self.many_note = Note()
        self.many_box.layout().addWidget(self.many_note)

        box = self.tbox(self.controlArea, "Rows")
        self.legend = Note()
        box.layout().addWidget(self.legend)
        self.stop_box()
        gui.rubber(self.controlArea)
        self.send_box("auto_apply", self.commit)

        self.map_view = PointsPlot()
        self.map_view.setMinimumSize(360, 260)
        self.map_view.pointed.connect(self._pointed)
        self.map_view.picked.connect(self._picked)
        self.mainArea.layout().addWidget(self.map_view.framed(), 1)
        self.detail = Note()
        self.detail.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.detail.setMinimumHeight(self.fontMetrics().height() * 3 + 6)
        self.mainArea.layout().addWidget(self.detail)
        self.extra = []
        self.i18n_init("classspace")
        self._tell_controls()
        self.retranslate_dynamic()

    def _spin(self, row, attr, low, high, step=1):
        spin = QSpinBox(minimum=low, maximum=high, singleStep=step, value=getattr(self, attr),
                        keyboardTracking=False)

        def changed(value):
            setattr(self, attr, value)
            self.run()
        spin.valueChanged.connect(changed)
        row.layout().addWidget(spin)
        return spin

    def _tell_controls(self):
        self.own_row.setVisible(self.form == BLENDED)
        self.near_check.setVisible(self.form != GEOMETRIC)

    # -- entrada

    @Inputs.data
    def set_data(self, data):
        self.data = data
        self.selected = np.zeros(0 if data is None else len(data), bool)
        if data is not None and self.chosen and self.chosen[0] == mark(data):
            self.selected[self.chosen[1]] = True
        self.naming = None if data is None else naming(data)
        self.halt()
        self.forget_found()
        self.run()

    def run(self):
        self.halt()
        self.clear_notes()
        self._tell_controls()
        if self.data is None:
            self._show(None)
            return
        self.launch(_look, self.data, self.form, self.k, DISTANCE if self.by_distance else UNIFORM,
                    self.own_percent / 100, self.metric_key, self.scaling_key)

    def failed(self):
        self._show(None)

    def completed(self, r):
        # con pocas filas, una clase no puede llenar el vecindario de las suyas
        small = [c for c in r.present if (r.count[c] - 1) / self.k <= .7]
        if small:
            names = ", ".join("%s (%d)" % (r.var.values[c], r.count[c]) for c in small[:5])
            self.say_all(self.Warning.note, [LocalizedMessage(
                "Too few rows to fill a neighborhood of {}, so none of theirs can be safe: {}.",
                self.k, names)])
        self._show(r)

    def _show(self, r):
        self._set_found(r)
        self.commit.now()

    def forget_found(self):
        self._set_found(None)

    def _set_found(self, r):
        self.found = r
        self._fill_focus()
        self._place()
        self.retranslate_dynamic()

    # -- sitio de cada fila

    def _fill_focus(self):
        r, combo = self.found, self.focus_combo
        many = r is not None and len(r.present) > 3
        self.many_box.setVisible(many)
        if not many:
            return
        names = [r.var.values[c] for c in r.present]
        combo.clear()
        combo.addItem(tr("All of them, in a ring"), "")
        for n in names:
            combo.addItem(tr("{} against its rival and the rest").format(n), n)
        combo.setCurrentIndex(max(combo.findData(self.focus), 0))

    def _focused(self, i):
        self.focus = self.focus_combo.itemData(i)
        self._place()
        self.retranslate_dynamic()
        self.commit.deferred()

    def _place(self):
        r = self.found
        if r is None:
            self.layout_, self.xy = None, np.zeros((0, 2))
            return
        names = [r.var.values[c] for c in r.present]
        focus = names.index(self.focus) if len(names) > 3 and self.focus in names else None
        self.layout_ = m = Layout(r.p[:, r.present], focus)
        y = np.where(np.isfinite(r.study.y), r.study.y, 99)
        kind = np.where(np.isfinite(r.kind), r.kind, 9)
        # dentro de cada grupo, por clase y tipo, y si no por sus coordenadas: no por el orden
        keys = (y, kind) + tuple(r.study.x.T[:3])
        if m.kind == SEGMENT:
            second = np.where(np.isfinite(r.study.y), r.study.y == r.present[1], r.p[:, r.present[1]] > .5)
            self.xy, _ = stacks(m.xy[:, 0], second.astype(int), 2.2, *keys)
        else:
            self.xy = bloom(m.xy, .055 if m.kind == TRIANGLE else .11, *keys)

    # -- dibujo

    def _corner_names(self):
        r, m = self.found, self.layout_
        dark = is_dark(self)
        colors = class_colors(r.var, dark)
        out = []
        for i, members in enumerate(m.members):
            if len(members) == 1:
                c = r.present[members[0]]
                name = r.var.values[c]
                if m.kind not in (SEGMENT, TRIANGLE) and len(name) > 18:
                    name = name[:17] + "…"              # entero, al señalar una fila
                name = esc(name)
                if m.kind == SEGMENT and len(name) < 3:         # un 0 o un 1 no dice nada
                    name = "%s = %s" % (esc(r.var.name), name)
                if i == 1 and m.kind == TRIANGLE and len(r.present) > 3:
                    name += "<br><small>%s</small>" % tr("its closest rival")
                out.append((name, legible(colors[c], dark).name()))
            else:
                out.append((tr("the other {}").format(len(members)), GREY))
        return out

    def _style(self):
        r = self.found
        colors = class_colors(r.var, is_dark(self)) + [QColor(GREY)]
        some = self.selected.any()
        cls = np.where(np.isfinite(r.study.y), r.study.y, len(colors) - 1).astype(int)
        kind = np.where(np.isfinite(r.kind), r.kind, 4).astype(int)
        n = len(cls)
        shrink = 1. if n <= 1500 else .8 if n <= 6000 else .6
        ink = dark_ink(self)
        look = {}
        for key in set(zip(cls.tolist(), kind.tolist(), self.selected.tolist())):
            c, t, on = key
            fill = QColor(colors[c])
            fill.setAlpha(230 if on else 45 if some else 190)
            line = QColor(ink if on else legible(colors[c], is_dark(self)))
            line.setAlpha(255 if on else 60 if some else 230)
            empty = t == 4
            look[key] = (pg.mkBrush(None if empty else fill), pg.mkPen(line, width=1.6 if on else 1),
                         NEW_SHAPE if empty else SHAPES[t], (9 if empty else SIZES[t]) * shrink)
        rows = [look[k] for k in zip(cls.tolist(), kind.tolist(), self.selected.tolist())]
        brush, pen, symbol, size = zip(*rows)
        return dict(brush=list(brush), pen=list(pen), symbol=list(symbol), size=np.array(size))

    def _draw(self):
        v = self.map_view
        for item in self.extra:
            v.removeItem(item)
        self.extra = []
        v.on = -1
        r, m = self.found, self.layout_
        if r is None:
            v.set_points(np.zeros((0, 2)))
            return
        ink = dark_ink(self, 120)
        solid, dashed = pg.mkPen(ink, width=1.3), pg.mkPen(ink, width=1, style=Qt.PenStyle.DashLine)
        v.setAspectLocked(m.kind != SEGMENT)
        names = self._corner_names()
        if m.kind == SEGMENT:
            v.home = (-.08, 1.08), (-1.12, 1.12)
            self._line([[0, 0], [1, 0]], solid)
            self._line([[.5, -1], [.5, 1]], dashed)
            for i, (name, color) in enumerate(names):
                self._put(label("<b style='color:%s'>%s</b>" % (color, name), (i, -1.02 if not i else 1.02),
                                (i, 1 if i else 0)))
            for x in (0, .25, .5, .75, 1):
                self._put(label("<small style='color:%s'>%s</small>" % (GREY, percent(x)), (x, 0), (.5, 0)))
        else:
            lo, hi = m.corners.min(axis=0), m.corners.max(axis=0)
            gap = (hi - lo).max() * .12
            ring = m.kind != TRIANGLE
            wide = gap * (2.6 if ring else 1)
            high = gap * (1.6 if len(names) > 10 else 1.15)
            v.home = (lo[0] - wide, hi[0] + wide), (lo[1] - high, hi[1] + high)
            self._line(np.vstack((m.corners, m.corners[:1])), solid)
            middle = m.corners.mean(axis=0)
            if m.kind == TRIANGLE:              # quién gana en cada zona
                for a in range(3):
                    self._line([middle, (m.corners[a] + m.corners[(a + 1) % 3]) / 2], dashed)
            for i, ((name, color), at) in enumerate(zip(names, m.corners)):
                if ring:                        # hacia fuera; arriba y abajo, en dos alturas si son muchas
                    out = (at - middle) / np.hypot(*(at - middle))
                    far = gap * (.95 if len(names) > 10 and i % 2 and abs(out[1]) > .75 else .4)
                    self._put(label("<b style='color:%s'>%s</b>" % (color, name), at + far * out,
                                    ((1 - out[0]) / 2, (1 + out[1]) / 2)))
                    continue
                # por fuera del grupo de su vértice, y siempre dentro del dibujo
                up = at[1] >= middle[1] - 1e-6
                side = 0 if at[0] < lo[0] + gap else 1 if at[0] > hi[0] - gap else .5
                x = at[0] if side == .5 else lo[0] - gap * .95 if side == 0 else hi[0] + gap * .95
                self._put(label("<div style='text-align:%s;color:%s'><b>%s</b></div>"
                                % (("left", "center", "right")[int(2 * side)], color, name),
                                (x, at[1] + gap * (.5 if up else -.5)), (side, 1 if up else 0)))
        self.ring = pg.ScatterPlotItem(size=16, brush=None, pen=pg.mkPen(dark_ink(self), width=1.8))
        self.wires = pg.PlotCurveItem(pen=pg.mkPen(dark_ink(self, 110), width=1), connect="pairs")
        self.ring.setZValue(20)
        self.wires.setZValue(9)
        self._put(self.ring)
        self._put(self.wires)
        v.set_points(self.xy, **self._style())
        v.go_home()

    def _put(self, item):
        self.map_view.addItem(item, ignoreBounds=True)
        self.extra.append(item)

    def _line(self, xy, pen):
        xy = np.asarray(xy, float)
        self._put(pg.PlotCurveItem(xy[:, 0], xy[:, 1], pen=pen))

    # -- señalar y elegir

    def _pointed(self, i):
        r = self.found
        if r is None:
            return
        if i < 0:
            self.ring.setData([], [])
            self.wires.setData([], [])
            self._tell_detail()
            return
        rows, _, vote = r.study.hood(i, self.k, DISTANCE if self.by_distance else UNIFORM)
        lines = spokes(self.xy[i], self.xy[rows])
        self.wires.setData(lines[:, 0], lines[:, 1], connect="pairs")
        self.ring.setData(self.xy[i:i + 1, 0], self.xy[i:i + 1, 1])
        self._tell_detail(i, len(rows))

    def _picked(self, hit, keys):
        if self.found is None:
            return
        self.select(choose(self.selected, hit, keys))

    def select(self, selected):
        self.selected = selected
        rows = np.flatnonzero(selected)
        self.chosen = [mark(self.data), rows.tolist()] if len(rows) else None
        self.map_view.set_points(self.xy, **self._style())
        self._tell_detail()
        self.commit.deferred()

    # -- textos

    def retranslate_dynamic(self):
        r = self.found
        if r is not None and len(r.present) > 3:
            combo = self.focus_combo
            combo.setItemText(0, tr("All of them, in a ring"))
            for i in range(1, combo.count()):
                combo.setItemText(i, tr("{} against its rival and the rest").format(combo.itemData(i)))
        self._draw()
        self._tell_legend()
        self._tell_detail()
        self.map_view.set_heading("" if r is None else self._heading())

    def _heading(self):
        r = self.found
        kinds = {NEIGHBORS: say("Each row, by the classes of its {} neighbors", num(self.k, 0)),
                 BLENDED: say("Each row, by its class and those of its {} neighbors", num(self.k, 0)),
                 GEOMETRIC: tr("Each row, by how near the closest row of each class is")}
        return kinds[self.form] if r is not None else ""

    def _tell_legend(self):
        r = self.found
        if r is None:
            self.legend.setText(tr("No data."))
            return
        names = [tr(t) for t in TYPES]
        said = (tr("nearly all of their neighbors are of their class"),
                tr("their neighbors are divided"), tr("only a few are of their class"),
                tr("none or almost none is"))
        n = np.bincount(r.kind[np.isfinite(r.kind)].astype(int), minlength=4)
        lines = ["%s <b>%s</b>: %s, %s" % (SIGNS[i], names[i], num(n[i], 0), said[i]) for i in range(4)]
        new = int((~np.isfinite(r.study.y)).sum())
        if new:
            lines.append("%s %s: %s" % (NEW_SIGN, tr("without a class"), num(new, 0)))
        self.legend.setText("<br>".join(lines))
        if len(r.present) > 3:
            seen = percent(self.layout_.kept)
            self.many_note.setText(
                (tr("More than three classes do not fit in a plane. This drawing keeps {} of the "
                    "differences between rows: two that look together may not be. Point at them to see "
                    "their profile.") if self.layout_.kind != TRIANGLE else
                 tr("The share of each corner is exact, but the classes put together cannot be told "
                    "apart. It keeps {} of the differences between rows.")).format(seen))

    def summary_text(self):
        """Lo que dice el mapa entero, con su referencia."""
        r = self.found
        lift = (r.mean - r.chance) / max(1 - r.chance, 1e-9)
        out = tr("On average, rows give <b>{}</b> to their own class. With the classes shuffled it would "
                 "be {}.").format(percent(r.mean), percent(r.chance))
        if lift < .05:
            out += " <b>%s</b>" % tr("There is hardly any difference: these variables do not tell the "
                                     "classes apart.")
        order = sorted(r.present, key=lambda c: -r.each[c])
        colors = class_colors(r.var, is_dark(self))
        shown = order if len(order) <= 8 else order[:4] + order[-3:]
        parts = ["%s %s: %s" % (dot(colors[c]), esc(r.var.values[c]), percent(r.each[c])) for c in shown]
        if len(order) > 8:
            parts.insert(4, "…")
        return out + "<br>" + " &nbsp; ".join(parts)

    def _tell_detail(self, i=-1, near=0):
        r = self.found
        if r is None:
            self.detail.setText("" if self.data is not None else tr(
                "Connect data with a categorical target to see its map."))
            return
        if i < 0:
            out = self.summary_text()
            n = int(self.selected.sum())
            out += "<br>" + (say("{} rows selected. Click on an empty place to select none.", num(n, 0))
                             if n else tr("Point at a row to see its neighbors. Click or drag to select."))
            self.detail.setText(out)
            return
        y = r.study.y[i]
        colors = class_colors(r.var, is_dark(self))
        who = "<b>%s</b>" % esc(row_name(self.data, i, self.naming))
        if np.isfinite(y):
            who += " &nbsp; %s %s &nbsp; %s %s" % (
                dot(colors[int(y)]), esc(r.var.values[int(y)]), SIGNS[int(r.kind[i])],
                tr(TYPES[int(r.kind[i])]))
        else:
            who += " &nbsp; %s %s" % (NEW_SIGN, tr("without a class"))
        out = [who, tr("Its place:") + " " + spread_text(r.p[i], r.var.values, 6)]
        out.append(say("The lines go to its {} neighbors.", num(near, 0)))
        self.detail.setText("<br>".join(out))

    # -- salidas

    @gui.deferred
    def commit(self):
        r = self.found
        if r is None:
            self.Outputs.selected.send(None)
            self.Outputs.annotated.send(None)
            return
        out = add_metas(r.table, profile_columns(r.var, r.p, r.study.y, r.kind, r.margin, self.layout_.xy))
        rows = np.flatnonzero(self.selected)
        self.Outputs.selected.send(out[rows] if len(rows) else None)
        self.Outputs.annotated.send(create_annotated_table(out, rows))

    def send_report(self):
        if self.found is None:
            return
        self.report_items([(tr("Each row sits according to"), tr(dict(FORM_NAMES)[self.form])),
                           (tr("Neighbors"), num(self.k, 0)), (tr("Distance"), self.distance_text())])
        self.report_plot("", self.map_view.plotItem)
        self.report_raw("<p>%s</p><p>%s</p>" % (self.legend.text(), self.summary_text()))

    def sizeHint(self):
        return QSize(980, 720)


def _chosen(v):
    """``[huella, filas]``, o nada."""
    if v is None:
        return None
    (n, crc), rows = v
    rows = [int(i) for i in rows]
    if not all(0 <= i < n for i in rows):
        raise ValueError(v)
    return [[int(n), int(crc)], rows]


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWClassSpace).run(Table("iris"))
