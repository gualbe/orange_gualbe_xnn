# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""XNN: vecinos que votan con su etiqueta extendida, como un modelo más de Orange.

Un kNN normal cuenta las etiquetas de los k vecinos. En XNN cada vecino vota con una parte de su
etiqueta y otra de lo que dice su propio vecindario (``extended``) o de lo cerca que tiene a cada
clase (``geometric``): uno que está rodeado de otra clase convence menos (Asencio y otros, 2003).
Con clase numérica, el vecino aporta su valor y la media de sus vecinos.

**Elegir k.** Se deja fuera cada fila de entrenamiento y se predice con las demás, para todos los
valores de k con una sola tabla de vecinos. La etiqueta extendida de un vecino puede llevar dentro la
clase de la fila que se ha dejado fuera, así que se vuelve a calcular sin ella; si no, parecería que
acierta más de lo que acierta. Lo comprueba un test, comparando con reentrenar de verdad cada vez.

**Un k para cada fila.** Con el error que cada valor de k tuvo en las filas de entrenamiento que
tiene cerca, suavizado con el de todas. Wettschereck, D. y Dietterich, T. G. (1994). Locally adaptive
nearest neighbor algorithms. NIPS 6, 184-191.
"""
import numpy as np

from Orange.base import Learner, Model

from ..i18n import LocalizedError
from .cancel import check
from .neighbors import TOL, UNIFORM, WEIGHTS, Index, first_rows, sweep, taken
from .profile import cells, geometric, nearest_to, one_hot
from .space import EUCLIDEAN, METRICS, SCALINGS, STD, Space, dense

PLAIN, EXTENDED, GEOMETRIC = LABELS = ("plain", "extended", "geometric")
FIXED, AUTO, ROW = K_MODES = ("fixed", "auto", "row")
#: Con un k por fila: filas cercanas cuyo error se mira, y a cuántas equivale la media de todas
LOCAL, GLOBAL = 25, 15
CHUNK = 1024


class Labels:
    """Lo que vota cada fila de entrenamiento, y lo que votaría si faltara otra."""

    def __init__(self, index, h, kind, own, profile_k, table, should_stop=None, progress=None):
        """``h``: etiquetas (filas, columnas): una columna por clase, o el valor de una clase
        numérica. ``own``: la parte que pone la etiqueta. ``table``: la del propio índice."""
        self.index, self.h, self.kind = index, h, kind
        self.own = 1. if kind == PLAIN else own
        self.k = profile_k
        self.idx, self.dist = table
        self.h_total = index.total(h)
        self.near = None
        self.stop = should_stop
        if self.own >= 1:
            self.s = h
        else:
            if kind == GEOMETRIC:
                self.y = h.argmax(axis=1)
                self.near = index.by_class(self.y.astype(float), h.shape[1], None, should_stop,
                                           progress)
                v = geometric(nearest_to(self.near[index.of_row], self.y))
            else:
                v = self._around(index.of_row, h, None)
            # quien no tiene a nadie alrededor se queda con su etiqueta
            self.s = np.where(np.isnan(v), h, self.own * h + (1 - self.own) * v)
        self.total = index.total(self.s)

    def _around(self, points, value, out):
        """Media de los vecinos de una fila de ``points`` cuya etiqueta es ``value``, sin contarla
        y, si se da ``out``, sin contar tampoco esas filas."""
        result = np.empty((len(points), self.h.shape[1]))
        for a in range(0, len(points), CHUNK * 4):
            check(self.stop)
            s = slice(a, a + CHUNK * 4)
            idx = self.idx[points[s]]
            n, sums = self.index.size[idx], self.h_total[idx]
            hit = idx == points[s][:, None]
            n -= hit
            sums -= hit[..., None] * value[s][:, None, :]
            if out is not None:
                hit = idx == self.index.of_row[out[s]][:, None]
                n -= hit
                sums -= hit[..., None] * self.h[out[s]][:, None, :]
            n = np.maximum(n, 0)
            result[s] = sweep(sums / np.maximum(n, 1)[..., None], self.dist[points[s]], n,
                              [self.k], UNIFORM)[:, 0]
        return result

    def radius(self):
        """Hasta qué distancia de cada punto llegan los vecinos que forman su etiqueta."""
        if self.kind == GEOMETRIC:
            # la primera fila de cada clase que no es la propia, o la segunda: por exceso
            return np.where(np.isfinite(self.near[:, :, 1]), self.near[:, :, 1],
                            np.inf).max(axis=1)
        n = self.index.size[self.idx]
        n = n - (self.idx == np.arange(len(self.idx))[:, None])
        used = taken(n, self.k) > 0
        full = n.sum(axis=1) >= self.k
        return np.where(full, np.where(used, self.dist, 0).max(axis=1), np.inf)

    def without(self, rows, idx, dist):
        """``(medias, filas)`` de cada sitio de ``idx`` como si las filas ``rows`` no existieran:
        ni votan ni han influido en lo que votan las demás."""
        c, n = cells(self.index, self.total, idx, rows, self.s)
        if self.own >= 1:
            return c, n
        near = dist <= self._radius[idx] * (1 + TOL) + 1e-300
        i, j = np.nonzero(near & (n > 0))
        if len(i):
            c[i, j] = self._again(rows[i], idx[i, j], n[i, j], dist[i, j])
        return c, n

    @property
    def _radius(self):
        if not hasattr(self, "_reach"):
            self._reach = self.radius()
        return self._reach

    def _again(self, rows, points, n, d):
        """Lo que votan de media las ``n`` filas de cada punto si falta la fila de al lado."""
        same = self.index.of_row[rows] == points
        mean = (self.h_total[points] - same[:, None] * self.h[rows]) / n[:, None]
        if self.kind != GEOMETRIC:
            # la etiqueta de la fila que mira solo se resta en su propio punto, y ahí todo es
            # lineal: vale con restar la media de las que hay
            v = self._around(points, mean, rows)
        else:
            v = np.zeros(mean.shape)
            y = self.y[rows]
            for c in range(self.h.shape[1]):       # según la clase de la fila que mira
                part = mean[:, c]
                at = np.flatnonzero(part > 1e-12)
                if not len(at):
                    continue
                near = self.near[points[at]].copy()
                near[:, c] = np.c_[near[:, c, 1:], np.full(len(at), np.inf)]     # sin ella misma
                r, gone = np.arange(len(at)), y[at]
                first = near[r, gone, 0]
                out = d[at] <= first * (1 + TOL) + 1e-300
                near[r, gone, 0] = np.where(out, near[r, gone, 1], first)
                v[at] += part[at, None] * np.nan_to_num(geometric(near[:, :, 0]))
            v[v.sum(axis=1) <= 0] = np.nan
        return np.where(np.isnan(v), mean, self.own * mean + (1 - self.own) * v)


class Curve:
    """Lo que habría pasado con cada k, dejando fuera cada fila de entrenamiento."""

    def __init__(self, ks, quadratic, second):
        self.ks = ks
        #: Clase discreta: error cuadrático de las probabilidades (Brier) y acierto.
        #: Numérica: error cuadrático y absoluto. (filas, valores de k)
        self.quadratic, self.second = quadratic, second

    def mean(self, which="quadratic"):
        return getattr(self, which).mean(axis=0)

    def best(self, highest=False, which="quadratic"):
        v = self.mean(which)
        v = -v if highest else v
        return int(self.ks[np.flatnonzero(v <= v.min() + 1e-12 * (1 + abs(v.min())))[0]])


def leave_one_out(labels, k_max, weights, discrete, should_stop=None, progress=None):
    """La curva de k de unas etiquetas, con cada fila de entrenamiento predicha sin ella."""
    index, h = labels.index, labels.h
    m = len(index)
    ks = np.arange(1, max(min(k_max, m - 1), 1) + 1)
    first, second = np.empty((m, len(ks)), np.float32), np.empty((m, len(ks)), np.float32)
    rest = (h.sum(axis=0) - h) / max(m - 1, 1)      # si no hay vecinos: la media de las demás
    step = max(64, min(CHUNK, 60_000_000 // (labels.idx.shape[1] * h.shape[1] * 8)))
    for a in range(0, m, step):
        check(should_stop)
        rows = np.arange(a, min(a + step, m))
        p = index.of_row[rows]
        c, n = labels.without(rows, labels.idx[p], labels.dist[p])
        out = sweep(c, labels.dist[p], n, ks, weights)
        out = np.where(np.isnan(out), rest[rows][:, None, :], out)
        error = out - h[rows][:, None, :]
        first[rows] = (error ** 2).sum(axis=2)
        if discrete:
            top = out >= out.max(axis=2, keepdims=True) - 1e-9
            hit = (top * h[rows][:, None, :]).sum(axis=2)
            second[rows] = hit / top.sum(axis=2)     # un empate a dos es medio acierto
        else:
            second[rows] = np.abs(error[:, :, 0])
        if progress is not None:
            progress(rows[-1] / m)
    return Curve(ks, first, second)


class XNNModel(Model):
    """Guarda los puntos de entrenamiento, lo que vota cada uno y cómo medir la distancia."""

    def __init__(self, domain, index, labels, discrete, k, weights, errors=None):
        super().__init__(domain)
        self.index, self.discrete, self.k, self.weights = index, discrete, k, weights
        self.votes = labels.total / index.size[:, None]
        self.counts = labels.h_total if discrete else None
        self.prior = labels.h.mean(axis=0)
        #: con un k por fila, el error medio de cada k en cada punto y en todos
        self.errors = None if errors is None else (
            index.total(errors.astype(float)) / index.size[:, None], errors.mean(axis=0))

    def data_to_model_domain(self, data, *args, **kwargs):
        """Orange da por iguales dos nominales con los valores en otro orden, y no las convierte."""
        mine = {v.name: v.values for v in self.original_domain.attributes if v.is_discrete}
        if any(v.is_discrete and mine.get(v.name, v.values) != v.values
               for v in data.domain.attributes):
            data = data.transform(self.original_domain)
        return super().data_to_model_domain(data, *args, **kwargs)

    def choose(self, idx, dist):
        """El k de cada fila nueva."""
        near, overall = self.errors
        n = self.index.size[idx]
        out = np.empty(len(idx), int)
        for a in range(0, len(idx), CHUNK):
            s = slice(a, a + CHUNK)
            local = sweep(near[idx[s]], dist[s], n[s], [LOCAL], UNIFORM)[:, 0]
            score = LOCAL * local + GLOBAL * overall
            low = score.min(axis=1, keepdims=True)
            out[s] = (score <= low * (1 + 1e-9) + 1e-12).argmax(axis=1) + 1
        return out

    def look(self, x, should_stop=None):
        """``(k, resultado)`` de cada fila: las probabilidades de cada clase o el valor."""
        most = self.k if self.errors is None else max(len(self.errors[1]), LOCAL)
        idx, dist = self.index.query(self.index.space.encode(x), most, should_stop)
        k = np.full(len(idx), self.k) if self.errors is None else self.choose(idx, dist)
        out = np.empty((len(idx), self.votes.shape[1]))
        for a in range(0, len(idx), CHUNK * 4):
            s = slice(a, a + CHUNK * 4)
            out[s] = sweep(self.votes[idx[s]], dist[s], self.index.size[idx[s]], k[s, None],
                           self.weights)[:, 0]
        out = np.where(np.isnan(out), self.prior, out)
        if self.discrete:
            out = np.clip(out, 0, 1)
            out /= out.sum(axis=1, keepdims=True)
        return k, out, idx

    def predict(self, x):
        _, out, idx = self.look(x)
        if not self.discrete:
            return out[:, 0]
        return self.decide(out, idx).astype(float), out

    def predict_storage(self, data):
        return self.predict(data.X)

    def decide(self, p, idx):
        """La clase más probable. Un empate es de la que tenga la fila más cercana; si sigue, de la
        que tenga más filas ahí, y luego de la más frecuente: no depende del orden de las clases."""
        tied = p >= p.max(axis=1, keepdims=True) - 1e-9
        out = p.argmax(axis=1)
        rows = np.flatnonzero(tied.sum(axis=1) > 1)
        if len(rows):
            n = self.counts[idx[rows]]              # (filas, sitios, clases)
            present = n > .5
            first = np.where(present.any(axis=1), present.argmax(axis=1), n.shape[1])
            there = np.take_along_axis(n, np.minimum(first, n.shape[1] - 1)[:, None], axis=1)[:, 0]
            left = tied[rows]
            for key in (-first.astype(float), there, np.broadcast_to(self.prior, left.shape)):
                v = np.where(left, key, -np.inf)
                left = v == v.max(axis=1, keepdims=True)
            out[rows] = left.argmax(axis=1)
        return out


class XNNLearner(Learner):
    """kNN con etiqueta normal, extendida o geométrica.

    label: "plain", "extended" o "geometric" (con clase numérica, esta última es la extendida).
    own: qué parte del voto pone la etiqueta del vecino; el resto, su vecindario.
    profile_k: cuántos vecinos forman la etiqueta extendida.
    k_mode: "fixed" (``k``), "auto" (el mejor hasta ``k_max``, dejando uno fuera) o "row" (uno para
    cada fila nueva). ``choose_by``: "quadratic", por las probabilidades, o "accuracy".
    """

    name = "XNN"
    __returns__ = XNNModel
    preprocessors = ()

    def __init__(self, label=EXTENDED, k=5, k_mode=FIXED, k_max=30, weights=UNIFORM, own=.5,
                 profile_k=10, metric=EUCLIDEAN, scaling=STD, choose_by="quadratic",
                 preprocessors=None):
        super().__init__(preprocessors=preprocessors)
        for value, options in ((label, LABELS), (k_mode, K_MODES), (weights, WEIGHTS),
                               (metric, METRICS), (scaling, SCALINGS),
                               (choose_by, ("quadratic", "accuracy"))):
            if value not in options:
                raise ValueError(value)
        if min(k, k_max, profile_k) < 1 or not 0 <= own <= 1:
            raise ValueError("k, k_max, profile_k, own")
        self.label, self.k, self.k_mode, self.k_max = label, int(k), k_mode, int(k_max)
        self.weights, self.own, self.profile_k = weights, float(own), int(profile_k)
        self.metric, self.scaling, self.choose_by = metric, scaling, choose_by

    def incompatibility_reason(self, domain):
        if domain.class_var is None:
            return LocalizedError("The data need one target variable.").text()
        return None

    def fit_storage(self, data):
        return self.fit_rows(data)

    def fit_rows(self, data, should_stop=None, progress=None):
        return Training(self, data, should_stop, progress).model()

    def watched(self, should_stop=None, progress=None):
        """Una copia que se puede parar y que guarda en ``training`` su último entrenamiento."""
        return _Watched(self, should_stop, progress)


class _Watched(XNNLearner):
    def __init__(self, learner, should_stop, progress):
        super().__init__()
        self.__dict__.update(learner.__dict__)
        self.training, self.hooks = None, (should_stop, progress)

    def fit_storage(self, data):
        self.training = Training(self, data, *self.hooks)
        return self.training.model()


class Training:
    """El entrenamiento por pasos, para que el widget enseñe también las curvas."""

    def __init__(self, learner, data, should_stop=None, progress=None):
        var = data.domain.class_var
        if var is None:
            raise LocalizedError("The data need one target variable.")
        self.o, self.domain, self.stop = learner, data.domain, should_stop
        self.progress = progress or (lambda v: None)
        y = np.array(data.Y, float).ravel()
        known = np.isfinite(y)
        self.left_out = int((~known).sum())
        if known.sum() < 2:
            raise LocalizedError("At least 2 rows with a class are needed.")
        if not known.all():
            data = data[known]
        self.y, self.discrete = y[known], var.is_discrete
        x = dense(data.X)
        self.space = Space(data, learner.metric, learner.scaling)
        self.index = Index(self.space, self.space.encode(x))
        self.h = one_hot(self.y, len(var.values)) if self.discrete else self.y[:, None]
        kind = learner.label
        self.kind = EXTENDED if kind == GEOMETRIC and not self.discrete else kind
        self.table = self.index.table(
            max(learner.k if learner.k_mode == FIXED else learner.k_max, learner.profile_k) + 3,
            should_stop, lambda v: self.progress(.4 * v))
        self.labels = Labels(self.index, self.h, self.kind, learner.own, learner.profile_k,
                             self.table, should_stop, lambda v: self.progress(.4 + .2 * v))
        self._curve = None

    def curve(self, k_max=None):
        if self._curve is None:
            self._curve = leave_one_out(
                self.labels, min(k_max or self.o.k_max, self._most()), self.o.weights,
                self.discrete, self.stop, lambda v: self.progress(.6 + .3 * v))
        return self._curve

    def _most(self):
        """Con la tabla que hay, hasta qué k se puede llegar."""
        wide, points = self.table[0].shape[1], len(self.index.points)
        return len(self.index) if wide == points else wide - 2

    def plain_curve(self, k_max=None):
        """La del kNN normal, con los mismos vecinos."""
        if self.kind == PLAIN:
            return self.curve(k_max)
        labels = Labels(self.index, self.h, PLAIN, 1, 1, self.table)
        return leave_one_out(labels, min(k_max or self.o.k_max, self._most()), self.o.weights,
                             self.discrete, self.stop, lambda v: self.progress(.9 + .1 * v))

    def model(self):
        o = self.o
        if o.k_mode == FIXED:
            k, errors = min(o.k, len(self.index)), None
        else:
            curve = self.curve()
            by_hits = self.discrete and o.choose_by == "accuracy"
            k = curve.best(by_hits, "second" if by_hits else "quadratic")
            errors = curve.quadratic if o.k_mode == ROW else None
        model = XNNModel(self.domain, self.index, self.labels, self.discrete, k, o.weights, errors)
        self.progress(1)
        return model


__all__ = ["AUTO", "EXTENDED", "FIXED", "GEOMETRIC", "PLAIN", "ROW", "Training", "XNNLearner",
           "XNNModel", "first_rows"]
