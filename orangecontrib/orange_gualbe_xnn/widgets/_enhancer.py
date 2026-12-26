# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Lo común de los widgets que reciben un modelo y devuelven otro que se apoya en él."""
from AnyQt.QtWidgets import QComboBox, QSizePolicy, QSpinBox

from Orange.base import Learner, Model
from Orange.data import Table
from Orange.widgets.settings import Setting
from Orange.widgets.widget import Input, Output

from ..core.cancel import Cancelled
from ..core.compare import CLASS_MEASURES, NUMBER_MEASURES, compare
from ..i18n import LocalizedError, LocalizedMessage, tr
from ._base import SCALING_NAMES, XnnWidget, feed
from ._common import Entry, esc, mix, one_of, text
from ._strips import MEASURE_NAMES, VersusBox, said

#: Filas con las que se comparan los modelos, como mucho
MOST_COMPARED = 4000
ALONE = "alone"


class Findings:
    """Lo que enseña la ventana."""


def why(error):
    """Un error de un modelo ajeno, corto y en el idioma de la ventana si es nuestro."""
    said_ = error.text() if isinstance(error, LocalizedError) else str(error) or type(error).__name__
    said_ = " ".join(said_.split()).rstrip(".")
    return said_ if len(said_) <= 200 else said_[:199] + "…"


def _work(look, base, mine, variants, data, state):
    """Primero lo que se ve enseguida (los grupos), luego el modelo y al final la comparación."""
    progress, stop = feed(state)
    r = Findings()
    r.data, r.base = data, base
    r.look = look(data, stop, lambda v: progress(.1 * v)) if look is not None else None
    r.model = r.failure = r.versus = r.trouble = None
    if base is None:
        return r
    if look is not None:
        state.set_partial_result(r)
    if stop():
        raise Cancelled()
    try:
        r.model = mine(data)
        r.model.name = mine.name
    except Cancelled:
        raise
    except Exception as ex:  # pylint: disable=broad-except
        r.failure = ex
    progress(.2)
    if stop():
        raise Cancelled()
    try:
        r.versus = compare(data, variants, should_stop=stop, progress=lambda v: progress(.2 + .8 * v),
                           most=MOST_COMPARED)
    except LocalizedError as ex:
        r.trouble = ex
    return r


