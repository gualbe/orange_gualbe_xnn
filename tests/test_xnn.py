# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""XNN como modelo de Orange: frente a scikit-learn, a reentrenar de verdad y al azar."""
from _util import check, fin, grupos, lanza, parecido, tabla

import pickle

import numpy as np
from Orange.classification import LogisticRegressionLearner
from Orange.data import DiscreteVariable, Domain, Table
from Orange.ensembles.stack import StackedFitter
from Orange.evaluation import CA, CrossValidation, TestOnTestData
from Orange.preprocess import Normalize, PreprocessorList
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor

from orangecontrib.orange_gualbe_xnn.core import xnn
from orangecontrib.orange_gualbe_xnn.core.cancel import Cancelled
from orangecontrib.orange_gualbe_xnn.core.xnn import Training, XNNLearner
from orangecontrib.orange_gualbe_xnn.i18n import LocalizedError

rng = np.random.default_rng(0)
iris, casas = Table("iris"), Table("housing")

# -- con la etiqueta normal es el kNN de siempre
x, y = grupos(700, 5, 3, semilla=4)
a, b = tabla(x[:500], y[:500], list("abc")), x[500:]
z = x[:, 0] * 3 + rng.normal(size=700)
for pesos in ("uniform", "distance"):
    for medida, p in (("euclidean", 2), ("manhattan", 1)):
        for k in (1, 4, 25):
            o = dict(n_neighbors=k, weights=pesos, p=p)
            v, q = XNNLearner("plain", k=k, weights=pesos, metric=medida, scaling="none")(a).predict(b)
            sk = KNeighborsClassifier(**o).fit(x[:500], y[:500])
            r = sk.predict_proba(b)
            parecido(q, r, "como scikit-learn: %s, %s, k = %d" % (pesos, medida, k), 1e-9)
            unica = (r >= r.max(1, keepdims=True) - 1e-9).sum(1) == 1
            check((v[unica] == sk.predict(b)[unica]).all(), "y la misma clase si no hay empate")
            q = XNNLearner("plain", k=k, weights=pesos, metric=medida, scaling="none")(
                tabla(x[:500], z[:500])).predict(b)
            parecido(q, KNeighborsRegressor(**o).fit(x[:500], z[:500]).predict(b), "con clase numérica", 1e-9)

# -- la validación dejando uno fuera es como reentrenar sin cada fila
def de_verdad(datos, o):
    out = []
    for k in range(1, 7):
        error = []
        for i in range(len(datos)):
            m = XNNLearner(**{**o, "k": k, "k_mode": "fixed"})(datos[np.arange(len(datos)) != i])
            p = m.look(datos.X[i:i + 1])[1][0]
            h = np.eye(len(p))[int(datos.Y[i])] if m.discrete else datos.Y[i]
            error.append(((p - h) ** 2).sum())
        out.append(np.mean(error))
    return np.array(out)


pocas = iris[rng.permutation(150)[:45]]
copias = pocas.copy()
with copias.unlocked():
    copias.X[:] = np.round(copias.X / 2)
precio = casas[rng.permutation(500)[:40]]
for nombre, datos in (("iris", pocas), ("con filas repetidas", copias), ("clase numérica", precio)):
    for e in ("plain", "extended", "geometric"):
        for pesos in ("uniform", "distance"):
            o = dict(label=e, weights=pesos, k_mode="auto", k_max=6, profile_k=4, scaling="none")
            c = Training(XNNLearner(**o), datos).curve().mean()
            r = de_verdad(datos, o)
            parecido(c / (1 + r.max()), r / (1 + r.max()), "dejar uno fuera, %s, %s, %s" % (nombre, e, pesos),
                     1e-5)
t = Training(XNNLearner("extended", k_mode="auto", k_max=20), iris)
check((t.plain_curve().mean() == Training(XNNLearner("plain", k_mode="auto", k_max=20), iris).curve().mean()).all(),
      "la curva del kNN normal es la suya")
k = t.curve().best()
check(t.model().k == k == t.curve().mean().argmin() + 1, "se queda con el mejor k (%d)" % k)
ca = Training(XNNLearner("plain", k_mode="auto", k_max=20, choose_by="accuracy"), iris)
check(ca.model().k == ca.curve().mean("second").argmax() + 1, "o con el que más acierta")

# -- con las clases barajadas no hay nada que aprender
x, y = grupos(500, 5, 2, semilla=5)
y = np.where(rng.random(500) < .4, 0, y)
mayoria = np.bincount(y).max() / 500
for o in (dict(label="extended"), dict(label="geometric"), dict(label="extended", weights="distance"),
          dict(label="extended", k_mode="auto", choose_by="accuracy"), dict(label="extended", k_mode="row")):
    acierto = [CA(CrossValidation(k=5, random_state=i)(tabla(x, rng.permutation(y), ["a", "b"]), [XNNLearner(**o)]))[0]
               for i in range(4)]
    check(np.mean(acierto) < mayoria + .02, "clases barajadas %s: %.3f, y la mayoritaria %.3f" % (
        o, np.mean(acierto), mayoria))

# -- nada cambia con las unidades, el orden de las filas ni las clases
orden = rng.permutation(150)
prueba = iris[::3]
grande = iris.copy()
with grande.unlocked():
    grande.X[:, 1] *= 1000
