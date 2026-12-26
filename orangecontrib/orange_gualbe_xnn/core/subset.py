# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Qué variables bastan para que los vecinos de una fila digan su clase.

**Mérito.** Cada fila se coloca entre los puntos base según sus k vecinos, sin contarse. El mérito es 1
menos la media del cuadrado de su distancia a la base de su clase: 1 si todas caen en la suya. Ese
cuadrado es la mitad del error de Brier de las probabilidades, así que premia acertar sin exagerar. Con
clase numérica es 1 menos el error cuadrático partido por la varianza.

**Búsqueda.** De una en una, la que más mérito da con las que ya están. Kohavi, R. y John, G. H. (1997).
Wrappers for feature subset selection. Artificial Intelligence 97, 273-324.

**Referencia.** Buscando entre muchas variables siempre sale algo, y más con pocas filas: la misma
búsqueda con las clases barajadas dice cuánto mérito se encuentra donde no hay nada. Con pocas filas el
azar da más tumbos, pero cada vuelta cuesta poco, así que se dan más. Lo encontrado tiene que pasar de lo
que daría una vuelta más, con un 97,5 % de seguridad: la media de las vueltas más t veces su desviación
típica por √(1 + 1/vueltas), que es el límite de predicción de una observación nueva. Y para decir que
unas pocas van mejor que todas, la ventaja tiene que pasar de la que sale así al barajar.

Con muchas filas la búsqueda usa una muestra. La distancia de un conjunto es la suma de lo que pone
cada variable, así que probar una más solo cuesta sumar la suya.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.spatial.distance import cdist
from scipy.stats import t as student

from Orange.data import Domain
from Orange.preprocess.preprocess import Preprocess

from ..i18n import LocalizedError
from .cancel import check
from .neighbors import WORKERS
from .profile import one_hot
from .space import COSINE, EUCLIDEAN, GAP, GOWER, STD, Space, dense

#: Filas de la muestra, candidatas que siguen tras la primera vuelta y pasos sin mejorar
SAMPLE, CANDIDATES, PATIENCE = 1500, 40, 3
#: Vueltas con las clases barajadas, las menos y las más, y seguridad que se pide para fiarse
TIMES, MOST_TIMES, SURE = 3, 30, .975
#: Parte del camino hasta el mérito 1 que hay que hacer para que merezca la pena decirlo
WORTH = .05
#: Un conjunto menor vale si no pierde más que esto
ENOUGH = .002
MOST_KEPT = 600_000_000             # bytes de distancias que se guardan

#: ninguna variable todavía
EMPTY = 0, 0., 0


