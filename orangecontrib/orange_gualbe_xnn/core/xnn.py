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
from .neighbors import UNIFORM, WEIGHTS, Index, sweep
from .profile import cells, geometric, nearest_to, one_hot
from .space import EUCLIDEAN, METRICS, SCALINGS, STD, Space, dense

PLAIN, EXTENDED, GEOMETRIC = LABELS = ("plain", "extended", "geometric")
FIXED, AUTO, ROW = K_MODES = ("fixed", "auto", "row")
#: Con un k por fila: filas cercanas cuyo error se mira, y a cuántas equivale la media de todas
LOCAL, GLOBAL = 25, 15
CHUNK = 1024
#: De aquí en adelante, el cuadrado de un error ya no es un número
HUGE = 1e150


class Hoods:
    """La media de los k vecinos de una fila de cada punto, y lo que sería sin otra fila.

    De los vecinos solo hacen falta tres sumas: la de los que entran enteros, la del grupo de
    empatados que se reparte los últimos sitios y la del grupo siguiente, que solo cuenta si al
    quitar una fila queda hueco."""

    def __init__(self, index, near, h, k, should_stop=None):
        self.index, self.h, self.k = index, h, k
        total, m = index.total(h), len(index.points)
        #: filas y suma de los que entran, del grupo del borde y del siguiente
        self.n, self.sums = np.zeros((3, m)), np.zeros((3, m, h.shape[1]))
        #: a qué distancia está el borde, y si la propia fila está en ese grupo
        self.edge, self.own = np.full(m, np.inf), np.zeros(m, bool)
        step = near.step(h.shape[1])
        for a in range(0, m, step):
            check(should_stop)
            at = np.arange(a, min(a + step, m))
            found = near.take(at)
            mean, d, n = found.pool(index.size[found.idx], total[found.idx])
            sums = mean * n[..., None]
            n[:, 0] -= 1                        # la propia fila; su valor se resta luego
            after, r = np.cumsum(n, axis=1), np.arange(len(at))
            full = after[:, -1] >= k
            b = np.where(full, (after >= k).argmax(axis=1), n.shape[1])
            inside = np.arange(n.shape[1]) < b[:, None]
            self.n[0, at] = (n * inside).sum(axis=1)
            self.sums[0, at] = (sums * inside[..., None]).sum(axis=1)
            for g in (1, 2):
                here = np.flatnonzero(b + g - 1 < n.shape[1])
                c = b[here] + g - 1
                self.n[g, at[here]] = n[r[here], c]
                self.sums[g, at[here]] = sums[r[here], c]
            self.edge[at[full]] = d[r[full], b[full]]
            self.own[at] = b == 0

    def mean(self, points, value, out=None, d=None):
        """Media de los vecinos de una fila de cada uno de ``points`` cuya etiqueta es ``value``,
        sin contarla; y, si se da ``out``, sin contar esa fila, que está a distancia ``d``."""
        n, sums = self.n[:, points], self.sums[:, points]
        own = self.own[points]
        sums[0] -= np.where(own, 0, 1)[:, None] * value
        sums[1] -= np.where(own, 1, 0)[:, None] * value
        if out is not None:
            edge = self.edge[points]
            tied = self.index.same(d, edge)
            for g, hit in ((0, (d < edge) & ~tied), (1, tied)):
                n[g] -= hit
                sums[g] -= hit[:, None] * self.h[out]
        first = np.minimum(self.k - n[0], n[1])
        second = np.minimum(self.k - n[0] - first, n[2])
        for g, used in ((1, first), (2, second)):
            sums[g] *= np.divide(used, n[g], out=np.zeros(len(points)), where=n[g] > 0)[:, None]
        total = (n[0] + first + second)[:, None]
        return np.divide(sums.sum(axis=0), total, out=np.full(value.shape, np.nan), where=total > 0)


