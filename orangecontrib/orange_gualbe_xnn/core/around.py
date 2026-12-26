# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Lo que hay alrededor de una fila: sus vecinos, la más cercana de cada clase y dónde dibujarlas."""
import numpy as np

from Orange.data import Table

from .neighbors import UNIFORM
from .space import GAP


def join(data, extra):
    """``data`` y las filas de ``extra`` que no estén ya en ella (por su identificador).

    Devuelve la tabla, la máscara de las añadidas y dónde está cada fila de ``extra``."""
    place = {int(v): i for i, v in enumerate(data.ids)}
    at = np.array([place.get(int(v), -1) for v in extra.ids], int)
    fresh = np.flatnonzero(at < 0)
    at[fresh] = len(data) + np.arange(len(fresh))
    new = np.zeros(len(data) + len(fresh), bool)
    new[len(data):] = True
    if len(fresh):
        table = Table.concatenate([data, extra[fresh].transform(data.domain)])
        table.name = data.name
    else:
        table = data
    return table, new, at


class Around:
    """``rows``, ``dist`` y ``vote`` de los vecinos de la fila ``i``, de más cerca a más lejos.

    ``foe``: la fila más cercana de cada clase (−1 si no hay) y ``foe_dist``, su distancia.
    ``support``: lo que votan los vecinos a cada clase. ``guess``: si la clase es numérica, su media."""

    def __init__(self, study, i, k, weights=UNIFORM):
        self.i = i
        self.rows, self.dist, self.vote = study.hood(i, k, weights)
        self.foe = self.foe_dist = self.support = None
        self.guess = np.nan
        y = study.y[self.rows]
        if study.discrete:
            self.support = np.bincount(y.astype(int), self.vote, study.classes)
            d, own = study.distances(i), study.y[study.trained].astype(int)
            self.foe = np.full(study.classes, -1)
            self.foe_dist = np.full(study.classes, np.inf)
            for c in range(study.classes):
                mine = np.where(own == c, d, np.inf)
                j = int(mine.argmin())
                if np.isfinite(mine[j]):
                    self.foe[c], self.foe_dist[c] = study.trained[j], mine[j]
        elif np.isfinite(y).all() and len(y):
            self.guess = float(self.vote @ y)


def wheel(centre, others, dist, near=.12):
    """Sitio de cada fila alrededor del centro: la distancia es la de verdad y el ángulo, el que
    mejor recuerda quién está al lado de quién (componentes principales de las diferencias).

    ``dist``: distancias que se dibujan. Si dos caen encima, se separan girando."""
    n = len(others)
    if not n:
        return np.zeros((0, 2))
    v = np.where((others == GAP) | (centre == GAP), 0, others - centre)
    flat = np.zeros((n, 2))
    if v.any():
        u, s, vt = np.linalg.svd(v, full_matrices=False)
        # el signo de cada eje, fijo: que mande el mayor peso
        sign = np.sign(vt[np.arange(len(vt)), np.abs(vt).argmax(axis=1)])
        flat[:, :min(2, len(s))] = (u * s * sign)[:, :2]
    a = np.where(np.hypot(*flat.T) > 1e-12, np.arctan2(flat[:, 1], flat[:, 0]), 0)
    gap = near * (dist.max() or 1)
    push = np.arange(n) * 1e-3                  # las que coinciden del todo empiezan a separarse
    a = a + push
    for _ in range(80):
        xy = np.c_[np.cos(a), np.sin(a)] * dist[:, None]
        far = np.hypot(xy[:, None, 0] - xy[None, :, 0], xy[:, None, 1] - xy[None, :, 1])
        np.fill_diagonal(far, np.inf)
        close = np.clip(gap - far, 0, None)
        if not close.any():
            break
        turn = np.sin(a[:, None] - a[None, :])
        a = a + (np.sign(turn) * close).sum(axis=1) / np.maximum(dist, gap) * .5
    return np.c_[np.cos(a), np.sin(a)] * dist[:, None]


__all__ = ["Around", "join", "wheel"]
