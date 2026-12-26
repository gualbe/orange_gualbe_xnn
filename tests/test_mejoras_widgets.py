# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Las ventanas de los seis widgets que mejoran otros modelos: con datos normales, con los raros, con
modelos que fallan y al usarlas."""
from _util import check, fin, grupos, parecido, tabla
from _qt import abre, cierra, espera, eventos, mensajes

import pickle

import numpy as np
from Orange.base import Learner, Model
from Orange.classification import LogisticRegressionLearner, NaiveBayesLearner, TreeLearner
from Orange.data import Domain, Table
from Orange.evaluation import CrossValidation, Results
from Orange.modelling import TreeLearner as AnyTree

from orangecontrib.orange_gualbe_xnn import i18n
from orangecontrib.orange_gualbe_xnn.widgets._enhancer import ALONE
from orangecontrib.orange_gualbe_xnn.widgets.owclasssplitter import OWClassSplitter
from orangecontrib.orange_gualbe_xnn.widgets.owenhancedlearner import OWEnhancedLearner
from orangecontrib.orange_gualbe_xnn.widgets.owneighborhoodfeatures import OWNeighborhoodFeatures
from orangecontrib.orange_gualbe_xnn.widgets.owneighborhoodsubset import OWNeighborhoodSubset
from orangecontrib.orange_gualbe_xnn.widgets.owsubproblemlearner import OWSubproblemLearner
from orangecontrib.orange_gualbe_xnn.widgets.owsupportconfidence import OWSupportConfidence

APRENDEN = [OWEnhancedLearner, OWClassSplitter, OWSubproblemLearner]
SOLOS = [OWNeighborhoodFeatures, OWNeighborhoodSubset]
iris, heart, housing = Table("iris"), Table("heart_disease"), Table("housing")


class Falla(Learner):
    name = "falla"

    def fit_storage(self, data):
        raise ValueError("no sé hacerlo")


class Calla(Learner):
    """Contesta clases, pero no da probabilidades."""
    name = "calla"

    def fit_storage(self, data):
        return CallaModel(data.domain)


class CallaModel(Model):
    def predict_storage(self, data):
        return np.zeros(len(data))


class Rompe(Learner):
    name = "rompe"

    def fit_storage(self, data):
        return RompeModel(data.domain)


class RompeModel(Model):
    def predict_storage(self, data):
        raise RuntimeError("se rompe")


def pon(w, data, learner=None):
    if learner is not None:
        w.set_learner(learner)
    w.set_data(data)
    if hasattr(w, "handleNewSignals"):
        w.handleNewSignals()
    return espera(w)


# - datos raros: cada widget calcula o dice qué falta, sin romperse -
x, y = grupos(60, 3, 3)
hueca, con_huecos = x.copy(), x.copy()
hueca[:, 1] = np.nan
con_huecos[::4, 0] = np.nan
# qué calcula cada uno: columnas, subconjunto, mejorado, trozos y grupos
RAROS = {
    "24 clases": (tabla(*grupos(240, 4, 24), ["c%d" % i for i in range(24)]), "11111"),
    "sin clase": (tabla(x), "10000"),
    "clase numérica": (tabla(x, x[:, 0]), "11101"),
    "una fila": (tabla(x[:1], y[:1], list("abc")), "00000"),
    "sin filas": (tabla(x, y, list("abc"))[:0], "00000"),
    "una columna vacía": (tabla(hueca, y, list("abc")), "11111"),
    "todas vacías": (tabla(np.full((60, 2), np.nan), y, list("abc")), "00000"),
    "huecos": (tabla(con_huecos, y, list("abc")), "11111"),
    "filas sin clase": (tabla(x, np.where(np.arange(60) % 5 == 0, np.nan, y), list("abc")), "11111"),
    "todas iguales": (tabla(np.ones((30, 2)), y[:30], list("abc")), "00000"),
    "una clase con una fila": (tabla(x, np.r_[2, y[1:] % 2], list("abc")), "11111"),
    "valores enormes": (tabla(x * 1e200, y, list("abc")), "11111"),
    "sin variables": (tabla(x, y, list("abc")).transform(Domain([], iris.domain.class_var)), "00000")}
for nombre, (t, calcula) in RAROS.items():
    for cls, si in zip(SOLOS + APRENDEN, calcula):
        w, out = abre(cls)
        w.show()
        bien = pon(w, t, (AnyTree() if t.domain.has_continuous_class else TreeLearner()) if cls in APRENDEN else None)
        eventos()
        hecho = w.found is not None and getattr(w.found, "failure", None) is None
        check(bien and hecho == (si == "1") and hecho != bool(w.Error.active), "%s con %s: %s" % (
            cls.name, nombre, "calcula" if hecho else mensajes(w)))
        w.send_report()
        cierra(w)

# - modelos que fallan o no dan probabilidades -
for cls in APRENDEN:
    for falla, que in ((Falla(), "no sé hacerlo"), (Rompe(), "se rompe")):
        w, out = abre(cls)
        w.show()
        pon(w, iris, falla)
        check(any(que in m for m in mensajes(w)) and w.Error.active, "%s dice que el modelo falla: %s" % (
            cls.name, mensajes(w)))
        pon(w, iris, NaiveBayesLearner())
        check(not w.Error.active and w.found.versus is not None and out["model"] is not None,
              "%s: y con otro sigue" % cls.name)
        cierra(w)
    w, out = abre(cls)
    pon(w, iris, Calla())
    check(not w.Error.active and np.isfinite(w.found.versus.mean(ALONE, 0)), "%s: un modelo sin probabilidades" % cls.name)
    cierra(w)
    # sin datos, el Learner ya sale, con su nombre
    w, out = abre(cls)
    w.set_learner(NaiveBayesLearner())
    w.handleNewSignals()
    check(out["learner"].name == NaiveBayesLearner().name + cls.SUFFIX and w.versus_box.text.text() != "",
          "%s: sin datos, el Learner ya está" % cls.name)
    w.name_edit.setText("mío")
    w._name_changed()
    check(out["learner"].name == "mío", "%s: con el nombre que se le dé" % cls.name)
    pon(w, iris)
    check(out["model"].name == "mío" and (np.asarray(out["model"](iris)) == iris.Y).mean() > .8
          and out["model"].domain.class_var is iris.domain.class_var, "%s: el modelo contesta" % cls.name)
    igual = pickle.loads(pickle.dumps(out["model"]))
    parecido(igual(iris, 1), out["model"](iris, 1), "%s: y se guarda" % cls.name, 1e-9)
    # tabla nueva durante el cálculo: lo de antes desaparece y sale lo de la nueva
    w.set_data(heart)
    w.handleNewSignals()
    check(w.found is None and w.versus_box.strips.versus is None, "%s: al cambiar de tabla no queda lo viejo" % cls.name)
    w.set_data(iris)
    w.handleNewSignals()
    espera(w)
    check(w.found.data is iris and w.found.versus.n == 10, "%s: acaba con la última" % cls.name)
    # quitar el modelo durante el cálculo
    w.run()
    w.set_learner(None)
    w.handleNewSignals()
    espera(w)
    check(out["learner"] is None and out["model"] is None, "%s: sin modelo no sale nada" % cls.name)
    cierra(w)
    # Parar
    w, out = abre(cls)
    w.set_learner(TreeLearner())
    w.set_data(heart)
    w.handleNewSignals()
    w.stop_button.click()
    check(w.task is None and w.Information.active and out["learner"] is not None,
          "%s: se para y el Learner sigue disponible" % cls.name)
    w.run()
    check(espera(w) and w.found.versus is not None, "%s: y se vuelve a calcular" % cls.name)
    cierra(w)

# - Neighborhood Features -
w, out = abre(OWNeighborhoodFeatures)
check(espera(w) and out["preprocessor"] is not None, "el Preprocessor sale sin datos")
pon(w, heart)
d = out["data"]
nuevas = [a.name for a in d.domain.attributes[13:]]
check(nuevas == ["XNN p(0)", "XNN p(1)", "XNN near(0)", "XNN near(1)", "XNN Reach"] and d.domain.metas == (),
      "cinco columnas nuevas y nada en las metas")
w.with_own = True
w.run()
espera(w)
d = out["data"]
check([m.name for m in d.domain.metas] == ["XNN Own Share", "XNN Row Type"]
      and "XNN Own Share" not in [a.name for a in d.domain.attributes], "lo que mira su clase, solo en las metas")
p = w.found.near(heart, alone=True)[:, :2]
parecido(d.get_column("XNN Own Share"), p[np.arange(303), heart.Y.astype(int)], "y es la parte de su clase, con todas las demás", 1e-9)
otra = heart.copy()
with otra.unlocked():
    otra.Y[7] = 1 - otra.Y[7]
pon(w, otra)
parecido(w.found.data.get_column("XNN Own Share")[7], 1 - d.get_column("XNN Own Share")[7], "al cambiarle la clase, su parte es la otra")
w.set_reference(heart[:200])
pon(w, heart[200:])
una = out["data"].X[:, 13:].copy()
w.set_data(heart[200:210])
w.handleNewSignals()
espera(w)
parecido(out["data"].X[:, 13:], una[:10], "con Reference Data, cada fila solo depende de la referencia", 1e-9)
for attr in ("use_shares", "use_nearest", "use_reach"):
    setattr(w, attr, False)
w._changed()
check(w.use_shares and espera(w) and len(w.found.new) == 2, "sin marcar ninguna se queda la de los votos")
w.list.pointed.emit(3)
check(w.chosen_name == w.found.data.domain.attributes[w.order[3]].name, "se dibuja la que se pulsa")
cierra(w)
w, out = abre(OWNeighborhoodFeatures)
pon(w, housing)
check([a.name for a in out["data"].domain.attributes[13:]] == ["XNN Mean", "XNN Spread", "XNN Reach"],
      "con objetivo numérico: media, dispersión y alcance")
w.use_shares = w.use_reach = False
w.use_nearest = True
w.run()
check(espera(w) and any("categorical target" in m for m in mensajes(w)) and "zero" not in str(mensajes(w)),
      "solo lo cerca de cada clase, sin clases: %s" % mensajes(w))
cierra(w)
# una columna entera vacía, elegirla con cualquier colocación; y datos a otra escala que la referencia
hueca3 = tabla(hueca, y, list("abc"))
w, out = abre(OWNeighborhoodFeatures)
w.show()
pon(w, hueca3)
for fila in range(len(w.order)):
    w.list.pointed.emit(fila)
    eventos()
check(not mensajes(w), "se puede elegir la columna vacía")
lejos = tabla(x * 1e150, y, list("abc"))
w.set_reference(tabla(x, y, list("abc")))
pon(w, lejos)
for fila in range(len(w.order)):
    w.list.pointed.emit(fila)
    eventos()
check(np.isfinite(out["data"].X).all(), "datos enormes contra una referencia normal: sin infinitos")
cierra(w)

# - Enhanced Learner -
w, out = abre(OWEnhancedLearner)
w.show()
pon(w, heart, TreeLearner())
check([k for k, _ in w.lines()] == ["alone", "labels", "columns", "weights"] and len(w.found.versus.scores) == 5,
      "compara las tres formas y contestar siempre lo mismo")
antes = w.found.versus
w.versus_box.strips.picked.emit("columns")
espera(w)
check(w.way == "columns" and w.found.versus is antes and out["learner"].way == "columns" and out["model"] is not None
      and not w.Error.active, "pulsar otra forma cambia el modelo sin volver a comparar")
w.measure_combo.setCurrentIndex(0)
w._measured(0)
check(w.class_measure == "accuracy" and "%" in w.versus_box.text.text(), "se elige la medida")
pon(w, housing, AnyTree())
check([k for k, _ in w.lines()] == ["alone", "labels", "columns"] and w.found.versus.measures[0][0] == "rmse",
      "con objetivo numérico no hay pesos y se mide el error")
cierra(w)
for como in ("guardado", "pulsado antes", "al cambiar de tabla"):
    w, out = abre(OWEnhancedLearner, {"way": "weights"} if como == "guardado" else {})
    w.show()
    if como != "guardado":
        pon(w, heart, AnyTree())
        w.versus_box.strips.picked.emit("weights")
        espera(w)
        check(not w.Error.active and out["model"] is not None, "pesos con clases: bien")
    pon(w, housing, AnyTree())
    check(any("Weights need a categorical target" in m for m in mensajes(w)) and out["model"] is None,
          "pesos (%s) con objetivo numérico: %s" % (como, mensajes(w)))
    check(set(w.found.versus.scores) >= {"alone", "labels", "columns"}, "   y lo demás se compara")
    w.versus_box.strips.picked.emit("columns")
    espera(w)
    check(not w.Error.active and out["model"] is not None, "   y con otra forma sigue")
    cierra(w)

# - Class Splitter -
rng = np.random.default_rng(1)
sitios = [(0, 0), (6, 0), (0, 6), (6, 6)]
cruz = tabla(np.vstack([rng.normal(size=(50, 2)) * .6 + s for s in sitios]), np.repeat([0, 1, 1, 0], 50), ["a", "b"])
w, out = abre(OWClassSplitter)
w.show()
pon(w, cruz, LogisticRegressionLearner())
s = w.found.look.split
check(s.names == ["a (1)", "a (2)", "b (1)", "b (2)"] and w.found.versus.verdict("mine", "alone", 0) == 1,
      "cuatro nubes en cruz: parte las dos clases y la recta las aprende")
check(w.versus_box.text.text().startswith("<b>Yes"), "y lo dice")
d = out["data"]
check(d.domain.class_var.name != cruz.domain.class_var.name or len(d.domain.class_var.values) == 4, "Data lleva las zonas")
w._picked_row(np.array([0]), None)
check(w.focus == s.part[0], "pulsar una fila destaca su zona")
w._picked_row(np.zeros(0, int), None)
check(w.focus == -1, "y un hueco, todas")
pon(w, heart)
check(not w.found.look.split.split and "same" in w.versus_box.text.text() and w.versus_box.strips.isHidden(),
      "si no parte nada, dice que es el mismo modelo")
cierra(w)

# - Subproblem Learner -
w, out = abre(OWSubproblemLearner)
w.show()
pon(w, heart, TreeLearner())
d = out["data"]
g = np.c_[[d.get_column("XNN Group %d" % i) for i in (1, 2, 3)]].T
parecido(g.sum(1), np.ones(303), "las partes de cada fila suman 1", 1e-9)
w.resize(1000, 640)
eventos()
tabla_ = w.groups_table
check(all(tabla_.rowHeight(i) >= tabla_.sizeHintForRow(i) for i in range(3)) and
      sum(tabla_.columnWidth(j) for j in range(tabla_.model().columnCount())) <= tabla_.viewport().width(),
      "a 1000×640 la tabla cabe, con los textos en varias líneas")
check((d.get_column("XNN Group") == g.argmax(1)).all() and d.domain.attributes == heart.domain.attributes,
      "el grupo va a las metas")
a = [w._hits(w.found, "alone", i) for i in range(3)]
v = w.found.versus
parecido(np.dot(a, w.found.look.rows) / 303, (v.answers["alone"][0] == v.y).mean(), "el acierto por grupos casa con el total", 1e-9)
w.source = "profile"
w.run()
espera(w)
check(w.found.look.gate.near is not None and w.k_row.isVisibleTo(w), "por vecindarios")
cierra(w)

# - Neighborhood Subset -
w, out = abre(OWNeighborhoodSubset)
w.show()
pon(w, heart)
n = w.kept()
check(1 <= n < 13 and len(out["data"].domain.attributes) == n and len(out["ranking"]) == 13
      and out["preprocessor"](heart).domain.attributes == out["data"].domain.attributes,
      "se queda con %d de 13; el Preprocessor, con las mismas" % n)
w.choose(3)
check(w.size_mode == "given" and w.wanted == 3 and len(out["data"].domain.attributes) == 3
      and len(out["preprocessor"](heart).domain.attributes) == 3, "se eligen tres en la curva")
azar = heart.copy()
with azar.unlocked():
    azar.Y[:] = np.random.default_rng(0).permutation(azar.Y)
w.size_buttons["auto"].setChecked(True)
pon(w, azar)
check("could be chance" in w.verdict.text(), "con las clases barajadas dice que es azar: %s" % w.verdict.text()[:90])
cierra(w)

w, out = abre(OWNeighborhoodSubset)
w.show()
pon(w, iris)
eje = w.curve.getAxis("bottom")
check(all(float(v).is_integer() for _, marcas in eje.tickValues(1, 4, 400) for v in marcas), "el eje, solo con números enteros de variables")
cierra(w)

w, out = abre(OWNeighborhoodSubset)
pon(w, Table("titanic"))
check(w.kept() == 3 and "None is left over" in w.verdict.text() and "fewer variables" not in w.verdict.text(),
      "titanic: se queda con las tres, y no dice que sean menos")
w.choose(2)
check("None is left over" not in w.verdict.text() and "none is left out" not in w.verdict.text(), "   con dos, tampoco que sean todas")
cierra(w)
w, out = abre(OWNeighborhoodSubset, most=0)
pon(w, iris)
todas = len(w.found.found.path.order)
w.choose(todas)
check(todas == 4 and w.found.best < 4 and "none is left out" in w.verdict.text(), "iris: si se piden todas, lo dice tal cual")
cierra(w)

# - Support & Confidence -
w, out = abre(OWSupportConfidence)
w.show()
r = CrossValidation(k=5, store_data=True)(heart, [LogisticRegressionLearner(), TreeLearner(), Falla()])
w.set_results(r)
check(len(w.trusts) == 2 and any("no sé hacerlo" in m for m in mensajes(w)), "dos modelos bien y uno que falló: %s" % mensajes(w))
a, b = out["accepted"], out["doubtful"]
check(len(a) + len(b) == 303 and a.get_column("XNN Confidence").min() >= .8 - 1e-9 > b.get_column("XNN Confidence").max(),
      "parte las filas por el listón: %d y %d" % (len(a), len(b)))
parecido(a.get_column("XNN Right").mean(), (a.get_column("XNN Answer") == a.Y).mean(), "XNN Right es acertar", 1e-12)
w.rule_buttons["accuracy"].setChecked(True)
w.spin.setValue(95)
check(out["accepted"].get_column("XNN Right").mean() >= .95 and w.right_percent == 95, "o por el acierto que se pide")
w.spin.setValue(100)
w.rule_buttons["share"].setChecked(True)
w.spin.setValue(50)
check(len(out["accepted"]) <= 152, "o por la parte de las filas")
w.model_combo.setCurrentIndex(1)
w._model_changed(1)
check(w.model_name == w.names[1] and w.trust() is w.trusts[1], "se mira otro modelo")
w.set_results(CrossValidation(k=3)(heart, [NaiveBayesLearner()]))
check(out["accepted"] is None and any("without their rows" in m for m in mensajes(w)), "resultados sin datos")
w.set_results(CrossValidation(k=3)(housing, [AnyTree()]))
check(w.Error.active and w.trust() is None, "objetivo numérico: %s" % mensajes(w))
w.set_results(Results(domain=heart.domain, nmethods=0, nrows=0))
check(w.Error.active, "resultados sin modelos")
w.set_results(None)
check(not mensajes(w) and out["accepted"] is None, "sin entrada")
cierra(w)
check(not i18n.missing_keys(), "nada sin traducir %s" % i18n.missing_keys())
fin()
