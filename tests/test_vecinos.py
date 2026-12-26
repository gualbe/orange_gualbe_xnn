# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""La tabla de vecinos: exacta, sin depender del orden, y parable."""
from _util import check, fin, grupos, lanza, parecido, tabla

import threading
import time

import numpy as np
import scipy.sparse as sp
from Orange.data import Table
from sklearn.neighbors import NearestNeighbors

from orangecontrib.orange_gualbe_xnn.core import neighbors as nb
from orangecontrib.orange_gualbe_xnn.core.cancel import Cancelled
from orangecontrib.orange_gualbe_xnn.core.space import METRICS, SCALINGS, Space
from orangecontrib.orange_gualbe_xnn.i18n import LocalizedError

rng = np.random.default_rng(0)


def a_mano(space, a, b):
    """La distancia entre dos filas sin codificar, término a término."""
    total, contadas, columna = 0., 0, 0
    crudo = []
    for j, valores in space.blocks:
        u, v = a[j], b[j]
        if valores is None:
            escala, centro, medio = (getattr(space, k)[columna] for k in ("scale", "shift", "fill"))
            if space.metric == "gower":
                if np.isnan(u) or np.isnan(v):
                    columna += 1
                    continue
                total += abs(u - v) / escala
                contadas += 1
            else:
                u, v = (medio if np.isnan(w) else w for w in (u, v))
                crudo.append(((u - centro) / escala, (v - centro) / escala))
            columna += 1
        else:
            columna += len(valores) + 1
            if space.metric == "gower":
                if not (np.isnan(u) or np.isnan(v)):
                    total += u != v
                    contadas += 1
            else:
                crudo.append((None, u, v))
    if space.metric == "gower":
        return total / contadas if contadas else 1.
    if space.metric == "euclidean":
        return np.sqrt(sum(float(c[1] != c[2]) if c[0] is None else (c[0] - c[1]) ** 2 for c in crudo))
    return sum(float(c[1] != c[2]) if c[0] is None else abs(c[0] - c[1]) for c in crudo)


# -- la distancia, frente a la definición
x = np.c_[rng.normal(5, 3, (40, 3)), rng.integers(0, 3, (40, 2))]
hueco = x.copy()
hueco[rng.random(x.shape) < .15] = np.nan
hueco[:, 3:][np.isnan(hueco[:, 3:])] = 1        # en euclídea, un nominal que falta no es 0 ni 1
for datos, metricas in ((x, ("euclidean", "manhattan", "gower")), (hueco, ("euclidean", "manhattan"))):
    for m in metricas:
        for s in SCALINGS:
            t = tabla(datos, nominales=(3, 4))
            e = Space(t, m, s)
            idx, d = nb.search(e, e.encode(datos), e.encode(datos), 40)
            bien = np.array([[a_mano(e, datos[i], datos[j]) for j in idx[i]] for i in range(40)])
            parecido(d, bien, "%s %s%s" % (m, s, " con huecos" if datos is hueco else ""), 1e-9)
hueco[3, :] = np.nan
hueco[5, 3] = np.nan
t = tabla(hueco, nominales=(3, 4))
e = Space(t, "gower")
z = e.encode(hueco)
idx, d = nb.search(e, z, z, 40)
bien = np.array([[a_mano(e, hueco[i], hueco[j]) for j in idx[i]] for i in range(40)])
parecido(d, bien, "gower con huecos: la media de lo que se conoce de las dos filas")
e = Space(tabla(x[:, :3]), "cosine", "none")
z = e.encode(x[:, :3])
idx, d = nb.search(e, z, z, 40)
cos = 1 - (x[:, None, :3] * x[None, :, :3]).sum(2) / np.outer(*(np.linalg.norm(x[:, :3], axis=1),) * 2)
parecido(d, np.take_along_axis(cos, idx, 1), "coseno")
nulas = np.array([[0., 0], [0, 0], [1, 0], [2, 1]])
e = Space(tabla(nulas), "cosine", "none")
z = e.encode(nulas)
d = e.finish(nb._Dense(e, z).distances(z))
check(d[0, 1] == 0 and np.allclose(d[0, 2:], 1), "coseno: dos filas nulas son iguales, y a 1 de las demás")

