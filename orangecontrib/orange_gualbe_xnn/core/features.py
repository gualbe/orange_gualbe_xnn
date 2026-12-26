# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Lo que dice el vecindario de cada fila, como columnas para cualquier modelo.

* ``shares``: la parte de los k vecinos que es de cada clase (con clase numérica, su media y su
  desviación típica).
* ``nearest``: lo cerca que está la fila más próxima de cada clase (el perfil geométrico).
* ``reach``: lo lejos que llega el vecindario, en veces lo normal en el entrenamiento.

**Sin delatar la clase.** Una fila no se cuenta entre sus vecinos. Y eso no basta: si varias filas
tienen los mismos vecinos, al quitarse cada una a sí misma la media que queda dice de qué clase era
la que se ha quitado, y un árbol lo aprende. Pasa con las filas idénticas (titanic: 2.201 filas y 14
distintas) y con las casi iguales, como varias medidas del mismo sujeto. Por eso la tabla se reparte
en ``FOLDS`` partes y cada fila se mide con las de las otras: las que están juntas y en la misma
parte tienen el mismo valor, sea cual sea su clase. Las partes se hacen por clase y, dentro de cada
una, por sitio, para que cada grupo de filas parecidas se reparta entre todas.

No lo tapa del todo: con grupos de pocas filas casi iguales, la parte de cada una deja fuera su clase y
no la de sus gemelas, y algo se nota. Está medido en ``assets/medir_azar.py``: donde no hay nada que
aprender, un árbol saca de las columnas un AUC de 0,56 con parejas y de 0,53 a 0,55 con grupos mayores.

Es lo que se hace al codificar una variable con la clase: Micci-Barreca, D. (2001). A preprocessing
scheme for high-cardinality categorical attributes in classification and prediction problems. ACM
SIGKDD Explorations 3, 27-32; y, con partes, Breiman, L. (1996). Stacked regressions. Machine
Learning 24, 49-64. ``reach`` no mira la clase, así que cuenta todas las filas menos ella.