class EnhancerWidget(XnnWidget, openclass=True):
    """Las subclases definen ``enhanced()`` (el Learner), ``variants()`` (qué se compara) y, si
    enseñan algo de los datos, ``looker()`` y ``show_look(r)``."""

    class Inputs:
        data = Input("Data", Table, default=True)
        learner = Input("Learner", Learner)

    class Outputs:
        learner = Output("Learner", Learner, dynamic=False)
        model = Output("Model", Model, dynamic=False)

    given_name = Setting("", schema_only=True)
    class_measure = Setting("auc")
    number_measure = Setting("rmse")

    ENHANCER_RULES = dict(given_name=text, class_measure=one_of(m for m, _ in CLASS_MEASURES),
                          number_measure=one_of(m for m, _ in NUMBER_MEASURES))
    #: lo que se añade al nombre del modelo, y lo que se dice antes de tener uno
    SUFFIX = ""
    want_main_area = True

    def _begin(self):
        self.data = self.base = self.found = None
        box = self.tbox(self.controlArea, "Name in other widgets")
        self.name_edit = Entry(self.given_name)
        self.name_edit.editingFinished.connect(self._name_changed)
        box.layout().addWidget(self.name_edit)
        self.measure_combo = QComboBox()
        self.measure_combo.activated.connect(self._measured)
        self.versus_box = VersusBox(self.measure_combo)

    def spin_row(self, box, title, attr, low, high, step=1, call=None):
        row = self.trow(box, title)
        spin = QSpinBox(minimum=low, maximum=high, singleStep=step, value=getattr(self, attr),
                        keyboardTracking=False)

        def changed(value):
            setattr(self, attr, value)
            (call or self.run)()
        spin.valueChanged.connect(changed)
        row.layout().addWidget(spin)
        return row, spin

    def scaling_row(self, box):
        combo = self.tchoice("scaling_key", tuple(SCALING_NAMES.items()), self.run)
        combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.trow(box, "Scale by").layout().addWidget(combo, 1)

    # -- entradas

    @Inputs.data
    def set_data(self, data):
        self.data = data
        self.halt()
        self.forget_found()

    @Inputs.learner
    def set_learner(self, learner):
        self.base = learner
        self.halt()
        self.forget_found()

    def handleNewSignals(self):
        self._soon.stop()
        self.run()

    def _name_changed(self):
        name = self.name_edit.text().strip()
        if name != self.given_name:
            self.given_name = name
            self.renamed()

    def renamed(self):
        self.send_learner()
        if self.found is not None and self.found.model is not None:
            self.found.model.name = self.full_name()
            self.Outputs.model.send(self.found.model)

    def full_name(self):
        return self.given_name or (self.base.name + self.SUFFIX if self.base is not None else "")

    # -- lo que definen las subclases

    def enhanced(self):
        raise NotImplementedError

    def variants(self):
        """Pares (clave, Learner) que se comparan; la primera es el modelo solo."""
        return [(ALONE, self.base), ("mine", self.enhanced())]

    def lines(self):
        """Pares (clave, nombre) de los renglones."""
        raise NotImplementedError

    def mine(self):
        return "mine"

    def looker(self):
        return None

    def show_look(self, r):
        pass

    def notes(self, r):
        return []

    def unfit(self):
        """Por qué lo elegido no vale para estos datos, o nada."""
        return ""

    # -- cálculo

    def send_learner(self):
        out = None
        if self.base is not None:
            out = self.enhanced()
            out.name = self.full_name()
        self.Outputs.learner.send(out)
        return out

    def run(self):
        self.halt()
        self.clear_notes()
        self.tell_controls()
        self.name_edit.setPlaceholderText(self.base.name + self.SUFFIX if self.base is not None else "")
        learner = self.send_learner()
        if self.data is None or self.base is None and self.looker() is None:
            self._show(None)
            return
        if self.data.domain.class_var is None:
            self._show(None)
            self.say(self.Error.failure, "The data need one target variable.")
            return
        self.launch(_work, self.looker(), self.base, learner, self.variants() if self.base is not None else [],
                    self.data)

    def tell_controls(self):
        pass

    def on_partial_result(self, r):
        """Lo que ya se puede enseñar mientras se comparan los modelos."""
        self.found = r
        self.show_look(r)
        self.retranslate_dynamic()

    def failed(self):
        self._show(None)

    def stopped(self):
        """Lo que ya se ve, se queda."""
        kept = self.found
        super().stopped()
        if kept is not None:
            self._show(kept)

    def completed(self, r):
        notes, bad = list(self.notes(r)), r.versus.errors if r.versus is not None else {}
        trouble = r.failure if r.failure is not None else bad.get(ALONE)
        if self.unfit() and ALONE not in bad:
            # lo demás ya comparado se queda a la vista
            self.say(self.Error.failure, self.unfit())
            self._show(r)
            return
        if trouble is not None:
            # si falla el modelo solo, los demás avisos sobran
            self.say(self.Error.failure, "This Learner cannot work with these data: {}.", why(trouble))
            self._show(r)
            return
        if bad:
            names = dict(self.lines())
            notes += [LocalizedMessage("{} failed: {}.", names.get(k, k), why(e)) for k, e in bad.items()]
        if r.trouble is not None:
            notes.append(r.trouble.message)
        if r.versus is not None and r.versus.sampled:
            notes.append(LocalizedMessage("The models are compared with a sample of {} rows.",
                                          len(r.versus.y)))
        if notes:
            self.say_all(self.Warning.note if bad or r.trouble is not None else self.Information.note, notes)
        self._show(r)

    def _show(self, r):
        self.found = r
        self.show_look(r)
        self.retranslate_dynamic()
        self.Outputs.model.send(None if r is None else r.model)
        self.send_look(r)

    def send_look(self, r):
        pass

    def forget_found(self):
        self.found = None
        self.show_look(None)
        self.retranslate_dynamic()

    # -- lo que se ve

    def _numeric(self):
        var = None if self.data is None else self.data.domain.class_var
        return var is not None and var.is_continuous

    def _measured(self, i):
        setattr(self, "number_measure" if self._numeric() else "class_measure", self.measure_combo.itemData(i))
        self.show_versus()

    def retranslate_dynamic(self):
        names = NUMBER_MEASURES if self._numeric() else CLASS_MEASURES
        self.measure_combo.clear()
        for m, _ in names:
            self.measure_combo.addItem(tr(MEASURE_NAMES[m]), m)
        self.measure_combo.setCurrentIndex(self.measure_combo.findData(
            self.number_measure if self._numeric() else self.class_measure))
        self.show_versus()

    def at(self):
        return max(self.measure_combo.currentIndex(), 0)

    def show_versus(self):
        r, box = self.found, self.versus_box
        v = None if r is None else r.versus
        box.strips.show_versus(v, self.lines(), self.at(), ALONE, self.mine())
        shown = v is not None and self.worth_comparing()
        box.strips.setVisible(shown)
        self.measure_combo.setVisible(shown)
        box.title.setText("<b>%s</b>" % tr("Does it help this model?") if v is not None else "")
        box.text.setText("<br>".join(self.verdict_lines()))

    def worth_comparing(self):
        """Falso si lo que sale es el mismo modelo."""
        return True

    def waiting_text(self):
        """Qué falta para comparar."""
        if self.base is None:
            return tr("Connect a Learner, such as Tree or Logistic Regression.")
        if self.data is None:
            return tr("The Learner is already available. Connect data to see whether it helps.")
        return ""

    def verdict_lines(self):
        r = self.found
        v = None if r is None else r.versus
        if v is None:
            return [self.waiting_text()] if self.task is None or self.base is None or self.data is None \
                else [tr("Comparing the models…")]
        names, mine = dict(self.lines()), self.mine()
        out = []
        if mine in v.scores and mine not in v.errors and ALONE not in v.errors:
            j = self.at()
            m = v.measures[j][0]
            gain, noise = v.difference(mine, ALONE, j)
            way = v.verdict(mine, ALONE, j)
            out.append("<b>%s</b> %s" % (
                tr({1: "Yes, it helps.", -1: "No, it makes it worse.",
                    0: "There is no clear difference."}[way]),
                tr("{}: {} against {} alone (difference {}, give or take {}).").format(
                    tr(MEASURE_NAMES[m]), said(m, v.mean(mine, j)), said(m, v.mean(ALONE, j)),
                    self._signed(m, gain, v.measures[j][1]), said(m, noise))))
            best = max((k for k, _ in self.lines() if k not in v.errors),
                       key=lambda k: v.mean(k, j) * (1 if v.measures[j][1] else -1))
            if best not in (mine, ALONE) and v.verdict(best, mine, j) > 0:
                out.append(tr("With this measure, «{}» does better.").format(esc(names[best])))
            if v.verdict(mine, None, j) <= 0:
                out.append("<b>%s</b>" % tr("But it does not improve on always giving the same answer."))
        out.append("<small>%s</small>" % self.versus_box.legend())
        return out

    @staticmethod
    def _signed(m, gain, high):
        value = gain if high else -gain
        return ("+" if value > 0 else "") + ("−" if value < 0 else "") + said(m, abs(value))

    def report_versus(self):
        v = self.found.versus
        if v is None:
            return
        head = "".join("<th>%s</th>" % esc(t) for t in [""] + [tr(MEASURE_NAMES[m]) for m, _ in v.measures])
        rows = [(k, n) for k, n in self.lines() if k not in v.errors] + [(None, tr("always the same answer"))]
        body = "".join("<tr><td>%s</td>%s</tr>" % (esc(n), "".join(
            "<td>%s</td>" % said(m, v.mean(k, j)) for j, (m, _) in enumerate(v.measures))) for k, n in rows)
        self.report_raw("<table>%s%s</table><p>%s</p>" % (
            "<tr>%s</tr>" % head, body, "<br>".join(self.verdict_lines())))


def shades(color, n):
    """``n`` tonos de un color, del suyo a uno claro u oscuro."""
    if n < 2:
        return [mix(color, "#808080", 1)]
    return [mix(color, "#ffffff" if i % 2 else "#000000", 1 - .5 * ((i + 1) // 2) / (n // 2 + 1)) if i else
            mix(color, "#808080", 1) for i in range(n)]


__all__ = ["ALONE", "EnhancerWidget", "Findings", "shades", "why"]
