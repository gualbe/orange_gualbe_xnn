# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""El perfil de clase de cada fila: qué probabilidad le da su vecindario a cada clase.

Referencia: Asencio, G., Riquelme, J. C., Aguilar-Ruiz, J. S. y Ferrer, F. J. (2003), Extendiendo la
semántica de los datos en aprendizaje supervisado: cambiar la etiqueta por un punto entre las clases
(los *puntos base*), según lo cerca que estén los enemigos. Ese punto es una mezcla de los puntos
base, y sus pesos son una probabilidad por clase, así que aquí se guarda el vector de probabilidades y
el punto sale de él.

* ``neighbors``: la parte de los k vecinos que es de cada clase.
* ``geometric``: con la fila más cercana de cada clase, a distancia d_c: p_c proporcional a 1/d_c.
  Con dos clases es el punto del artículo con las distancias relativas, d_enemigo / (d_amigo +
  d_enemigo), y con más, lo mismo entre cada dos clases. No mira la clase de la propia fila.
* ``blended``: una parte de la etiqueta y otra de los vecinos. La única que la mira.

Tipos de fila: Napierala, K. y Stefanowski, J. (2016). Types of minority class examples and their
influence on learning classifiers from imbalanced data. J. Intell. Inf. Syst. 46, 563-597.
"""
import copy

import numpy as np

from ..i18n import LocalizedError
from .neighbors import _Dense, UNIFORM, Both, Index, share, sweep
from .space import EUCLIDEAN, STD, Space, dense

NEIGHBORS, GEOMETRIC, BLENDED = FORMS = ("neighbors", "geometric", "blended")
SAFE, BORDERLINE, RARE, OUTLIER = range(4)
#: En las tablas, siempre en inglés
TYPES = ("Safe", "Borderline", "Rare", "Outlier")
#: Parte mínima de vecinos de su clase (sin llegar) para ser segura, de frontera o rara
CUTS = (.7, .3, .1)


# -- geometría del artículo --------------------------------------------------------------

def base_points(n):
    """Los ``n`` puntos base, a distancia 1 entre sí (ecuaciones 1 a 3 del artículo)."""
    b = np.zeros((n, max(n - 1, 1)))
    if n > 1:
        b[1, 0] = 1
    for i in range(2, n):
        v = b[:i].mean(axis=0)
        b[i] = v
        b[i, i - 1] = np.sqrt(1 - (v[:i - 1] ** 2).sum())
    return b


def positions(p):
    """El punto de cada perfil entre los puntos base."""
    return p @ base_points(p.shape[1])


def base_distances(p):
    """Distancia de cada perfil a cada punto base: ((Σp² - 2p_c + 1) / 2)^½."""
    return np.sqrt(np.maximum(((p ** 2).sum(axis=1, keepdims=True) - 2 * p + 1) / 2, 0))


def paper_profile(enemy, own, farther=False):
    """El punto F del artículo (ecuaciones 4 a 7), como probabilidades.

    ``enemy``: distancia, de 0 a 1, al enemigo más cercano de cada clase. Con ``farther`` se usa la
    ecuación 6 tal como está escrita, que da más peso al enemigo más lejano."""
    enemy = np.asarray(enemy, float)
    a = enemy.copy() if farther else 1 - enemy
    a[own] = 0
    a = a / a.sum() if a.sum() > 0 else a
    p = a * (1 - enemy) / 2
    p[own] = 0
    p[own] = 1 - p.sum()
    return p


def geometric(near):
    """Perfil a partir de la distancia a la fila más cercana de cada clase (última dimensión)."""
    zero = near <= 0
    w = np.where(zero.any(axis=-1, keepdims=True), zero, 1 / np.where(near > 0, near, 1))
    total = w.sum(axis=-1, keepdims=True)
    return np.divide(w, total, out=np.full_like(w, np.nan, dtype=float), where=total > 0)


def nearest_to(near3, own):
    """De las tres filas más cercanas de cada clase, la primera que no es la propia fila."""
    out = near3[:, :, 0].copy()
    r = np.arange(len(out))
    mine = own >= 0
    out[r[mine], own[mine]] = near3[r[mine], own[mine], 1]
    return out


# -- medias sin la propia fila -----------------------------------------------------------

def cells(index, total, found, row, values):
    """``(filas, sumas)`` de cada sitio de ``found``, quitando la fila ``row`` de cada consulta (−1:
    ninguna).

    ``total``: ``index.total(values)``."""
    n, sums = index.size[found.idx], total[found.idx]
    row = row[found.site_query()]
    mine = np.flatnonzero(row >= 0)
    mine = mine[index.of_row[row[mine]] == found.idx[mine]]
    n[mine] -= 1
    sums[mine] -= values[row[mine]]
    return n, sums


def one_hot(y, classes):
    out = np.zeros((len(y), classes))
    ok = np.isfinite(y)
    out[np.flatnonzero(ok), y[ok].astype(int)] = 1
    return out


class Study:
    """Las filas de una tabla con sus vecinos.

    Las filas con clase son el entrenamiento; las que no la tienen se miran como nuevas. Sin clase
    (o con ``use_class=False``), todas son del entrenamiento.
    """

    def __init__(self, table, k, metric=EUCLIDEAN, scaling=STD, use_class=True, should_stop=None,
                 progress=None, new=None, space=None):
        """``new``: máscara de las filas que se miran como nuevas aunque tengan clase.
        ``space``: la distancia ya aprendida, si no se quiere aprender de estas filas."""
        var = table.domain.class_var if use_class else None
        self.discrete = var is not None and var.is_discrete
        self.classes = len(var.values) if self.discrete else 0
        self.y = np.full(len(table), np.nan) if var is None else np.array(table.Y, float)
        self.ids = np.asarray(table.ids)
        self.trained = np.arange(len(table)) if var is None else np.flatnonzero(np.isfinite(self.y))
        if new is not None:
            self.trained = self.trained[~new[self.trained]]
        if len(table) < 2 or var is None and len(self.trained) < 2:
            raise LocalizedError("At least 2 rows are needed.")
        if len(self.trained) < 2:
            raise LocalizedError("At least 2 rows with a class are needed.")
        self.space = space or Space(table[self.trained], metric, scaling)
        x = dense(table.X)
        self.x = self.space.encode(x)
        self.index = Index(self.space, self.x[self.trained])
        #: fila del índice de cada fila de la tabla, o −1 si es nueva
        self.row = np.full(len(table), -1)
        self.row[self.trained] = np.arange(len(self.trained))
        self.near = self.index.table(k + 2, should_stop, progress)
        #: qué consulta de ``near`` es cada fila
        self.at = np.empty(len(table), int)
        self.at[self.trained] = self.index.of_row
        new = self.new = np.flatnonzero(self.row < 0)
        if len(new):
            late, of_row = self.index.query(self.x[new], k + 2, should_stop)
            self.at[new] = len(self.near) + of_row
            self.near = Both(self.near, late)
        #: la clase de las filas del índice
        self.labels = self.y[self.trained]
        self.h = one_hot(self.labels, self.classes) if self.discrete else None

    def __len__(self):
        return len(self.row)

    def others(self, x, k, should_stop=None):
        """Lo mismo para otras filas, todas nuevas, con los mismos vecinos posibles. ``x``: sus
        variables, tal como están en la tabla."""
        out = copy.copy(self)
        out.x = self.space.encode(x)
        out.near, out.at = self.index.query(out.x, k + 2, should_stop)
        out.y, out.row = np.full(len(out.x), np.nan), np.full(len(out.x), -1)
        out.trained, out.new = np.zeros(0, int), np.arange(len(out.x))
        return out

    def against(self, rest, k, should_stop=None):
        """Las filas del entrenamiento que no están en ``rest`` (máscara), medidas solo con las que
        sí: como si fueran nuevas."""
        out, mine = copy.copy(self), self.trained[~rest]
        out.index = Index(self.space, self.x[self.trained[rest]])
        out.labels, out.h = self.labels[rest], None if self.h is None else self.h[rest]
        out.x, out.ids = self.x[mine], self.ids[mine]
        out.near, out.at = out.index.query(out.x, k + 2, should_stop)
        out.y, out.row = np.full(len(mine), np.nan), np.full(len(mine), -1)
        out.trained, out.new = np.zeros(0, int), np.arange(len(mine))
        return out

    def average(self, values, k, weights=UNIFORM):
        """La media de ``values`` (una fila por fila del índice) en los k vecinos de cada fila."""
        total = self.index.total(values)
        out = np.empty((len(self), values.shape[1]))
        step = self.near.step(values.shape[1])
        for a in range(0, len(self), step):
            s = slice(a, a + step)
            found = self.near.take(self.at[s])
            mean, d, n = found.pool(*cells(self.index, total, found, self.row[s], values))
            out[s] = sweep(mean, d, n, [k], weights)[:, 0]
        return out

    def neighbors(self, k, weights=UNIFORM, h=None):
        return self.average(self.h if h is None else h, k, weights)

    def nearest(self, y=None, should_stop=None, progress=None):
        """Distancia de cada fila a la más cercana de cada clase, sin contarse a sí misma."""
        y = self.labels if y is None else y
        out = np.empty((len(self), self.classes))
        if len(self.trained):
            near = self.index.by_class(y, self.classes, None, should_stop, progress)
            out[self.trained] = nearest_to(near[self.index.of_row], y.astype(int))
        if len(self.new):
            out[self.new] = self.index.by_class(y, self.classes, self.x[self.new],
                                                should_stop)[:, :, 0]
        return out

    def profile(self, form, k, weights=UNIFORM, label_weight=.5, should_stop=None, progress=None):
        """El perfil de cada fila: (filas, clases), con cada fila sumando 1."""
        if form == GEOMETRIC:
            return geometric(self.nearest(None, should_stop, progress))
        if form not in FORMS:
            raise ValueError(form)
        p = self.neighbors(k, weights)
        if form == BLENDED:
            t = self.trained
            p[t] = label_weight * self.h + (1 - label_weight) * p[t]
        return p

    def by_chance(self, form, k, weights=UNIFORM, label_weight=.5, should_stop=None):
        """Lo que el perfil daría de media a la clase propia si las clases no tuvieran que ver con
        las variables (barajadas)."""
        y, n = self.y[self.trained].astype(int), len(self.trained)
        count = np.bincount(y, minlength=self.classes)
        if form != GEOMETRIC:
            # cada vecino es de la misma clase con probabilidad (n_c - 1) / (n - 1), pese lo que pese
            p = (count / n * (count - 1) / (n - 1)).sum()
            return label_weight + (1 - label_weight) * p if form == BLENDED else p
        rng, out = np.random.default_rng(0), []
        for _ in range(1 if n > 2000 else 5):
            shuffled = rng.permutation(y)
            near = self.index.by_class(shuffled.astype(float), self.classes, None, should_stop)
            p = geometric(nearest_to(near[self.index.of_row], shuffled))
            out.append(p[np.arange(n), shuffled].mean())
        return float(np.mean(out))

    def own_share(self, k, y=None):
        """Parte de los k vecinos que es de la clase propia; NaN en las filas sin clase."""
        h = self.h if y is None else one_hot(y, self.classes)
        own = self.y if y is None else self._spread(y)
        p = self.neighbors(k, UNIFORM, h)
        out = np.full(len(self), np.nan)
        ok = np.isfinite(own)
        out[ok] = p[np.flatnonzero(ok), own[ok].astype(int)]
        return out

    def _spread(self, y):
        out = np.full(len(self), np.nan)
        out[self.trained] = y
        return out

    def distances(self, i):
        """Distancia de la fila ``i`` a cada una de las del índice: infinito consigo misma."""
        d = _Dense(self.space, self.index.points).distances(self.x[i:i + 1])[0]
        d = self.space.finish(d)[self.index.of_row]
        if self.row[i] >= 0:
            d[self.row[i]] = np.inf
        return d

    def reach(self, k):
        """Lo lejos que está el vecino número ``k`` de cada fila: lo apartada que vive."""
        out, one = np.empty(len(self)), np.zeros((len(self.index.points), 1))
        step = self.near.step()
        for a in range(0, len(self), step):
            s = slice(a, a + step)
            found = self.near.take(self.at[s])
            _, d, n = found.pool(*cells(self.index, one, found, self.row[s], one[self.index.of_row]))
            enough = np.cumsum(n, axis=1) >= min(k, len(self.index) - 1)
            at = np.where(enough.any(axis=1), enough.argmax(axis=1), (n > 0).sum(axis=1) - 1)
            out[s] = d[np.arange(len(d)), at]
        return out

    def hood(self, i, k, weights=UNIFORM):
        """Los vecinos de la fila ``i``, uno por uno: ``(filas de la tabla, distancia, voto)``.

        Los que empatan en el último sitio salen todos, con el voto repartido."""
        found = self.near.take(self.at[i:i + 1])
        zero = np.zeros((len(self.index.points), 1))
        _, d, n = found.pool(*cells(self.index, zero, found, self.row[i:i + 1],
                                    zero[self.index.of_row]))
        votes = share(d, n, k, weights)[0]
        d, n = d[0], n[0]
        rows, dist, vote = [], [], []
        # con pesos, los que están más lejos que uno idéntico son vecinos aunque no voten
        for g in np.flatnonzero((np.cumsum(n) - n < k) & (n > 0)):
            points = found.idx[found.cut[g]:found.cut[g + 1]]
            here = np.flatnonzero(np.isin(self.index.of_row, points))
            here = here[here != self.row[i]]
            rows.extend(self.trained[here])
            dist.extend([d[g]] * len(here))
            vote.extend([votes[g] / len(here)] * len(here))
        return np.array(rows, int), np.array(dist, float), np.array(vote, float)


def margins(p, y):
    """Ventaja de la clase propia sobre la mejor de las otras, de −1 a 1. Sin clase, la de la
    primera sobre la segunda."""
    if p.shape[1] < 2:
        return np.ones(len(p))
    s = np.sort(p, axis=1)
    out = s[:, -1] - s[:, -2]
    ok = np.flatnonzero(np.isfinite(y))
    own = y[ok].astype(int)
    rest = p[ok].copy()
    rest[np.arange(len(ok)), own] = -1
    out[ok] = p[ok, own] - rest.max(axis=1)
    return out


def types_of(own):
    """Tipo de cada fila según la parte de sus vecinos que es de su clase (NaN: sin tipo)."""
    own = np.asarray(own, float)
    out = np.full(len(own), np.nan)
    ok = np.isfinite(own)
    # con tolerancia: 0,7 exacto no es seguro aunque el redondeo lo deje en 0,7000000001
    out[ok] = sum((own[ok] <= c + 1e-9).astype(float) for c in CUTS)
    return out