class Merit:
    """Las filas con las que se busca y lo que pone cada variable en sus distancias."""

    def __init__(self, data, k=10, metric=EUCLIDEAN, scaling=STD, seed=0):
        var = data.domain.class_var
        if var is None:
            raise LocalizedError("The data need one target variable.")
        if metric == COSINE:
            raise ValueError(metric)
        y = np.asarray(data.Y, float).ravel()
        known = np.isfinite(y)
        if known.sum() < 4:
            raise LocalizedError("There are too few rows to compare variables.")
        if not known.all():
            data, y = data[known], y[known]
        self.discrete = var.is_discrete
        if self.discrete and len(np.unique(y)) < 2:
            raise LocalizedError("Rows of at least two classes are needed.")
        if not self.discrete and np.ptp(y) == 0:
            raise LocalizedError("The target always has the same value.")
        self.space = Space(data, metric, scaling)
        x = self.space.encode(dense(data.X))
        self.rows = len(y)
        if self.rows > SAMPLE:                  # la misma muestra sea cual sea el orden
            order = np.lexsort(tuple(x.T[::-1]) + (y,))
            at = (np.arange(SAMPLE) + np.random.default_rng(seed).random(SAMPLE)) * self.rows / SAMPLE
            at = order[at.astype(int)]
            x, y = x[at], y[at]
        self.x, self.y = x, y
        self.names = self.space.names
        self.columns = [np.flatnonzero(self.space.owner == j) for j in range(len(self.names))]
        self.k = max(min(int(k), (len(y) - 1) // 2), 1)
        self.h = self.targets(y)
        self._whole = None
        self._kept, self._most = {}, max(int(MOST_KEPT / (4 * len(y) ** 2)), 1)

    def targets(self, y):
        if self.discrete:
            classes, at = np.unique(y, return_inverse=True)
            return one_hot(at.astype(float), len(classes)).astype(np.float32)
        big = np.abs(y).max() or 1
        y = y / big
        return ((y - y.mean()) / y.std()).astype(np.float32)[:, None]

    def part(self, j):
        """Lo que pone la variable ``j`` en la distancia (al cuadrado, si es euclídea) entre filas, y
        en Gower qué parejas no la conocen."""
        if j in self._kept:
            return self._kept[j]
        v = self.x[:, self.columns[j]]
        gap = (v == GAP).any(axis=1) if self.space.metric == GOWER else None
        d = cdist(v, v, "sqeuclidean" if self.space.kernel == "l2" else "cityblock").astype(np.float32)
        unknown = None
        if gap is not None and gap.any():
            unknown = (gap[:, None] | gap).astype(np.float32)
            d[unknown > 0] = 0
        if len(self._kept) < self._most:
            self._kept[j] = d, unknown
        return d, unknown

    def add(self, state, j):
        """``state`` con una variable más: (suma, variables que faltan en cada pareja, cuántas van)."""
        (d, unknown), (total, missing, n) = self.part(j), state
        if unknown is not None:
            missing = missing + unknown
        return total + d, missing, n + 1

    @staticmethod
    def distances(state):
        """En Gower con huecos, la media de las variables que se conocen en las dos filas."""
        total, missing, n = state
        if missing is EMPTY[1]:
            return total
        return np.where(missing < n, total / np.maximum(n - missing, 1), 1)

    def score(self, d, h=None):
        """El mérito de unas distancias, con los empates repartidos."""
        h, k = self.h if h is None else h, self.k
        d = d.copy()
        np.fill_diagonal(d, np.inf)
        edge = np.partition(d, k - 1, axis=1)[:, k - 1:k]
        slack = 2e-6 * edge + 1e-12
        near = d < edge - slack
        tied = (d <= edge + slack) & ~near
        inside = near.sum(axis=1, keepdims=True)
        p = near.astype(np.float32) @ h + (tied.astype(np.float32) @ h) * (k - inside) \
            / tied.sum(axis=1, keepdims=True)
        loss = ((p / k - h) ** 2).sum(axis=1).mean()
        return 1 - float(loss) / (2 if self.discrete else 1)

    def everything(self, h=None):
        """El mérito de todas las variables."""
        if self._whole is None:
            state = EMPTY
            for j in range(len(self.names)):
                state = self.add(state, j)
            self._whole = self.distances(state)
        return self.score(self._whole, h)


class Path:
    """El camino de una búsqueda: en qué orden han entrado y el mérito de cada paso."""

    def __init__(self):
        self.order, self.merit, self.alone = [], [], None

    def best(self):
        """El conjunto más pequeño que vale casi tanto como el mejor."""
        m = np.array(self.merit)
        return int(np.flatnonzero(m >= m.max() - ENOUGH)[0]) + 1


def search(merit, h=None, most=None, patience=PATIENCE, should_stop=None, progress=None, pool=None):
    if pool is None:
        with ThreadPoolExecutor(WORKERS) as own:
            return search(merit, h, most, patience, should_stop, progress, own)
    out, n = Path(), len(merit.names)
    most = min(most or n, n)
    state, left, since = EMPTY, list(range(n)), 0
    while len(out.order) < most:
        def attempt(j, state=state):
            check(should_stop)
            return merit.score(merit.distances(merit.add(state, j)), h)
        value = np.array(list(pool.map(attempt, left)))
        if out.alone is None:
            out.alone = value
            keep = np.argsort(-value, kind="stable")
        # si empatan, la que más dice sola y luego por su nombre: no por su sitio en la tabla
        i = min(np.flatnonzero(value >= value.max() - 1e-9),
                key=lambda i: (-round(out.alone[left[i]], 9), merit.names[left[i]]))
        j = left[i]
        if len(out.order) == 0:
            left = [int(v) for v in keep[:max(CANDIDATES, most)]]
        left.remove(j)
        since = 0 if not out.merit or value[i] > max(out.merit) + 1e-4 else since + 1
        out.order.append(j)
        out.merit.append(float(value[i]))
        state = merit.add(state, j)
        if progress is not None:
            progress(len(out.order) / most)
        if since >= patience or not left:
            break
    return out


class Subsets:
    """La búsqueda, la misma con las clases barajadas y el mérito de todas las variables."""

    def __init__(self, data, k=10, metric=EUCLIDEAN, scaling=STD, most=None, seed=0, should_stop=None,
                 progress=None):
        progress = progress or (lambda v: None)
        self.merit = m = Merit(data, k, metric, scaling, seed)
        with ThreadPoolExecutor(WORKERS) as pool:
            self.path = search(m, None, most, PATIENCE, should_stop, lambda v: progress(.4 * v), pool)
            self.all = m.everything()
            rng, self.shuffled, self.shuffled_all = np.random.default_rng(seed), [], []
            times = int(np.clip(5e6 / len(m.y) ** 2, TIMES, MOST_TIMES))
            for i in range(times):
                h = m.h[rng.permutation(len(m.h))]
                self.shuffled.append(search(m, h, len(self.path.order), PATIENCE, should_stop,
                                            lambda v, i=i: progress(.4 + .6 * (i + v) / times), pool))
                self.shuffled_all.append(m.everything(h))
        #: contestar siempre lo mismo
        self.dull = 1 - float(((m.h - m.h.mean(axis=0)) ** 2).sum(axis=1).mean()) / (2 if m.discrete else 1)

    def by_chance(self):
        """El mejor mérito encontrado con las clases barajadas, de media."""
        return float(np.mean([max(p.merit) for p in self.shuffled]))

    def needed(self):
        """El mérito desde el que no parece cosa del azar."""
        chance = self.by_chance()
        return max(beyond([max(p.merit) for p in self.shuffled]), chance + WORTH * (1 - chance))

    def believable(self, n):
        """¿Dicen algo las ``n`` primeras variables?"""
        return self.path.merit[n - 1] > self.needed()

    def beats_all(self, n):
        """¿Van mejor que todas juntas, y no solo por haberlas elegido?"""
        lead = [max(p.merit) - v for p, v in zip(self.shuffled, self.shuffled_all)]
        return self.path.merit[n - 1] - self.all > max(beyond(lead), .005)


def beyond(values):
    """De dónde no pasaría una vuelta más, casi seguro."""
    n = len(values)
    return float(np.mean(values) + student.ppf(SURE, n - 1) * np.std(values, ddof=1) * np.sqrt(1 + 1 / n))


class SelectNeighborhoodSubset(Preprocess):
    """Se queda con las variables que elige la búsqueda, hecha solo con el entrenamiento.

    ``size``: cuántas; ``None``, las que hagan falta."""

    def __init__(self, k=10, metric=EUCLIDEAN, scaling=STD, size=None, most=None, seed=0):
        self.k, self.metric, self.scaling = k, metric, scaling
        self.size, self.most, self.seed = size, most, seed

    def __call__(self, data):
        try:
            merit = Merit(data, self.k, self.metric, self.scaling, self.seed)
        except LocalizedError:
            return data
        path = search(merit, None, self.size or self.most, PATIENCE if self.size is None else 10 ** 6)
        names = {merit.names[j] for j in path.order[:self.size or path.best()]}
        d = data.domain
        return data.transform(Domain([a for a in d.attributes if a.name in names], d.class_vars, d.metas))

    def __repr__(self):
        return "SelectNeighborhoodSubset(k=%d, size=%r)" % (self.k, self.size)


__all__ = ["Merit", "SelectNeighborhoodSubset", "Subsets", "search"]