class Labels:
    """Lo que vota cada fila de entrenamiento, y lo que votaría si faltara otra."""

    def __init__(self, index, h, kind, own, profile_k, near, should_stop=None, progress=None):
        """``h``: etiquetas (filas, columnas): una columna por clase, o el valor de una clase
        numérica. ``own``: la parte que pone la etiqueta. ``near``: la tabla del propio índice."""
        self.index, self.h, self.kind, self.near = index, h, kind, near
        self.own = 1. if kind == PLAIN else own
        self.h_total = index.total(h)
        self.foes = self.hoods = None
        if self.own >= 1:
            self.s = h
        else:
            if kind == GEOMETRIC:
                self.y = h.argmax(axis=1)
                self.foes = index.by_class(self.y.astype(float), h.shape[1], None, should_stop,
                                           progress)
                v = geometric(nearest_to(self.foes[index.of_row], self.y))
                # la primera fila de cada clase que no es la propia, o la segunda: por exceso
                self.radius = self.foes[:, :, 1].max(axis=1)
            else:
                self.hoods = Hoods(index, near, h, profile_k, should_stop)
                v = self.hoods.mean(index.of_row, h)
                self.radius = self.hoods.edge
            # quien no tiene a nadie alrededor se queda con su etiqueta
            self.s = np.where(np.isnan(v), h, self.own * h + (1 - self.own) * v)
        self.total = index.total(self.s)

    def without(self, rows, found):
        """``(medias, distancia, filas)`` de los grupos de vecinos de ``found`` como si las filas
        ``rows`` no existieran: ni votan ni han influido en lo que votan las demás."""
        n, sums = cells(self.index, self.total, found, rows, self.s)
        if self.own < 1:
            d, near = found.site_dist(), self.radius[found.idx]
            i = np.flatnonzero((n > 0) & ((d < near) | self.index.same(d, near)))
            if len(i):
                sums[i] = n[i, None] * self._again(rows[found.site_query()[i]], found.idx[i], n[i],
                                                   d[i])
        return found.pool(n, sums)

    def _again(self, rows, points, n, d):
        """Lo que votan de media las ``n`` filas de cada punto si falta la fila de al lado."""
        same = self.index.of_row[rows] == points
        mean = (self.h_total[points] - same[:, None] * self.h[rows]) / n[:, None]
        if self.kind != GEOMETRIC:
            # la etiqueta de la fila que mira solo se resta en su propio punto, y ahí todo es
            # lineal: vale con restar la media de las que hay
            v = self.hoods.mean(points, mean, rows, d)
        else:
            v = np.zeros(mean.shape)
            y = self.y[rows]
            for c in range(self.h.shape[1]):       # según la clase de la fila que mira
                part = mean[:, c]
                at = np.flatnonzero(part > 1e-12)
                if not len(at):
                    continue
                near = self.foes[points[at]].copy()
                near[:, c] = np.c_[near[:, c, 1:], np.full(len(at), np.inf)]     # sin ella misma
                r, gone = np.arange(len(at)), y[at]
                first = near[r, gone, 0]
                out = (d[at] < first) | self.index.same(d[at], first)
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
    first, second = np.empty((m, len(ks))), np.empty((m, len(ks)))
    rest = (h.sum(axis=0) - h) / max(m - 1, 1)      # si no hay vecinos: la media de las demás
    step = min(CHUNK, labels.near.step(h.shape[1]))
    for a in range(0, m, step):
        check(should_stop)
        rows = np.arange(a, min(a + step, m))
        out = sweep(*labels.without(rows, labels.near.take(index.of_row[rows])), ks, weights)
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

    def choose(self, found):
        """El k de cada fila nueva."""
        each, overall = self.errors
        n = self.index.size[found.idx]
        local = sweep(*found.pool(n, each[found.idx] * n[:, None]), [LOCAL], UNIFORM)[:, 0]
        score = LOCAL * local + GLOBAL * overall
        low = score.min(axis=1, keepdims=True)
        return (score <= low * (1 + 1e-9) + 1e-12).argmax(axis=1) + 1

    def look(self, x, should_stop=None, encoded=False):
        """``(k, resultado, clase)`` de cada fila: las probabilidades de cada clase o el valor.
        ``encoded``: las filas ya vienen en las coordenadas de ``Space``."""
        most = self.k if self.errors is None else max(len(self.errors[1]), LOCAL)
        x = x if encoded else self.index.space.encode(x)
        near, of_row = self.index.query(x, most, should_stop)
        k, best = np.full(len(x), self.k), np.zeros(len(x), int)
        out = np.empty((len(x), self.votes.shape[1]))
        step = min(CHUNK, near.step(out.shape[1] if self.errors is None else most))
        for a in range(0, len(x), step):
            check(should_stop)
            s = slice(a, a + step)
            found = near.take(of_row[s])
            if self.errors is not None:
                k[s] = self.choose(found)
            n = self.index.size[found.idx]
            p = sweep(*found.pool(n, self.votes[found.idx] * n[:, None]), k[s, None],
                      self.weights)[:, 0]
            p = np.where(np.isnan(p), self.prior, p)
            if self.discrete:
                p = np.clip(p, 0, 1)
                p /= p.sum(axis=1, keepdims=True)
                best[s] = self.decide(p, found)
            out[s] = p
        return k, out, best

    def predict(self, x):
        _, out, best = self.look(x)
        return (best.astype(float), out) if self.discrete else out[:, 0]

    def predict_storage(self, data):
        return self.predict(data.X)

    def decide(self, p, found):
        """La clase más probable. Un empate es de la que tenga la fila más cercana; si sigue, de la
        que tenga más filas ahí, y luego de la más frecuente: no depende del orden de las clases."""
        tied = p >= p.max(axis=1, keepdims=True) - 1e-9
        out = p.argmax(axis=1)
        rows = np.flatnonzero(tied.sum(axis=1) > 1)
        if len(rows):
            found = found.take(rows)
            size = self.index.size[found.idx]
            mean, _, n = found.pool(size, self.counts[found.idx])
            n = mean * n[..., None]                 # (filas, grupos, clases)
            present = n > .5
            first = np.where(present.any(axis=1), present.argmax(axis=1), n.shape[1])
            there = np.take_along_axis(n, np.minimum(first, n.shape[1] - 1)[:, None], axis=1)[:, 0]
            left = tied[rows]
            for key in (-first.astype(float), there, np.broadcast_to(self.prior, left.shape)):
                v = np.where(left, key, -np.inf)
                left = v >= v.max(axis=1, keepdims=True) - 1e-9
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
        if not self.discrete and np.abs(self.y).max() > HUGE:
            raise LocalizedError("The values of the target are too large to compute with them.")
        x = dense(data.X)
        self.space = Space(data, learner.metric, learner.scaling)
        self.encoded = self.space.encode(x)
        self.index = Index(self.space, self.encoded)
        self.h = one_hot(self.y, len(var.values)) if self.discrete else self.y[:, None]
        kind = learner.label
        self.kind = EXTENDED if kind == GEOMETRIC and not self.discrete else kind
        most = max(learner.k if learner.k_mode == FIXED else learner.k_max, learner.profile_k) + 3
        self.table = self.index.table(most, should_stop, lambda v: self.progress(.4 * v))
        #: con la tabla que hay, hasta qué k se puede llegar
        self.most = self.index.reaches(most)
        self.labels = Labels(self.index, self.h, self.kind, learner.own, learner.profile_k,
                             self.table, should_stop, lambda v: self.progress(.4 + .2 * v))
        self._curve = None

    def curve(self, k_max=None):
        """La de k, hasta ``k_max`` o hasta donde dé la tabla. Se calcula una vez."""
        if self._curve is None:
            self._curve = leave_one_out(
                self.labels, min(k_max or self.o.k_max, self.most), self.o.weights,
                self.discrete, self.stop, lambda v: self.progress(.6 + .3 * v))
        return self._curve

    def plain_curve(self):
        """La del kNN normal, con los mismos vecinos y los mismos valores de k."""
        if self.kind == PLAIN:
            return self.curve()
        labels = Labels(self.index, self.h, PLAIN, 1, 1, self.table)
        return leave_one_out(labels, len(self.curve().ks), self.o.weights,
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
           "XNNModel"]