# -- frente a scikit-learn y entre los dos métodos
x, _ = grupos(4000, 5, semilla=1)
e = Space(tabla(x))
z = e.encode(x)
d_sk, i_sk = NearestNeighbors(n_neighbors=20, algorithm="brute").fit(z).kneighbors(z)
idx, d = nb.search(e, z, z, 20)
check((idx == i_sk).all(), "los mismos vecinos que scikit-learn (4.000 filas)")
parecido(d, d_sk, "y las mismas distancias", 1e-6)
arbol, nb.TREE_COLUMNS = nb.TREE_COLUMNS, 0
idx2, d2 = nb.search(e, z, z, 20)
nb.TREE_COLUMNS = arbol
check((idx == idx2).all() and np.allclose(d, d2, rtol=1e-12), "el árbol y los bloques dan lo mismo")
entero = np.round(x[:, :3]) + 0.                 # casi todo son empates
e = Space(tabla(entero), scaling="none")
p, _ = nb._unique_rows(e.encode(entero))
p = np.vstack((p, p + [40, 0, 0], p + [0, 40, 0], p + [0, 0, 40]) * 8 + (np.arange(3000)[:, None] * [1., 0, 0] + 500,))
p, _ = nb._unique_rows(p)
check(len(p) > nb.TREE_POINTS, "%d puntos en rejilla" % len(p))
a = nb.search(e, p, p, 12)
nb.TREE_COLUMNS = 0
b = nb.search(e, p, p, 12)
nb.TREE_COLUMNS = arbol
check((a[0] == b[0]).all() and np.allclose(a[1], b[1]), "también con empates por todas partes")
i = 57
todos = np.sqrt(((p - p[i]) ** 2).sum(1))
orden = np.lexsort((np.arange(len(p)), np.round(todos, 9)))[:12]
check((a[0][i] == orden).all(), "a igual distancia, antes el de menor número")

# -- uno mismo, copias y repartos
from orangecontrib.orange_gualbe_xnn.core.profile import Study  # noqa: E402
x = np.array([[0.], [0], [0], [1], [3], [3], [10]])
s = Study(tabla(x, [0, 0, 1, 1, 0, 1, 1], ["a", "b"]), 3, scaling="none")
filas, d, voto = s.hood(0, 3)
check(list(filas) == [1, 2, 3] and list(d) == [0, 0, 1], "una fila no es su vecina; sus copias, sí")
filas, d, voto = s.hood(3, 4)
check(list(filas) == [0, 1, 2, 4, 5] and np.allclose(voto, [.25] * 3 + [.125] * 2),
      "las que empatan en el último sitio se lo reparten")
for i in range(7):
    filas, _, voto = s.hood(i, 4)
    check(i not in filas and abs(voto.sum() - 1) < 1e-12, "fila %d: ella no está y los votos suman 1" % i)
p = s.neighbors(4)
parecido(p[3], [(.25 * 2 + .125), (.25 + .125)], "y el perfil lo cuenta así")

