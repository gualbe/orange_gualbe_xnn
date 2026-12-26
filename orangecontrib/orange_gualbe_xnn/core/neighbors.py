# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""La tabla de vecinos, la misma para todos los widgets.

**Puntos y filas.** Las filas iguales se juntan en un *punto*. La tabla dice, para cada punto, cuáles
son los puntos más cercanos; una fila nunca cuenta como vecina de sí misma, pero sus copias sí.

**Empates.** Dos distancias que solo difieren en el redondeo son la misma. Los puntos a la misma
distancia forman un *grupo*, y la tabla los guarda enteros. Si en el último sitio caben menos filas de
las que tiene su grupo, no se elige ninguna: se lo reparten (con k = 5, cuatro vecinas y tres más a la
misma distancia, cada una de las tres vale 1/3). Así el resultado no depende del orden de las filas,
ni del de las columnas, ni del de los valores de las nominales.

**Cálculo.** Exacto. Con pocas variables, un árbol k-d; con más, todas las distancias por bloques,
repartidos entre hilos, sin guardar nunca la matriz completa.
"""
import hashlib
import os
import threading
from collections import OrderedDict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist

from .cancel import Cancelled, check
from .space import GAP

#: Diferencia relativa por debajo de la cual dos distancias son la misma
TOL = 1e-9
#: Distancias que calcula cada hilo de una vez (16 MB)
CELLS = 2_000_000
#: Vecinos que guarda como mucho una tabla (160 MB). Con más empates que eso, se buscan cada vez
MOST_SITES = 40_000_000
WORKERS = max(1, min(8, (os.cpu_count() or 2) // 2))
#: El árbol gana hasta unas 8 columnas (medido con 20.000 filas)
TREE_COLUMNS, TREE_POINTS = 8, 3000


# -- búsqueda --------------------------------------------------------------------------

def _ties(rows, d, floor):
    """Dónde empieza cada grupo de empatados, con ``rows`` y ``d`` ya ordenados."""
    jump = np.empty(len(d), bool)
    jump[:1] = True
    jump[1:] = (rows[1:] != rows[:-1]) | (d[1:] - d[:-1] > TOL * d[1:] + floor)
    return jump


def _runs(start, length):
    """Los números ``start[i], start[i] + 1, …`` (``length[i]`` de ellos), seguidos."""
    after = np.cumsum(length)
    out = np.arange(after[-1] if len(after) else 0)
    return out + np.repeat(start - (after - length), length)


class Near:
    """Los puntos más cercanos a cada consulta, por grupos de empatados y siempre enteros.

    Los de la consulta q son ``idx[at[q]:at[q + 1]]``; sus grupos, del ``first[q]`` al
    ``first[q + 1]``; el grupo g empieza en ``cut[g]`` y está a distancia ``dist[g]``."""

    def __init__(self, at, idx, first, cut, dist):
        self.at, self.idx, self.first, self.cut, self.dist = at, idx, first, cut, dist

    @classmethod
    def sort(cls, rows, cols, d, count, floor):
        """De unas candidatas ``(consulta, punto, distancia)`` sueltas."""
        order = np.lexsort((d, rows))
        rows, cols, d = rows[order], cols[order], d[order]
        cut = np.flatnonzero(_ties(rows, d, floor))
        # la distancia, la primera del grupo: que no baje al pasar de un vecino a otro
        dist = d[cut]
        steps = np.arange(count + 1)
        return cls(np.searchsorted(rows, steps), cols.astype(np.int32),
                   np.searchsorted(rows[cut], steps), np.append(cut, len(rows)),
                   np.where(dist <= floor, 0, dist))

    @classmethod
    def join(cls, parts):
        if len(parts) == 1:
            return parts[0]
        out = []
        for name, to in (("at", "idx"), ("first", "dist")):
            size = np.cumsum([0] + [len(getattr(p, to)) for p in parts])
            out.append(np.concatenate([getattr(p, name)[:-1] + n for p, n in zip(parts, size)]
                                      + [size[-1:]]))
        size = np.cumsum([0] + [len(p.idx) for p in parts])
        cut = np.concatenate([p.cut[:-1] + n for p, n in zip(parts, size)] + [size[-1:]])
        return cls(out[0], np.concatenate([p.idx for p in parts]), out[1], cut,
                   np.concatenate([p.dist for p in parts]))

    def __len__(self):
        return len(self.at) - 1

    @property
    def nbytes(self):
        return sum(a.nbytes for a in (self.at, self.idx, self.first, self.cut, self.dist))

    def take(self, q):
        """Solo esas consultas, en ese orden (se pueden repetir)."""
        sites, groups = np.diff(self.at)[q], np.diff(self.first)[q]
        g = _runs(self.first[q], groups)
        size = np.diff(self.cut)[g]
        return Near(np.append(0, np.cumsum(sites)), self.idx[_runs(self.at[q], sites)],
                    np.append(0, np.cumsum(groups)), np.append(0, np.cumsum(size)), self.dist[g])

    def step(self, columns=1):
        """Cuántas consultas conviene mirar de una vez."""
        most = 1_500_000 // max(columns, 1) * max(len(self), 1) // max(len(self.idx), 1)
        return int(min(max(most, 64), 4096))

    # -- de quién es cada cosa

    def site_query(self):
        return np.repeat(np.arange(len(self)), np.diff(self.at))

    def site_dist(self):
        return np.repeat(self.dist, np.diff(self.cut))

    def pool(self, n, sums):
        """Junta los sitios en grupos: ``(medias, distancia, filas)`` de cada consulta, en tablas
        (consultas, grupos[, columnas]) con ceros e infinitos donde no hay más grupos.

        ``n`` y ``sums``: filas de cada sitio y suma de sus valores."""
        groups = np.diff(self.first)
        most = int(groups.max(initial=1))
        where = np.repeat(np.arange(len(self)), groups), _runs(np.zeros(len(self), int), groups)
        dist = np.full((len(self), most), np.inf)
        dist[where] = self.dist
        count = np.zeros(dist.shape)
        count[where] = np.add.reduceat(n, self.cut[:-1]) if len(n) else 0
        mean = np.zeros(dist.shape + sums.shape[1:])
        if len(n):
            mean[where] = np.add.reduceat(sums, self.cut[:-1], axis=0)
            mean /= np.where(count > 0, count, 1)[..., None]
        return mean, dist, count


class Lazy:
    """Como ``Near``, pero busca cada vez lo que se le pide: con tantos empates no cabría."""
    nbytes = 0

    def __init__(self, find, queries):
        self.find, self.queries = find, queries

    def __len__(self):
        return len(self.queries)

    def take(self, q):
        return self.find(self.queries[q], None)

    def step(self, columns=1):
        return 256


class Both:
    """Una tabla detrás de otra."""

    def __init__(self, a, b):
        self.a, self.b = a, b

    def __len__(self):
        return len(self.a) + len(self.b)

    def take(self, q):
        late = q >= len(self.a)
        if not late.any():
            return self.a.take(q)
        if late.all():
            return self.b.take(q - len(self.a))
        both = Near.join([self.a.take(q[~late]), self.b.take(q[late] - len(self.a))])
        where = np.empty(len(q), int)
        where[np.r_[np.flatnonzero(~late), np.flatnonzero(late)]] = np.arange(len(q))
        return both.take(where)

    def step(self, columns=1):
        return min(self.a.step(columns), self.b.step(columns))


def _pick(rows, cols, d, count, k, floor):
    """De unas candidatas ``(fila, punto, distancia)``, las ``k`` primeras de cada una de las
    ``count`` filas, por distancia y, si empatan, por número de punto."""
    order = np.lexsort((d, rows))
    rows, cols, d = rows[order], cols[order], d[order]
    jump = _ties(rows, d, floor)
    tie = np.cumsum(jump)
    order = np.lexsort((cols, tie))         # ``tie`` ya crece con la fila
    cols, d = cols[order], d[jump][tie - 1]
    start = np.searchsorted(rows, np.arange(count))
    at = start[:, None] + np.arange(k)
    d = d[at]
    return cols[at].astype(np.int32), np.where(d <= floor, 0, d)


class _Dense:
    """Todas las distancias, por bloques de filas."""

    def __init__(self, space, points):
        self.space, self.points = space, points
        self.metric = "sqeuclidean" if space.kernel == "l2" else "cityblock"
        gaps = points == GAP
        self.gappy = np.unique(space.owner[gaps.any(axis=0)[:len(space.owner)]]) \
            if space.metric == "gower" else ()

    def distances(self, q):
        if self.space.metric == "gower" and (len(self.gappy) or (q == GAP).any()):
            return self._gower(q)
        d = cdist(q, self.points, self.metric)
        return np.sqrt(d, out=d) if self.metric == "sqeuclidean" else d

    def _gower(self, q):
        """Con huecos: la media de las variables que se conocen en las dos filas."""
        owner, p = self.space.owner, self.points
        gap_q, gap_p = q == GAP, p == GAP
        partial = np.zeros(owner[-1] + 1, bool)
        partial[owner[gap_q.any(axis=0) | gap_p.any(axis=0)]] = True
        whole = ~partial[owner]
        d = cdist(q[:, whole], p[:, whole], "cityblock") if whole.any() \
            else np.zeros((len(q), len(p)))
        known = np.full(d.shape, float((~partial).sum()))
        for v in np.flatnonzero(partial):
            cols = np.flatnonzero(owner == v)
            both = ~gap_q[:, cols[0], None] & ~gap_p[None, :, cols[0]]
            part = cdist(np.where(gap_q[:, cols], 0, q[:, cols]),
                         np.where(gap_p[:, cols], 0, p[:, cols]), "cityblock")
            d += part * both
            known += both
        # sin ninguna variable en común no se sabe: lo más lejos posible
        return np.where(known > 0, d / np.maximum(known, 1), 1.) * len(partial)

    def candidates(self, q, k, floor):
        """``(consulta, punto, distancia)`` de los ``k`` primeros y de los que empatan con el último."""
        d = self.distances(q)
        n = d.shape[1]
        if k < n:
            kth = np.partition(d, k - 1, axis=1)[:, k - 1]
            rows, cols = np.nonzero(d <= (kth * (1 + TOL) + floor)[:, None])
        else:
            rows, cols = np.indices(d.shape).reshape(2, -1)
        return rows, cols, d[rows, cols]


def rounding(space, points):
    """Lo que se puede equivocar una distancia por el redondeo de las coordenadas."""
    return 2e-14 * (np.abs(np.where(points == GAP, 0, points)).max(initial=0) + space.offset)


def _find(space, points, queries, k, keep, should_stop, progress):
    """Da a ``keep(consultas, fila, punto, distancia)`` las candidatas de cada bloque de consultas:
    al menos las ``k`` primeras, y todas las que empatan con la última."""
    floor, brute = rounding(space, points), _Dense(space, points)
    todo = np.arange(len(queries))
    if (points.shape[1] <= TREE_COLUMNS and len(points) > TREE_POINTS and k <= len(points) // 20
            and not (points == GAP).any() and not (queries == GAP).any()):
        todo = _by_tree(space, points, queries, k, floor, keep, should_stop, progress)
    step = max(1, CELLS // len(points))
    blocks = [todo[i:i + step] for i in range(0, len(todo), step)]

    def work(rows):
        keep(rows, *brute.candidates(queries[rows], k, floor))

    if len(blocks) == 1:
        check(should_stop)
        work(blocks[0])
    elif blocks:
        _spread(work, blocks, should_stop, progress)


def search(space, points, queries, k, should_stop=None, progress=None):
    """Los ``k`` puntos más cercanos a cada consulta: ``(índices, distancias)``, de más cerca a
    más lejos; a igual distancia, antes el de menor número."""
    k = min(k, len(points))
    idx, dist = np.empty((len(queries), k), np.int32), np.empty((len(queries), k))
    floor = rounding(space, points)

    def keep(which, rows, cols, d):
        idx[which], dist[which] = _pick(rows, cols, d, len(which), k, floor)
    _find(space, points, queries, k, keep, should_stop, progress)
    return idx, space.finish(dist)


class _TooMany(Exception):
    pass


def near(space, points, queries, k, should_stop=None, progress=None, most=MOST_SITES):
    """Lo mismo, pero con todos los que empatan en el último sitio."""
    k = min(k, len(points))
    floor, parts, total = rounding(space, points), [], [0]

    def keep(which, rows, cols, d):
        total[0] += len(d)
        if most is not None and total[0] > most:
            raise _TooMany
        parts.append((which, Near.sort(rows, cols, d, len(which), floor)))
    try:
        _find(space, points, queries, k, keep, should_stop, progress)
    except _TooMany:
        return Lazy(lambda q, m: near(space, points, q, k, should_stop, None, m), queries)
    if not parts:
        zero = np.zeros(1, int)
        return Near(zero, np.zeros(0, np.int32), zero, zero, np.zeros(0))
    out = Near.join([p for _, p in parts])
    order = np.concatenate([w for w, _ in parts])
    if (np.diff(order) < 0).any():
        where = np.empty(len(order), int)
        where[order] = np.arange(len(order))
        out = out.take(where)
    out.dist = space.finish(out.dist)
    return out


def _by_tree(space, points, queries, k, floor, keep, should_stop, progress):
    """Encuentra lo que el árbol asegura; devuelve las consultas que quedan, con más empates de los
    que caben en lo que se le pide."""
    tree, left, more = cKDTree(points), [], min(k + 8, len(points))
    p = 2 if space.kernel == "l2" else 1
    for a in range(0, len(queries), 2000):
        check(should_stop)
        rows = np.arange(a, min(a + 2000, len(queries)))
        d, i = tree.query(queries[rows], more, p=p, workers=WORKERS)
        d, i = d.reshape(len(rows), -1), i.reshape(len(rows), -1)
        sure = d[:, -1] > d[:, k - 1] * (1 + 2 * TOL) + 2 * floor
        left.append(rows[~sure])
        if sure.any():
            d, i = d[sure], i[sure]
            q, j = np.nonzero(d <= (d[:, k - 1] * (1 + TOL) + floor)[:, None])
            keep(rows[sure], q, i[q, j], d[q, j])
        if progress is not None:
            progress(rows[-1] / len(queries))
    return np.concatenate(left)


def _spread(work, blocks, should_stop, progress):
    """Reparte los bloques entre hilos. Al parar, no empieza ninguno más."""
    with ThreadPoolExecutor(WORKERS, thread_name_prefix="xnn") as pool:
        waiting, done = {pool.submit(work, b) for b in blocks}, 0
        try:
            while waiting:
                over, waiting = wait(waiting, timeout=.1, return_when=FIRST_COMPLETED)
                for f in over:
                    f.result()
                done += len(over)
                if progress is not None:
                    progress(done / len(blocks))
                check(should_stop)
        except BaseException:
            for f in waiting:
                f.cancel()
            raise


# -- caché -----------------------------------------------------------------------------

class Cache:
    """Los últimos resultados, sin pasar de ``most`` bytes. Si dos widgets piden lo mismo a la vez,
    el segundo espera al primero."""

    def __init__(self, most=256 * 2 ** 20):
        self.most, self.items, self.busy = most, OrderedDict(), {}
        self.lock = threading.Lock()

    def bytes(self):
        return sum(size for _, size in self.items.values())

    def clear(self):
        with self.lock:
            self.items.clear()

    def get(self, key, make, should_stop=None):
        while True:
            with self.lock:
                if key in self.items:
                    self.items.move_to_end(key)
                    return self.items[key][0]
                ready = self.busy.get(key)
                if ready is None:
                    ready = self.busy[key] = threading.Event()
                    break
            while not ready.wait(.05):
                check(should_stop)
        try:
            value = make()
            size = value.nbytes if hasattr(value, "nbytes") else sum(a.nbytes for a in value)
            with self.lock:
                if size <= self.most:
                    self.items[key] = value, size
                    while self.bytes() > self.most:
                        self.items.popitem(last=False)
            return value
        finally:
            with self.lock:
                del self.busy[key]
            ready.set()


CACHE = Cache()


def fingerprint(space, x):
    h = hashlib.blake2b(digest_size=16)
    h.update(("%s %s %d" % (space.metric, x.shape, len(space.blocks))).encode())
    h.update(space.owner.tobytes())
    h.update(np.ascontiguousarray(x).tobytes())
    return h.hexdigest()


# -- puntos y vecinos ------------------------------------------------------------------

def _unique_rows(x):
    """Filas distintas, ordenadas por sus coordenadas, y de cuál es cada una."""
    order = np.lexsort(x.T[::-1])
    s = x[order]
    new = np.ones(len(x), bool)
    new[1:] = (s[1:] != s[:-1]).any(axis=1)
    of_row = np.empty(len(x), np.intp)
    of_row[order] = np.cumsum(new) - 1
    return s[new], of_row


class Index:
    """Las filas de entrenamiento, juntas en puntos."""

    def __init__(self, space, x):
        self.space = space
        self.points, self.of_row = _unique_rows(x)
        self.size = np.bincount(self.of_row, minlength=len(self.points)).astype(float)
        self.key = fingerprint(space, self.points)
        #: distancias que son la misma aunque no lo parezcan
        self.floor = rounding(space, self.points)

    def __len__(self):
        return len(self.of_row)

    def same(self, a, b):
        """Si dos distancias son la misma."""
        with np.errstate(invalid="ignore"):
            return np.abs(a - b) <= 4 * TOL * np.maximum(a, b) + self.floor

    def total(self, values):
        """Suma de ``values`` (filas, columnas) en cada punto."""
        out = np.empty((len(self.points), values.shape[1]))
        for c in range(values.shape[1]):
            out[:, c] = np.bincount(self.of_row, values[:, c], len(self.points))
        return out

    def _bucket(self, k):
        """Se calculan 32, 64, 128… vecinos: así los widgets comparten la tabla."""
        size = 32
        while size < k:
            size *= 2
        return min(size, len(self.points))

    def table(self, k, should_stop=None, progress=None):
        """Los puntos más cercanos a cada punto, él incluido: al menos ``k``, o todos."""
        k = self._bucket(k)
        return CACHE.get(
            (self.key, "self", k),
            lambda: near(self.space, self.points, self.points, k, should_stop, progress),
            should_stop)

    def query(self, x, k, should_stop=None, progress=None):
        """Lo mismo para filas nuevas ya codificadas: la tabla y qué consulta es cada fila."""
        k = self._bucket(k)
        points, of_row = _unique_rows(x)
        return CACHE.get(
            (self.key, fingerprint(self.space, points), k),
            lambda: near(self.space, self.points, points, k, should_stop, progress),
            should_stop), of_row

    def reaches(self, k):
        """Hasta qué k se puede llegar con una tabla de ``k`` puntos, quitando dos filas."""
        k = self._bucket(k)
        return len(self) if k == len(self.points) else k - 2

    def by_class(self, y, classes, x=None, should_stop=None, progress=None):
        """Distancia de cada punto a las 3 filas más cercanas de cada clase, contando las que haya
        en él: matriz (puntos, clases, 3), con infinito donde no hay más. Con ``x``, la de esas
        filas nuevas ya codificadas."""
        queries = self.points if x is None else x

        def make():
            out = np.full((len(queries), classes, 3), np.inf)
            for c in range(classes):
                n = np.bincount(self.of_row[y == c], minlength=len(self.points))
                here = np.flatnonzero(n)
                if not len(here):
                    continue
                part = None if progress is None else \
                    lambda v, c=c: progress((c + v) / classes)
                idx, dist = search(self.space, self.points[here], queries, 3, should_stop, part)
                out[:, c] = first_rows(n[here][idx], dist, 3)
            return (out,)
        if x is not None:
            return make()[0]
        digest = hashlib.blake2b(np.asarray(y, float).tobytes() + self.of_row.tobytes(),
                                 digest_size=16).hexdigest()
        return CACHE.get((self.key, "class", classes, digest), make, should_stop)[0]


def first_rows(n, dist, most):
    """Distancia de las ``most`` primeras filas, si en cada sitio hay ``n`` a distancia ``dist``."""
    after = np.cumsum(n, axis=1)
    out = np.full((len(n), most), np.inf)
    for r in range(most):
        at = (after <= r).sum(axis=1)
        ok = at < n.shape[1]
        out[ok, r] = dist[ok, at[ok]]
    return out


# -- votos -----------------------------------------------------------------------------

UNIFORM, DISTANCE = WEIGHTS = ("uniform", "distance")


def kernel(d, n, weights):
    """Peso de cada vecino: 1, o 1/distancia, la que se enseña. Si hay alguno a distancia 0, solo cuentan esos."""
    if weights == UNIFORM:
        return np.ones_like(d)
    if weights != DISTANCE:
        raise ValueError(weights)
    zero = (d <= 0) & (n > 0)
    exact = zero.any(axis=1, keepdims=True)
    return np.where(exact, zero, 1 / np.where(d > 0, d, 1))


def taken(n, k):
    """De las ``n`` filas de cada sitio, cuántas entran en las ``k`` primeras (con decimales, si
    las últimas se reparten el sitio)."""
    before = np.cumsum(n, axis=1) - n
    return np.clip(k - before, 0, n)


def share(d, n, k, weights):
    """Parte del voto de cada sitio, con ``k`` vecinos: (consultas, sitios), suma 1 o 0."""
    w = taken(n, k) * kernel(d, n, weights)
    total = w.sum(axis=1, keepdims=True)
    return np.divide(w, total, out=np.zeros_like(w), where=total > 0)


def sweep(cells, d, n, ks, weights):
    """La media ponderada de ``cells`` (consultas, sitios, columnas) con cada número de vecinos.

    ``ks``: (consultas, cuántos) o (cuántos,). Con sumas acumuladas, así que probar 50 valores de k
    cuesta casi lo mismo que uno. Devuelve (consultas, cuántos, columnas), con NaN si no hay
    vecinos."""
    ks = np.broadcast_to(np.asarray(ks, float), (len(d),) + np.shape(ks)[-1:])
    w = kernel(d, n, weights)
    after = np.cumsum(n, axis=1)
    weight = np.cumsum(w * n, axis=1)
    value = np.cumsum(cells * (w * n)[..., None], axis=1)
    # sitios que entran enteros con cada k, y la parte del siguiente
    full = (after[:, None, :] <= ks[..., None] + 1e-9).sum(axis=2)
    last = np.minimum(full, d.shape[1] - 1)
    r = np.arange(len(d))[:, None]
    has = full > 0
    prev = np.maximum(full - 1, 0)
    part = np.where(full < d.shape[1], ks - np.where(has, after[r, prev], 0), 0)
    part = np.minimum(part, n[r, last]) * w[r, last]
    top = np.where(has[..., None], value[r, prev], 0) + part[..., None] * cells[r, last]
    low = np.where(has, weight[r, prev], 0) + part
    out = np.full(top.shape, np.nan)
    np.divide(top, low[..., None], out=out, where=low[..., None] > 0)
    return out


__all__ = ["Both", "CACHE", "Cancelled", "DISTANCE", "Index", "Near", "UNIFORM", "WEIGHTS",
           "first_rows", "kernel", "near", "rounding", "search", "share", "sweep", "taken"]
