# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""El motor de los widgets que ayudan a otros modelos: que no miran lo que no deben y que calculan
bien."""
from _util import check, fin, grupos, lanza, parecido, tabla

import pickle

import numpy as np
from Orange.classification import (LogisticRegressionLearner, MajorityLearner, NaiveBayesLearner,
                                   SVMLearner)
from Orange.data import ContinuousVariable, DiscreteVariable, Domain, Table
from Orange.evaluation import AUC, CA, CrossValidation, Results
from Orange.modelling import KNNLearner, RandomForestLearner, TreeLearner
from scipy.stats import t as student
from sklearn.metrics import roc_auc_score

from orangecontrib.orange_gualbe_xnn.core import compare as C
from orangecontrib.orange_gualbe_xnn.core import features as F
from orangecontrib.orange_gualbe_xnn.core import zones as Z
from orangecontrib.orange_gualbe_xnn.core.enhance import WAYS, EnhancedLearner, learns_numbers
from orangecontrib.orange_gualbe_xnn.core.features import AddNeighborhood, Neighborhood, folds
from orangecontrib.orange_gualbe_xnn.core.models import clean, with_weights
from orangecontrib.orange_gualbe_xnn.core.profile import Study, base_distances
from orangecontrib.orange_gualbe_xnn.core.split import MODES, Split, SplitLearner
from orangecontrib.orange_gualbe_xnn.core.subproblems import Gate, SubproblemLearner
from orangecontrib.orange_gualbe_xnn.core.subset import Merit, SelectNeighborhoodSubset, Subsets, search
from orangecontrib.orange_gualbe_xnn.core.support import Trust, wilson
from orangecontrib.orange_gualbe_xnn.i18n import LocalizedError

heart, iris, titanic, housing, zoo = map(Table, ("heart_disease", "iris", "titanic", "housing", "zoo"))
rng = np.random.default_rng(0)


def con_clase(t, y):
    t = t.copy()
    with t.unlocked(t.Y):
        t.Y[:] = y
    return t


def arbol():
    return TreeLearner(min_samples_leaf=2)


def reducido(b):
    return lambda t: b(SelectNeighborhoodSubset()(t))


FORMAS = [("columnas", lambda b: EnhancedLearner(b, "columns")), ("etiquetas", lambda b: EnhancedLearner(b, "labels")),
          ("pesos", lambda b: EnhancedLearner(b, "weights")), ("trozos", lambda b: SplitLearner(b, "equal", 3)),
          ("grupos", SubproblemLearner), ("grupos por perfil", lambda b: SubproblemLearner(b, "profile")),
          ("subconjunto", reducido)]

# -- columnas del vecindario
n = Neighborhood(heart, 10)
s = Study(heart, 10)
parecido(n.alone[:, :2], s.neighbors(10), "medida con todas las demás, el perfil de cada fila sin contarse")
partes = folds(s)
x, k = s.x, 10
a_mano = np.zeros((len(x), 2))
for i in range(len(x)):
    otras = np.flatnonzero(partes != partes[i])
    d = np.sqrt(((x[otras] - x[i]) ** 2).sum(axis=1))
    borde = np.sort(d)[k - 1]
    dentro, justo = otras[d < borde - 1e-9], otras[np.abs(d - borde) <= 1e-9]
    votos = np.bincount(heart.Y[dentro].astype(int), minlength=2) + \
        np.bincount(heart.Y[justo].astype(int), minlength=2) * (k - len(dentro)) / len(justo)
    a_mano[i] = votos / k
parecido(n.own[:, :2], a_mano, "las columnas: los votos de los vecinos de las otras partes, a mano")
parecido(n.own[:, 4], n.alone[:, 4], "   y lo lejos que llega, con todas")
check(np.bincount(partes).tolist() == [61, 61, 61, 60, 60]
      and max(np.ptp(np.bincount(partes[heart.Y == c], minlength=5)) for c in (0, 1)) <= 1, "cinco partes iguales, con las clases repartidas")
parecido(n(heart), n.own, "las filas de siempre, medidas otra vez: lo mismo")
parecido(n(heart[7:30]), n.own[7:30], "   también unas pocas")
parecido(n(heart[7:30], alone=True), n.alone[7:30], "   y con todas las demás, si se pide")
nuevas = Table.from_numpy(heart.domain, heart.X[:20] + .01, heart.Y[:20])
parecido(n(nuevas)[:, :2], s.others(nuevas.X, 10).neighbors(10), "las nuevas, contra las de entrenamiento")
parecido(n(con_clase(nuevas, 1 - nuevas.Y)), n(nuevas), "   sin mirar su clase")
F.folds = lambda study: partes                  # con el reparto fijo
for parte in range(5):
    otra = np.where(partes == parte, 1 - heart.Y, heart.Y)
    cambiada = Neighborhood(con_clase(heart, otra), 10).own
    check(np.array_equal(cambiada[partes == parte], n.own[partes == parte]) and not np.allclose(cambiada, n.own),
          "cambiar las clases de toda una parte no toca sus columnas, solo las de las otras")
F.folds = folds
mezcla = rng.permutation(len(heart))
parecido(Neighborhood(heart[mezcla], 10).own, n.own[mezcla], "ni el orden de las filas")


def racimos(semilla, cada, ruido, inclina=0., filas=440):
    """Grupos muy separados de ``cada`` filas casi iguales; ``inclina``: cuánto tira cada uno a una clase."""
    r = np.random.default_rng(semilla)
    g = np.repeat(np.arange(filas // cada), cada)
    x = (r.normal(size=(filas // cada, 3)) * 10)[g] + r.normal(size=(len(g), 3)) * ruido
    p = .5 + inclina * r.choice([-1, 1], filas // cada)
    return tabla(x, (r.random(len(g)) < p[g]).astype(float), ("a", "b"))


def cinco(t, *modelos, semilla=0):
    return AUC(CrossValidation(k=5, random_state=semilla)(t, list(modelos)))


hojas = lambda: TreeLearner(min_samples_leaf=5)  # noqa: E731
for cada, ruido in ((6, .001), (9, .001), (11, .001), (8, 0), (14, .001)):
    delata, gana = [], []
    for semilla in range(8):
        t = racimos(semilla, cada, ruido)
        v = Neighborhood(t, 10)
        delata.append(cinco(tabla(v.own, t.Y, ("a", "b")), hojas(), semilla=semilla)[0])
        solo, con = cinco(racimos(semilla, cada, ruido, .3), hojas(), EnhancedLearner(hojas(), "columns"), semilla=semilla)
        gana.append(con - solo)
    check(np.mean(delata) < .58, "racimos de %d filas casi iguales, clases al azar: las columnas no las dicen (AUC %.3f)" % (
        cada, np.mean(delata)))
    check(np.mean(gana) > -.075, "   y con algo que aprender, el árbol apenas pierde con ellas (%+.3f)" % np.mean(gana))
a = AddNeighborhood()(titanic)
modelo = arbol()(a)
check(CA(CrossValidation(k=5)(titanic, [arbol(), EnhancedLearner(arbol(), "columns")])).min() > .77
      and (modelo(a) == a.Y).mean() < .82, "titanic: el árbol no se aprende la clase de las columnas (acierta %.3f al entrenar)"
      % (modelo(a) == a.Y).mean())
doble = heart[np.r_[np.arange(50), np.arange(50), np.arange(50, 303)]]
hd = folds(Study(doble, 10))
check((hd[:50] == hd[50:100]).all(), "una fila repetida por un muestreo no se ve a sí misma")
a = AddNeighborhood()(heart)
modelo = LogisticRegressionLearner()(a)
parecido(modelo(heart, 1), modelo(a, 1), "Orange calcula las columnas solo al predecir")
parecido(pickle.loads(pickle.dumps(modelo))(heart, 1), modelo(heart, 1), "   también tras guardar el modelo")
check(pickle.loads(pickle.dumps(n)) == n and hash(pickle.loads(pickle.dumps(n))) == hash(n)
      and Neighborhood(heart, 9) != n, "   y sabe cuándo son las mismas")
x0 = housing.X
b = Neighborhood(housing, 5)
sh = Study(housing, 5)
vecinos = [sh.hood(i, 5) for i in range(0, 500, 50)]
parecido(b.alone[:500:50, 0], [(housing.Y[r] * v).sum() for r, _, v in vecinos], "clase numérica: la media de los vecinos", 1e-8)
parecido(b.alone[:500:50, 1], [np.sqrt((housing.Y[r] ** 2 * v).sum() - (housing.Y[r] * v).sum() ** 2) for r, _, v in vecinos],
         "   y su desviación", 1e-6)
fuera = folds(b.study) != folds(b.study)[7]
otra = Neighborhood(housing[np.r_[7, np.flatnonzero(fuera)]], 5)
d = np.sqrt(((b.study.x[fuera] - b.study.x[7]) ** 2).sum(axis=1))
cerca = np.flatnonzero(fuera)[np.argsort(d)[:5]]
parecido(b.own[7, :2], [housing.Y[cerca].mean(), housing.Y[cerca].std()], "   con las filas de las otras partes, a mano", 1e-8)
lanza(LocalizedError, lambda: Neighborhood(housing, parts=("nearest",)), "lo cerca que está cada clase, sin clases: se dice", "categorical")
check(AddNeighborhood(parts=("nearest",))(housing).domain == housing.domain, "   y el Preprocessor deja los datos como están")
lejos = heart.copy()
with lejos.unlocked(lejos.X):
    lejos.X[:, 0] = 1e200
check(np.isfinite(n(lejos)).all() and n(lejos)[:, 4].max() <= 1e6, "filas lejísimos: columnas sin infinitos")
sin = tabla(heart.X[:, [0, 3]])
check(Neighborhood(sin).names == ["XNN Reach"], "sin clase, solo lo lejos que llega")
lanza(Exception, lambda: Neighborhood(sin, parts=("shares",)), "   y si se piden votos, se dice", "target")
check(Neighborhood(iris[:9], 50).k == 4, "nunca más de la mitad de las filas: faltar una delataría su clase")
escala = heart.copy()
with escala.unlocked(escala.X):
    escala.X[:, 0] *= 1000
parecido(Neighborhood(escala, 10).own, n.own, "da igual en qué unidades esté una variable")
al_reves = heart.transform(Domain([DiscreteVariable(v.name, v.values[::-1]) if v.is_discrete else v
                                   for v in heart.domain.attributes], heart.domain.class_var))
parecido(n(al_reves), n.own, "y el orden de los valores de las nominales", 1e-9)

# -- ninguno mira la clase de la fila que predice ni la de las de prueba
prueba = np.arange(len(heart)) % 4 == 0
entrena, resto = heart[~prueba], heart[prueba]
for nombre, forma in FORMAS:
    for base in (arbol, LogisticRegressionLearner):
        modelo = forma(base())(entrena)
        p = modelo(resto, 1)
        otras = modelo(con_clase(resto, 1 - resto.Y), 1)
        check(np.array_equal(p, otras) and np.array_equal(p, modelo(con_clase(resto, np.nan), 1))
              and np.allclose(p, np.vstack([modelo(resto[i:i + 1], 1) for i in range(len(resto))])),
              "%s: predice sin mirar la clase, y cada fila por su cuenta" % nombre)
        check(p.shape == (len(resto), 2) and (p >= 0).all() and np.allclose(p.sum(axis=1), 1), "   probabilidades válidas")
for nombre, forma in FORMAS:
    aciertos = []
    for j, t in enumerate((heart, iris, titanic[::3]) * 3):
        for base in (arbol, NaiveBayesLearner):
            azar = con_clase(t, np.random.default_rng(j).permutation(t.Y))
            k = C.compare(azar, [("x", forma(base()))], 5)
            check(not k.errors, "%s, %s" % (nombre, t.name)) if k.errors else None
            aciertos.append(k.mean("x", 1))
    check(abs(np.mean(aciertos) - .5) < .04, "%s: con las clases barajadas, azar (AUC %.3f)" % (nombre, np.mean(aciertos)))

# -- etiquetas y pesos
check(learns_numbers(TreeLearner(), heart.domain) and not learns_numbers(LogisticRegressionLearner(), heart.domain),
      "se sabe qué modelo aprende números")
uno = EnhancedLearner(MajorityLearner(), "labels", own=1)(iris)
parecido(uno(iris[:1], 1)[0], [1 / 3] * 3, "quien solo clasifica recibe cada fila una vez por clase")
t = EnhancedLearner(arbol(), "labels", own=1)(heart)
check((t(heart) == heart.Y).mean() > .85, "con todo el peso en la etiqueta aprende la de siempre")
lanza(ValueError, lambda: EnhancedLearner(arbol(), "weights")(housing), "los pesos piden clases", "categorical")
r = CrossValidation(k=3)(housing, [arbol(), EnhancedLearner(arbol(), "labels"), EnhancedLearner(arbol(), "columns"),
                                   SubproblemLearner(arbol()), SubproblemLearner(arbol(), "profile")])
check(np.isfinite(r.predicted).all(), "con clase numérica, también")
w = np.r_[np.full(50, .1), np.ones(100)]
a = with_weights(LogisticRegressionLearner(), iris, w)
check(len(a) == 150 and abs(a.W.mean() - 1) < 1e-12 and abs(a.W[60] / a.W[0] - 10) < 1e-9 and not iris.has_weights(),
      "pesos de media 1, sin tocar la tabla de partida")
a = with_weights(KNNLearner(), iris, np.r_[np.full(50, .25), np.full(50, .5), np.ones(50)])
check(np.bincount(a.Y.astype(int)).tolist() == [50, 100, 200], "sin pesos, filas repetidas en esa proporción")
parecido(clean(np.array([[2, 2.], [np.nan, 0], [-1, 1]]), np.array([0, 1., np.nan])), [[.5, .5], [0, 1], [0, 1]],
         "probabilidades que faltan o no suman 1")
for t in (heart, zoo):
    for nombre, forma in FORMAS[:6]:
        p = forma(SVMLearner())(t[::2])(t[1::2], 1)
        check(np.isfinite(p).all() and np.allclose(p.sum(axis=1), 1), "%s con un modelo sin probabilidades" % nombre)

# -- trozos
lejos = np.r_[rng.normal(0, .2, (40, 2)), rng.normal(5, .2, (30, 2)), rng.normal([0, 5], .2, (20, 2)), rng.normal([5, 0], .2, (25, 2))]
cuatro = tabla(lejos, np.r_[np.zeros(90), np.ones(25)], ["a", "b"])
s = Split(cuatro, "seen", 6)
check(s.names == ["a (1)", "a (2)", "a (3)", "b"] and s.size == [40, 30, 20, 25] and (s.part[:40] == 0).all()
      and (s.part[40:70] == 1).all(), "encuentra las tres zonas de una clase, de mayor a menor")
check(not Split(tabla(rng.normal(size=(300, 5)), np.arange(300) % 2, ["a", "b"]), "seen", 6).split,
      "donde no hay zonas, no parte")
s = Split(cuatro, "balance", 6)
check(s.size == [40, 30, 20, 25] or len(s.pieces(0)) == 4, "para igualar: tantos como veces sea mayor (%s)" % s.size)
for t in (cuatro, iris, zoo, heart):
    for modo in ("equal", "balance"):
        for partes in (4, 9):
            s = Split(t, modo, partes)
            check(sum(s.size) == len(t) and all(z >= 10 for c in s.classes if len(s.pieces(c)) > 1 for z in np.array(s.size)[s.pieces(c)]),
                  "%s, «%s» con %d: ninguna zona de menos de 10 filas" % (t.name, modo, partes))
orden = rng.permutation(115)
s, r = Split(cuatro, "equal", 3), Split(cuatro[orden], "equal", 3)
check((s.part[orden] == r.part).all(), "no depende del orden de las filas")
t = s.table(cuatro)
check(t.domain.class_var.name != "clase" and [v.name for v in t.domain.metas] == ["clase"] and (t.metas[:, 0] == cuatro.Y).all(),
      "la clase de siempre va en las metas")
m = SplitLearner(NaiveBayesLearner(), "seen", 6)(cuatro)
check(m.domain.class_var is cuatro.domain.class_var and (m(cuatro) == cuatro.Y).mean() > .9, "el modelo contesta las clases de siempre")
p = m.model(cuatro.transform(Domain(cuatro.domain.attributes)), 1)
parecido(m(cuatro, 1), np.c_[p[:, :3].sum(axis=1), p[:, 3]], "   sumando sus trozos")
raro = tabla(lejos, np.r_[np.zeros(70), np.ones(20), np.full(25, 2.)], ["a", "a (1)", "b"])
s = Split(raro, "seen", 6)
check(len(set(s.names)) == len(s.names), "ningún trozo se llama como otra clase %s" % s.names)
lanza(Exception, lambda: Split(housing), "una clase numérica no se parte", "categorical")

# -- pesos, con las tablas protegidas y sin proteger
for protegidas in (True, False):
    antes, Table.LOCKING = Table.LOCKING, protegidas
    con = with_weights(LogisticRegressionLearner(), iris[:4], np.arange(4.))
    check(con.has_weights() and np.allclose(con.W, [.5, 1, 1.5]) and not iris.has_weights(), "pesos en una copia (protegidas: %s)" % protegidas)
    check(EnhancedLearner(LogisticRegressionLearner(), "weights")(iris)(iris, 1).shape == (150, 3), "   y el Learner los usa")
    Table.LOCKING = antes

# -- zonas
g, c = Z.zones(np.repeat(np.eye(3), [5, 3, 2], axis=0), 6)
check(np.bincount(g).tolist() == [5, 3, 2] and len(c) == 3, "no salen más zonas que filas distintas")
xy, kept = Z.flat(np.c_[np.arange(10.), np.zeros(10)])
check(abs(kept - 1) < 1e-12 and np.allclose(np.abs(np.diff(xy[:, 0])), 1), "el plano conserva las distancias")

# -- subproblemas
x = rng.uniform(-1, 1, (600, 3))
dos = tabla(x, ((x[:, 1] > 0) == (x[:, 0] > 0)).astype(float), ["a", "b"])
gate = Gate(dos, groups=4)
parecido(gate.share.sum(axis=1), np.ones(600), "cada fila se reparte entera")
check((gate.share.argmax(axis=1) == ((gate.x[:, None] - gate.centres) ** 2).sum(axis=2).argmin(axis=1)).all(),
      "   y más, al grupo que tiene más cerca")
parecido(Gate(dos, groups=4, soft=False).share.max(axis=1), np.ones(600), "sin reparto, todo a uno")
d2 = np.array([1., 4, 16])
u = Gate.belongs(type("G", (), dict(soft=True, centres=np.array([[1.], [2], [4]])))(), np.zeros((1, 1)))[0]
parecido(u, (1 / d2 ** 2) / (1 / d2 ** 2).sum(), "la pertenencia de k-medias borroso, con exponente 1,5")
v = C.compare(dos, [("uno", LogisticRegressionLearner()), ("grupos", SubproblemLearner(LogisticRegressionLearner(), groups=4))], 5)
check(v.verdict("grupos", "uno", 0) == 1 and v.verdict("uno", "grupos", 0) == -1 and v.verdict("uno", None, 1) == 0,
      "donde una recta no llega, varias sí (%.2f → %.2f)" % (v.mean("uno", 0), v.mean("grupos", 0)))
m = SubproblemLearner(LogisticRegressionLearner(), groups=10)(iris[::8])
check(len(m.borrowed) > 0 and np.isfinite(m(iris, 1)).all(), "un grupo con pocas filas usa el modelo de todas")

# -- comparación
y = rng.integers(0, 2, 200).astype(float)
q = np.round(rng.random(200), 1)
parecido(C.auc(y, np.c_[1 - q, q]), roc_auc_score(y, q), "AUC, como scikit-learn")
parecido(C.measure(np.array([0, 1.]), np.array([0, 0.]), np.array([[.8, .2], [.6, .4]])), [.5, 1, (.08 + .72) / 2], "acierto, AUC y Brier a mano")
parecido(C.measure(np.array([0, 1.]), np.array([1, 3.]), None), [np.sqrt(2.5), 1.5], "RMSE y MAE a mano")
f = C.folds_for(heart.Y, True, 10)
check(all(abs((heart.Y[f == j] == 1).sum() - (heart.Y == 1).sum() / 10) <= 1 for j in range(10)), "particiones con las mismas clases")
v = C.Versus(["a", "b"], True, np.arange(20) % 10)
v.scores["a"][:, 0], v.scores["b"][:, 0] = np.arange(10) / 100 + .5, .5
gana, ruido = v.difference("a", "b", 0)
parecido([gana, ruido], [.045, student.ppf(.975, 9) * np.std(np.arange(10) / 100, ddof=1) * np.sqrt(1 / 10 + 1 / 9)], "varianza corregida")


class Malo(MajorityLearner):
    def fit_storage(self, data):
        raise RuntimeError("no puedo")


v = C.compare(iris, [("malo", Malo()), ("bueno", arbol())], 5)
check("no puedo" in str(v.errors["malo"]) and "bueno" not in v.errors and v.mean("bueno", 0) > .9 and v.mean(None, 0) < .4,
      "uno que falla no para a los demás")

# -- subconjuntos
for t, k in ((iris, 10), (heart, 5), (titanic[::4], 10)):
    m = Merit(t, k)
    p = Study(t, k).neighbors(k)
    parecido(m.everything(), 1 - (base_distances(p)[np.arange(len(t)), t.Y.astype(int)] ** 2).mean(),
             "%s: el mérito es 1 menos el cuadrado de la distancia a la base" % t.name, 1e-5)
m = Merit(heart, 5, "gower")
p = Study(heart, 5, "gower").neighbors(5)
parecido(m.everything(), 1 - ((p - np.eye(2)[heart.Y.astype(int)]) ** 2).sum(axis=1).mean() / 2, "   también con Gower y huecos", 1e-5)
m = Merit(housing, 5)
v = Study(housing, 5).average(housing.Y[:, None], 5)[:, 0]
parecido(m.everything(), 1 - ((v - housing.Y) ** 2).mean() / housing.Y.var(), "   y con clase numérica", 1e-4)
s = Subsets(iris)
check({s.merit.names[j] for j in s.path.order[:2]} == {"petal width", "petal length"} and
      s.merit.names[int(np.argmin(s.path.alone))] == "sepal width", "iris: los pétalos primero, y la anchura del sépalo la peor")
x = rng.normal(size=(300, 12))
t = tabla(x, (x[:, 3] + x[:, 7] > 0), ["a", "b"])
s = Subsets(t)
check([s.merit.names[j] for j in s.path.order[:2]] in (["x3", "x7"], ["x7", "x3"]) and s.path.best() <= 3 and max(s.path.merit) > s.all + .03,
      "encuentra las dos que cuentan entre doce")
s = Subsets(con_clase(t, rng.permutation(t.Y)))
check(abs(max(s.path.merit) - s.by_chance()) < .04 and not s.believable(s.path.best()) and not s.beats_all(s.path.best()),
      "con clases al azar no pasa de lo que se encuentra por azar")


def busca(filas, variables, separa, veces):
    """En cuántas tablas pequeñas dice que hay algo, con la primera variable a ``separa`` desviaciones."""
    dicen = 0
    for semilla in range(veces):
        r = np.random.default_rng(1000 + semilla)
        y = np.arange(filas) % 2
        x = r.normal(size=(filas, variables))
        x[:, 0] += separa * y
        s = Subsets(tabla(x, y, ["a", "b"]), seed=semilla)
        dicen += s.believable(s.path.best())
    return dicen


for filas, variables, sale in ((60, 3, .75), (60, 12, .7), (100, 40, .7)):
    azar, hay = busca(filas, variables, 0, 30), busca(filas, variables, 1.5, 10)
    check(azar <= 5, "%d filas al azar y %d variables: se cree %d de 30" % (filas, variables, azar))
    check(hay >= sale * 10, "   y si una dice algo, lo reconoce en %d de 10" % hay)
c = rng.permutation(12)
vuelta = Subsets(t[rng.permutation(300)].transform(Domain([t.domain.attributes[j] for j in c], t.domain.class_var)))
a = Subsets(t)
check([a.merit.names[j] for j in a.path.order] == [vuelta.merit.names[j] for j in vuelta.path.order], "no depende del orden de filas ni columnas")
check(len(SelectNeighborhoodSubset(size=3)(heart).domain.attributes) == 3 and SelectNeighborhoodSubset()(iris).domain.metas == (),
      "el Preprocessor deja las que se piden")
dos_ = [LogisticRegressionLearner(preprocessors=[pre]) for pre in (SelectNeighborhoodSubset(), AddNeighborhood())]
for a in dos_:                              # como los hace el widget de Orange
    a.use_default_preprocessors = True
r = CrossValidation(k=3)(heart, dos_)
check(CA(r).min() > .7 and not any(r.failed), "los dos Preprocessor valen en Test and Score")

# -- soporte y confianza
parecido(wilson(8, 10), [.4901625, .9433178], "margen de Wilson, 8 de 10", 1e-6)
var = DiscreteVariable("c", ("a", "b"))
datos = Table.from_numpy(Domain([ContinuousVariable("x")], var), np.arange(5.)[:, None], np.array([0, 0, 1, 1, 0.]))
p = np.array([[.9, .1], [.8, .2], [.2, .8], [.6, .4], [.45, .55]])
res = Results(datos, nmethods=1, row_indices=np.arange(5), actual=datos.Y, predicted=np.array([[0, 0, 1, 0, 1.]]), probabilities=p[None])
q = Trust(res)
parecido(np.c_[q.threshold, q.support, q.confidence], [[.9, .2, 1], [.8, .6, 1], [.6, .8, .75], [.55, 1, .6]], "la tabla de soporte y confianza a mano")
check(q.pick("confidence", .7) == 1 and q.pick("share", .8) == 2 and q.pick("accuracy", .6) == 3 and q.pick("confidence", .95) == -1
      and q.accepted(1).tolist() == [True, True, True, False, False], "las tres formas de poner el listón")
parecido(q.ordering, 1, "siempre está más seguro cuando acierta")
parecido([a.tolist() for a in q.by_class(q.accepted(2))], [[3, 2], [2, 2], [2, 1]], "por clase")
r = CrossValidation(k=5)(iris, [arbol(), MajorityLearner()])
check(np.isnan(Trust(r, 0).p).sum() == 0 and Trust(r, 0).accuracy > .9, "con resultados de Test and Score")
r.failed = ["se rompió", False]
lanza(Exception, lambda: Trust(r, 0), "un modelo que falló", "se rompió")
lanza(Exception, lambda: Trust(CrossValidation(k=3)(housing, [arbol()])), "una clase numérica no vale", "classes")
fin()
