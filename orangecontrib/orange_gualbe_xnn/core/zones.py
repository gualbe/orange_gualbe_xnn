# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Zonas: grupos de filas que se parecen, siempre los mismos con los mismos datos.

k-medias sobre las coordenadas de ``Space``. Las filas se ordenan antes por sus valores, así que el
resultado depende de la semilla pero no del orden de la tabla.

Cuántas zonas hay se decide con la silueta: Rousseeuw, P. J. (1987). Silhouettes: a graphical aid to
the interpretation and validation of cluster analysis. J. Comput. Appl. Math. 20, 53-65. Por debajo
de 0,25 no hay grupos que separar (Kaufman y Rousseeuw, 1990, Finding Groups in Data). Y como partir
una sola nube ya da algo, tiene que superar con holgura lo que daría una nube normal con la misma
forma; la idea es de Tibshirani, R., Walther, G. y Hastie, T. (2001). Estimating the number of clusters
in a data set via the gap statistic. J. R. Stat. Soc. B 63, 411-423.
"""
import warnings

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from threadpoolctl import threadpool_limits

#: silueta desde la que se cree que hay grupos, y filas con las que se mide
CLEAR, SAMPLE = .25, 1500
#: nubes sin grupos con las que se compara, y cuánto hay que superarlas
CLOUDS, BEYOND = 3, .1


def zones(x, n, seed=0):
    """``(grupo de cada fila, centros)``, del grupo mayor al menor. Pueden salir menos de ``n``."""
    order = np.lexsort(x.T[::-1])
    z = x[order]
    different = 1 + int((z[1:] != z[:-1]).any(axis=1).sum()) if len(z) > 1 else 1
    n = min(n, different)
    if n < 2:
        return np.zeros(len(x), int), x.mean(axis=0, keepdims=True)
    # con un hilo: los de OpenMP y los de BLAS se estorban, y tarda hasta diez veces más
    with warnings.catch_warnings(), threadpool_limits(1):
        warnings.simplefilter("ignore")
        found = KMeans(n, n_init=5, random_state=seed).fit(z)
    group = np.empty(len(x), int)
    group[order] = found.labels_
    size = np.bincount(group, minlength=n)
    # del mayor al menor; si empatan, por el centro
    rank = np.lexsort(tuple(found.cluster_centers_.T[::-1]) + (-size,))
    rank = rank[size[rank] > 0]
    new = np.empty(n, int)
    new[rank] = np.arange(len(rank))
    return new[group], found.cluster_centers_[rank]


def absorb(x, group, centres, least):
    """Las zonas con menos de ``least`` filas se disuelven, de la menor a la mayor, y cada fila suya
    pasa a la más cercana de las que quedan. Las demás no se mueven."""
    size = np.bincount(group, minlength=len(centres))
    left = np.arange(len(centres))
    group = group.copy()
    while len(left) > 1 and size[left].min() < least:
        small = left[np.flatnonzero(size[left] == size[left].min())[-1]]
        left = left[left != small]
        mine = np.flatnonzero(group == small)
        group[mine] = left[((x[mine, None] - centres[left]) ** 2).sum(axis=2).argmin(axis=1)]
        size = np.bincount(group, minlength=len(centres))
    rank = left[np.argsort(-size[left], kind="stable")]
    new = np.empty(len(centres), int)
    new[rank] = np.arange(len(rank))
    group = new[group]
    return group, np.array([x[group == g].mean(axis=0) for g in range(len(rank))])


def silhouette(x, group, seed=0):
    """La silueta media, con una muestra si hay muchas filas."""
    if len(x) > SAMPLE:
        order = np.lexsort(x.T[::-1])
        at = order[np.random.default_rng(seed).choice(len(x), SAMPLE, replace=False)]
        x, group = x[at], group[at]
    n = len(np.unique(group))
    if not 2 <= n < len(x):
        return -1.
    with threadpool_limits(1):
        return silhouette_score(x, group)


def natural(x, most, least=2, seed=0):
    """Las zonas que se ven solas, hasta ``most`` y con ``least`` filas o más: una si no se
    distinguen."""
    best, out = CLEAR, (np.zeros(len(x), int), x.mean(axis=0, keepdims=True))
    rng = np.random.default_rng(seed)
    z = x[np.lexsort(x.T[::-1])] - x.mean(axis=0)
    # una sola nube con la misma forma: partirla también da algo de silueta
    values, vectors = np.linalg.eigh(z.T @ z / len(z))
    root = np.sqrt(np.maximum(values, 0))[:, None] * vectors.T
    clouds = [rng.normal(size=(min(len(x), SAMPLE), len(root))) @ root for _ in range(CLOUDS)]
    for n in range(2, most + 1):
        group, centres = zones(x, n, seed)
        if len(centres) < n:
            break
        if np.bincount(group).min() < least:
            continue
        s = silhouette(x, group, seed)
        if s > best + 1e-9 and s > BEYOND + np.mean(
                [silhouette(c, zones(c, n, seed)[0], seed) for c in clouds]):
            best, out = s, (group, centres)
    return out


def flat(x, most=2):
    """Las filas en un plano, para dibujarlas: componentes principales, con el signo fijado."""
    x = x - x.mean(axis=0)
    scale = np.abs(x).max() or 1
    values, vectors = np.linalg.eigh((x / scale).T @ (x / scale))
    take = np.argsort(-values, kind="stable")[:most]
    v = vectors[:, take]
    v = v * np.where(v[np.abs(v).argmax(axis=0), np.arange(v.shape[1])] < 0, -1, 1)
    out = np.zeros((len(x), most))
    out[:, :v.shape[1]] = x @ v
    kept = values[take].sum() / values.sum() if values.sum() > 0 else 0.
    return out, float(kept)


__all__ = ["absorb", "flat", "natural", "silhouette", "zones"]