**Filas nuevas.** Se miden contra las de entrenamiento. Una que ya estaba en ellas (la misma fila de
Orange, con los mismos valores) recibe lo que se calculó sin ella.
"""
import zlib

import numpy as np

from Orange.data import ContinuousVariable, Domain
from Orange.data.util import SharedComputeValue, get_unique_names
from Orange.preprocess.preprocess import Preprocess

from ..i18n import LocalizedError
from .models import same_values
from .neighbors import UNIFORM
from .profile import Study, geometric
from .space import EUCLIDEAN, STD, dense

SHARES, NEAREST, REACH = PARTS = ("shares", "nearest", "reach")


#: Partes en las que se reparte el entrenamiento, y lo lejos que llega un vecindario como mucho
FOLDS, FARTHEST = 5, 1e6


def folds(study):
    """La parte de cada fila del entrenamiento, de 0 a ``FOLDS`` − 1."""
    # la misma fila dos veces (un muestreo con reposición) no puede quedar en dos partes
    ids, first, again = np.unique(study.ids[study.trained], return_index=True, return_inverse=True)
    order = np.lexsort((ids, study.index.of_row[first], study.labels[first]))
    out = np.empty(len(ids), int)
    out[order] = np.arange(len(ids)) % FOLDS
    return out[again.ravel()]


class Neighborhood:
    """Aprende de una tabla y mide las filas de otras. Es lo que comparten las columnas."""

    def __init__(self, table, k=10, parts=PARTS, weights=UNIFORM, metric=EUCLIDEAN, scaling=STD,
                 should_stop=None, progress=None, crossed=True):
        """``crossed=False``: solo ``alone``, para lo que no va a ser una variable de un modelo."""
        progress = progress or (lambda v: None)
        var = table.domain.class_var
        if var is None and not set(parts) - {SHARES, NEAREST}:
            raise LocalizedError("Without a target variable, only how far the neighborhood reaches can be "
                                 "measured.")
        self.domain = Domain(table.domain.attributes)
        self.weights = weights
        self.discrete = var is not None and var.is_discrete
        self.parts = tuple(p for p in PARTS if p in parts and (
            p == REACH or var is not None and (p == SHARES or self.discrete)))
        if not self.parts:
            raise LocalizedError("How near each class is can only be measured with a categorical target.")
        n = len(table) if var is None else int(np.isfinite(np.asarray(table.Y, float)).sum())
        #: con más de la mitad de las filas como vecinas, faltar una delataría su clase
        self.k = max(min(int(k), (n - 1) // 2), 1)
        s = self.study = Study(table, self.k, metric, scaling, should_stop=should_stop,
                               progress=lambda v: progress(.5 * v))
        self.classes = np.unique(s.labels).astype(int) if self.discrete else None
        self.names = self._names(var)
        if var is not None and not self.discrete:
            big = np.abs(s.labels).max() or 1.
            self.center, self.unit = (s.labels / big).mean() * big, (s.labels / big).std() * big or 1.
            self.values = (s.labels - self.center) / self.unit
        self.typical = 1.
        self.typical = float(np.median(s.reach(self.k)[s.trained])) or 1.
        #: cada fila, con todas las demás (``alone``) y con las de las otras partes (``own``)
        self.alone = self.own = self._columns(s, should_stop)
        progress(.6)
        if crossed and var is not None and set(self.parts) - {REACH}:
            self.own = self._crossed(s, should_stop, lambda v: progress(.6 + .4 * v))
        ids, first = np.unique(s.ids, return_index=True)
        self._ids, self._first = ids, first
        self._mark = zlib.crc32(np.ascontiguousarray(self.own).tobytes(), zlib.crc32(
            repr((self.k, self.parts, weights, metric, scaling, len(table))).encode()))

    def __eq__(self, other):
        return type(self) is type(other) and self._mark == other._mark and self.domain == other.domain

    def __hash__(self):
        return hash(self._mark)

    def _names(self, var):
        out = []
        for part in self.parts:
            if part == REACH:
                out.append("XNN Reach")
            elif not self.discrete:
                out += ["XNN Mean", "XNN Spread"]
            else:
                form = "XNN p(%s)" if part == SHARES else "XNN near(%s)"
                out += [form % var.values[c] for c in self.classes]
        return out

    def _columns(self, s, stop=None, rest=slice(None)):
        """``rest``: las filas de entrenamiento con las que se mide, si no son todas."""
        out = []
        for part in self.parts:
            if part == REACH:
                out.append(np.minimum(s.reach(self.k)[:, None] / self.typical, FARTHEST))
            elif part == NEAREST:
                out.append(geometric(s.nearest(None, stop))[:, self.classes])
            elif self.discrete:
                out.append(s.neighbors(self.k, self.weights)[:, self.classes])
            else:
                v = self.values[rest]
                m = s.average(np.c_[v, v ** 2], self.k, self.weights)
                spread = np.sqrt(np.maximum(m[:, 1] - m[:, 0] ** 2, 0))
                out.append(np.c_[m[:, 0] * self.unit + self.center, spread * self.unit])
        return np.nan_to_num(np.hstack(out))

    def _crossed(self, s, stop, progress):
        out, fold = self.alone.copy(), folds(s)
        labels = [j for j, n in enumerate(self.names) if n != "XNN Reach"]
        for f in range(fold.max() + 1):
            mine = fold == f
            if not mine.all():
                found = self._columns(s.against(~mine, self.k, stop), stop, ~mine)
                out[np.ix_(s.trained[mine], labels)] = found[:, labels]
            progress((f + 1) / FOLDS)
        return out

    def share(self):
        """La parte de sus vecinos que es de la clase de cada fila; NaN sin clase o con otra."""
        s, out = self.study, np.full(len(self.study), np.nan)
        if self.discrete and SHARES in self.parts:
            t = s.trained
            out[t] = self.alone[t, np.searchsorted(self.classes, s.labels.astype(int))]
        return out

    def __call__(self, data, alone=False):
        """Las columnas de las filas de ``data``: (filas, ``names``). ``alone``: las del
        entrenamiento, medidas con todas las demás."""
        data = same_values(data, self.domain)
        x = dense((data if data.domain == self.domain else data.transform(self.domain)).X)
        out = np.empty((len(x), len(self.names)))
        ids = np.asarray(data.ids)
        at = np.minimum(np.searchsorted(self._ids, ids), len(self._ids) - 1)
        mine = self._first[at]
        known = self._ids[at] == ids
        if known.any():
            here = np.flatnonzero(known)
            known[here] = (self.study.space.encode(x[here]) == self.study.x[mine[here]]).all(axis=1)
        out[known] = (self.alone if alone else self.own)[mine[known]]
        if not known.all():
            out[~known] = self._columns(self.study.others(x[~known], self.k))
        return out

    def variables(self, taken=()):
        names = get_unique_names(list(taken), self.names, equal_numbers=False)
        return [ContinuousVariable(n, number_of_decimals=3, compute_value=Column(self, j))
                for j, n in enumerate(names)]

    def extend(self, domain):
        """``domain`` con las columnas nuevas entre las variables."""
        new = self.variables([v.name for v in domain.variables + domain.metas])
        return Domain(domain.attributes + tuple(new), domain.class_vars, domain.metas)


class Column(SharedComputeValue):
    """Una de las columnas: se calculan todas a la vez."""

    def __init__(self, compute_shared, j):
        super().__init__(compute_shared)
        self.j = j

    def compute(self, data, shared_data):
        return shared_data[:, self.j]

    def __eq__(self, other):
        return super().__eq__(other) and self.j == other.j

    def __hash__(self):
        return hash((super().__hash__(), self.j))


class AddNeighborhood(Preprocess):
    """Añade las columnas. Orange lo aplica al entrenamiento de cada modelo y, después, mide las
    filas que hay que predecir contra ese entrenamiento."""

    def __init__(self, k=10, parts=PARTS, weights=UNIFORM, metric=EUCLIDEAN, scaling=STD):
        self.k, self.parts, self.weights = k, tuple(parts), weights
        self.metric, self.scaling = metric, scaling

    def __call__(self, data):
        try:
            found = Neighborhood(data, self.k, self.parts, self.weights, self.metric, self.scaling)
        except LocalizedError:              # nada con lo que medir: se queda como está
            return data
        return data.transform(found.extend(data.domain))

    def __repr__(self):
        return "AddNeighborhood(k=%d, parts=%r)" % (self.k, self.parts)


__all__ = ["AddNeighborhood", "NEAREST", "Neighborhood", "PARTS", "REACH", "SHARES"]