# -- empates entre filas distintas: con nominales, casi todos lo son
cod = rng.integers(0, 3, (400, 5)).astype(float)
cod[rng.random(cod.shape) < .03] = nan = np.nan
clase = (cod[:, 0] == cod[:, 1]).astype(float) + (rng.random(400) < .2)
base = tabla(cod, clase, ["a", "b", "c"], nominales=range(5))
al_reves = tabla(2 - cod, clase, ["a", "b", "c"], nominales=range(5))
columnas, filas = rng.permutation(5), rng.permutation(400)
barajadas = tabla(cod[:, columnas], clase, ["a", "b", "c"], nominales=range(5))
for m in METRICS:
    for w in ("uniform", "distance"):
        a = Study(base, 9, m)
        bien = np.empty((400, 3))               # a mano: se reparten el último sitio todos los que empatan
        for i in range(400):
            d = a.distances(i)
            orden = np.sort(d)
            corte = orden[8]
            dentro, borde = d < corte * (1 - 1e-7) - 1e-15, np.abs(d - corte) <= corte * 1e-7 + 1e-15
            peso = np.where(dentro, 1., np.where(borde, (9 - dentro.sum()) / borde.sum(), 0))
            if w == "distance":
                cero = d < 1e-12
                peso = peso * cero if (peso * cero).any() else peso / np.where(np.isfinite(d), d, 1)
            bien[i] = np.bincount(clase.astype(int), peso, 3) / peso.sum()
        parecido(a.neighbors(9, w), bien, "%s, %s: los empatados se reparten el sitio" % (m, w), 1e-9)
        for t, orden, que in ((al_reves, slice(None), "valores al revés"),
                              (barajadas, slice(None), "columnas barajadas"), (base[filas], filas, "filas barajadas")):
            parecido(Study(t, 9, m).neighbors(9, w), bien[orden], "   con %s, igual" % que, 1e-9)
filas_, d, voto = Study(base, 9).hood(0, 9)
check(len(filas_) > 9 and abs(voto.sum() - 1) < 1e-12 and (np.diff(d) >= 0).all(),
      "el explorador los enseña todos (%d para 9 sitios)" % len(filas_))
from orangecontrib.orange_gualbe_xnn.core.reliability import RemoveDoubtful  # noqa: E402
from orangecontrib.orange_gualbe_xnn.core.xnn import K_MODES, LABELS, XNNLearner  # noqa: E402
quita = [RemoveDoubtful(9, (2, 3), .5)(t) for t in (base, al_reves, barajadas)]
check(len({len(q) for q in quita}) == 1 and (quita[0].Y == quita[1].Y).all() and (quita[0].Y == quita[2].Y).all(),
      "el Preprocessor quita las mismas filas (quedan %d)" % len(quita[0]))
for etiqueta in LABELS:
    for modo in K_MODES:
        p = [XNNLearner(etiqueta, 5, modo, 12)(t[:300])(t[300:]) for t in (base, al_reves, barajadas)]
        q = [XNNLearner(etiqueta, 5, modo, 12)(t[:300])(t[300:], 1) for t in (base, al_reves, barajadas)]
        check(np.allclose(q[0], q[1], atol=1e-9) and np.allclose(q[0], q[2], atol=1e-9)
              and (p[0] == p[1]).all() and (p[0] == p[2]).all(), "XNN %s, %s: igual" % (etiqueta, modo))
e = Space(base)
z, _ = nb._unique_rows(e.encode(base.X))
entera, perezosa = nb.near(e, z, z, 12), nb.near(e, z, z, 12, most=100)
check(isinstance(perezosa, nb.Lazy), "si no cabe, no se guarda")
q = np.array([5, 0, 5, 31])
a, b = entera.take(q), perezosa.take(q)
check(all(np.array_equal(getattr(a, k), getattr(b, k)) for k in ("at", "first", "cut")) and np.allclose(a.dist, b.dist)
      and all(set(a.idx[a.cut[g]:a.cut[g + 1]]) == set(b.idx[b.cut[g]:b.cut[g + 1]]) for g in range(len(a.dist))),
      "y al pedirlo sale lo mismo")
limite, nb.MOST_SITES = nb.MOST_SITES, 100
nb.near.__defaults__ = nb.near.__defaults__[:-1] + (100,)
bien = Study(base, 9).neighbors(9)
nb.CACHE.clear()
parecido(Study(base, 9).neighbors(9), bien, "el perfil, también", 1e-12)
nb.MOST_SITES = limite
nb.near.__defaults__ = nb.near.__defaults__[:-1] + (limite,)
nb.CACHE.clear()