v = DiscreteVariable("otra", values=("c", "b", "a"))
girada = Table.from_numpy(Domain(iris.domain.attributes, v), iris.X, 2 - iris.Y)
for o in (dict(label="plain", k=4), dict(label="extended", k=4), dict(label="geometric", k=4, weights="distance"),
          dict(label="extended", k_mode="auto"), dict(label="extended", k_mode="row")):
    m = XNNLearner(**o)(iris)
    c, p = m(prueba, m.ValueProbs)
    n = XNNLearner(**o)(iris[orden])
    c2, p2 = n(prueba, n.ValueProbs)
    check((c == c2).all() and np.allclose(p, p2, atol=1e-9), "%s: igual al desordenar" % o)
    n = XNNLearner(**o)(grande)
    c2, p2 = n(grande[::3], n.ValueProbs)
    check((c == c2).all() and np.allclose(p, p2, atol=1e-9), "igual en otras unidades")
    n = XNNLearner(**o)(girada)
    c2, p2 = n(girada[::3], n.ValueProbs)
    check((c == 2 - c2).all() and np.allclose(p, p2[:, ::-1], atol=1e-9), "igual con las clases al revés")
    check(p.min() >= 0 and p.max() <= 1 and np.allclose(p.sum(1), 1), "probabilidades válidas")

# -- las filas nuevas pueden venir de otra manera
m = XNNLearner("extended")(iris)
p = m(iris, m.Probs)
d = iris.domain
otra = iris.transform(Domain(d.attributes[::-1] + casas.domain.attributes[:2], None))
parecido(m(otra, m.Probs), p, "columnas en otro orden, otras de más y sin clase")
corazon = Table("heart_disease")
m = XNNLearner("extended")(corazon)
var = corazon.domain["chest pain"]
al_reves = DiscreteVariable("chest pain", values=var.values[::-1])
x = corazon.X.copy()
j = corazon.domain.index(var)
x[:, j] = len(var.values) - 1 - x[:, j]
attrs = [al_reves if a is var else a for a in corazon.domain.attributes]
parecido(m(Table.from_numpy(Domain(attrs, corazon.domain.class_var), x, corazon.Y), m.Probs), m(corazon, m.Probs),
         "los valores de una nominal, en otro orden")
quitada = corazon.transform(Domain(corazon.domain.attributes[:6], None))
check(np.isfinite(m(quitada, m.Probs)).all(), "si faltan columnas, como huecos")
for e in ("plain", "extended", "geometric"):
    for modo in ("fixed", "row"):
        m = XNNLearner(e, k_mode=modo)(corazon)
        n = pickle.loads(pickle.dumps(m))
        check(np.allclose(n(corazon, n.Probs), m(corazon, m.Probs), rtol=0, atol=1e-12) and n.name == "XNN",
              "guardado y abierto predice igual (%s, %s)" % (e, modo))
check(len(pickle.dumps(XNNLearner()(iris))) < 40000, "el modelo ocupa poco")

# -- dentro de otros
r = CrossValidation(k=5, random_state=0)(iris, [XNNLearner(), XNNLearner("geometric", k_mode="auto"),
                                                XNNLearner(k_mode="row")])
check(CA(r).min() > .9 and not any(r.failed), "validación cruzada %s" % CA(r).round(3))
apilado = StackedFitter([XNNLearner("plain"), XNNLearner("geometric"), LogisticRegressionLearner()])
r = CrossValidation(k=3, random_state=0)(iris, [apilado])
check(CA(r)[0] > .9 and not any(r.failed), "dentro de Stacking")
r = CrossValidation(k=3, random_state=0)(casas, [XNNLearner("extended", k_mode="auto"), XNNLearner("geometric")])
check(not any(r.failed) and np.sqrt(((r.predicted - r.actual) ** 2).mean(1)).max() < casas.Y.std() * .7, "clase numérica")
con = XNNLearner(preprocessors=PreprocessorList([Normalize()]))
check(np.allclose(con(iris)(iris, 1), XNNLearner()(iris)(iris, 1)), "con un preprocesador")

# -- datos raros
x, y = grupos(40, 3, 2)
q = XNNLearner(k=100)(tabla(x, y, ["a", "b"])).predict(x[:3])[1]
check(np.isfinite(q).all(), "menos filas que k")
for e in ("plain", "extended", "geometric"):
    v, q = XNNLearner(e, k=1, profile_k=1)(tabla(x, y, ["a", "b", "c"])).predict(x)
    check(np.isfinite(q).all() and (q[:, 2] == 0).all(), "k = 1 y una clase sin filas (%s)" % e)
    check((XNNLearner(e)(tabla(x, np.zeros(40), ["a"])).predict(x)[1] == 1).all(), "una sola clase (%s)" % e)
    for modo in ("auto", "row"):
        m = XNNLearner(e, k_mode=modo)(tabla(x[:3], [0, 1, 0], ["a", "b"]))
        check(np.isfinite(m.predict(x)[1]).all(), "tres filas (%s, %s)" % (e, modo))
falta = y.astype(float)
falta[::5] = np.nan
check(len(XNNLearner()(tabla(x, falta, ["a", "b"])).index) == 32, "las filas sin clase no entrenan")
lanza(LocalizedError, lambda: Training(XNNLearner(), tabla(x)), "sin clase", "target")
lanza(ValueError, lambda: XNNLearner()(tabla(x)), "sin clase, como Learner", "target")
lanza(ValueError, lambda: XNNLearner("otra"), "opción desconocida")
lanza(Cancelled, lambda: XNNLearner(k_mode="auto").fit_rows(iris, lambda: True), "se puede parar")
# un empate es de la clase que esté más cerca
m = XNNLearner("plain", k=2, scaling="none")(tabla([[0.], [3], [9]], [1, 0, 0], ["a", "b"]))
check(list(m.predict(np.array([[1.], [2.]]))[0]) == [1, 0], "un empate es de la que esté más cerca")
fin()