# -- el resultado no depende del orden, ni de las unidades
iris = Table("iris")
for m in METRICS:
    base = Study(iris, 7, m)
    perfil = base.neighbors(7)
    orden = rng.permutation(150)
    parecido(Study(iris[orden], 7, m).neighbors(7), perfil[orden], "%s: igual al desordenar las filas" % m, 1e-12)
    if m != "cosine":
        otra = iris.copy()
        with otra.unlocked():
            otra.X[:, 2] *= 1000
        parecido(Study(otra, 7, m).neighbors(7), perfil, "%s: igual en otras unidades" % m, 1e-12)

# -- datos raros
nan = np.nan
raro = np.c_[np.full(6, 3.), np.full(6, nan), [1, 2, nan, 4, 5, 6]]
e = Space(tabla(raro))
check(e.names == ["x2"], "ni las constantes ni las columnas vacías cuentan")
check(np.isfinite(e.encode(raro)).all(), "los huecos se rellenan")
lanza(LocalizedError, lambda: Space(tabla(raro[:, :2])), "sin variables que sirvan, lo dice", "No variable")
disperso = Table.from_numpy(iris.domain, sp.csr_matrix(iris.X), iris.Y)
parecido(Study(disperso, 5).neighbors(5), Study(iris, 5).neighbors(5), "tabla dispersa")
parecido(Space(iris).encode(iris.X[3:5]), Space(iris).encode(iris.X)[3:5],
         "las filas de entrenamiento, como nuevas, usan la misma escala", 0)
nuevas = tabla(np.array([[0., 0], [1, 1], [0, 2], [1, 0]]), nominales=(0, 1))
e = Space(nuevas[:2])                            # al aprender no salía el valor v2
z = e.encode(nuevas.X)
check(np.isclose(((z[2] - z[0]) ** 2).sum(), 1) and np.isclose(((z[2] - z[1]) ** 2).sum(), 2),
      "un valor que no salía al entrenar es distinto de todos")
e = Space(tabla(np.c_[np.r_[np.zeros(30), 1, 2], rng.normal(size=32)]), scaling="robust")
check(np.isfinite(e.scale).all() and (e.scale > 0).all(), "robusto sin recorrido: desviación típica")
s = e.shares(e.encode([[0, 0]]), e.encode([[3, 1], [0, 0], [0, 5]]))
parecido(s.sum(1), [1, 0, 1], "lo que pone cada variable suma 1, o 0 si son iguales")
check(s[2, 1] == 1, "si solo cambia una, lo pone todo ella")

# -- parar, memoria y dos a la vez
x = rng.normal(size=(12000, 20))
e = Space(tabla(x))
z = e.encode(x)
t0 = time.perf_counter()
lanza(Cancelled, lambda: nb.search(e, z, z, 10, lambda: time.perf_counter() - t0 > .05), "se puede parar")
check(time.perf_counter() - t0 < 2, "y para enseguida (%.2f s)" % (time.perf_counter() - t0))
cache = nb.Cache(1000)
veces = []


def lento(n=50):
    veces.append(1)
    time.sleep(.2)
    return (np.zeros(n),)


hilos = [threading.Thread(target=lambda: cache.get("a", lento)) for _ in range(3)]
[h.start() for h in hilos]
[h.join() for h in hilos]
check(len(veces) == 1, "si varios piden lo mismo a la vez, se calcula una vez")
for i in range(10):
    cache.get(i, lambda: (np.zeros(50),))
check(cache.bytes() <= 1000 and len(cache.items) == 2, "la caché no pasa de su límite")
cache.get("grande", lambda: (np.zeros(5000),))
check("grande" not in cache.items and len(cache.items) == 2, "lo que no cabe no echa a los demás")


def falla():
    raise ValueError("x")


lanza(ValueError, lambda: cache.get("f", falla), "si el cálculo falla, el error llega")
check(cache.get("f", lambda: (np.ones(1),))[0][0] == 1 and not cache.busy, "y se puede volver a pedir")
fin()
