# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Dónde se dibuja cada fila en el mapa de las clases.

Con dos clases, un segmento; con tres, un triángulo equilátero, los dos sin perder nada: son los puntos
base del artículo. Con más, el perfil no cabe en un plano: o un polígono con una clase en cada vértice,
del que se dice cuánto conserva, o un triángulo con una clase, su rival y el resto juntas.
"""
import numpy as np

from .profile import base_points

SEGMENT, TRIANGLE, POLYGON = "segment", "triangle", "polygon"


def ring_order(p):
    """Orden de las clases en el polígono: juntas las que más se mezclan, que así se cruzan menos."""
    n = p.shape[1]
    mixed = p.T @ p
    np.fill_diagonal(mixed, 0)
    ring = [int(mixed.sum(axis=1).argmax())]
    while len(ring) < n:
        rest = [c for c in range(n) if c not in ring]
        ring.append(max(rest, key=lambda c: (mixed[ring[-1], c], -c)))
    apart = np.abs(np.subtract.outer(np.arange(n), np.arange(n)))
    apart = np.minimum(apart, n - apart) ** 2

    def cost(r):
        return (mixed[np.ix_(r, r)] * apart).sum()
    best, better = cost(ring), n > 3
    while better:                           # dar la vuelta a un tramo mientras mejore
        better = False
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                r = ring[:i] + ring[i:j + 1][::-1] + ring[j + 1:]
                c = cost(r)
                if c < best - 1e-9:
                    ring, best, better = r, c, True
    return ring


def polygon(n):
    """Los vértices de un polígono regular de radio 1, el primero arriba y en el sentido del reloj."""
    a = np.pi / 2 - 2 * np.pi * np.arange(n) / n
    return np.c_[np.cos(a), np.sin(a)]


def kept(p, xy):
    """Qué parte de las diferencias entre perfiles se ve en el dibujo: lo que se puede recuperar de
    ``p`` con ``xy`` (R² de una regresión lineal), de 0 a 1."""
    a, b = p - p.mean(axis=0), xy - xy.mean(axis=0)
    total = (a ** 2).sum()
    if total <= 1e-12:
        return 1.
    fit = b @ np.linalg.lstsq(b, a, rcond=None)[0]
    return float(1 - ((a - fit) ** 2).sum() / total)


class Layout:
    """``kind``, ``xy`` de cada fila, ``corners`` y ``members``: las clases de cada vértice."""

    def __init__(self, p, focus=None):
        """``focus``: con cuatro clases o más, la que se mira contra su rival y las demás."""
        n = p.shape[1]
        self.kept = 1.
        if n <= 2:
            self.kind, self.corners = SEGMENT, np.array([[0., 0.], [1., 0.]])[:n]
            self.members = [[c] for c in range(n)]
            self.p = p
            self.xy = np.c_[p[:, -1] if n == 2 else np.zeros(len(p)), np.zeros(len(p))]
            return
        if n > 3 and focus is not None:
            others = [c for c in range(n) if c != focus]
            rival = max(others, key=lambda c: ((p[:, focus] * p[:, c]).sum(), -c))
            self.members = [[focus], [rival], [c for c in others if c != rival]]
            self.p = np.stack([p[:, m].sum(axis=1) for m in self.members], axis=1)
        elif n == 3:
            self.members, self.p = [[0], [1], [2]], p
        else:
            ring = ring_order(p)
            self.kind, self.members = POLYGON, [[c] for c in ring]
            self.corners, self.p = polygon(n), p[:, ring]
            self.xy = self.p @ self.corners
            self.kept = kept(p, self.xy)
            return
        self.kind, self.corners = TRIANGLE, base_points(3)
        self.xy = self.p @ self.corners
        if n > 3:
            self.kept = kept(p, self.xy)


def groups(xy, digits=7):
    """Número del grupo de filas que caen en el mismo sitio."""
    _, g = np.unique(np.round(xy, digits), axis=0, return_inverse=True)
    return np.ravel(g)


def _rank(group, *keys):
    """Posición de cada fila dentro de su grupo, según ``keys``."""
    order = np.lexsort(tuple(keys[::-1]) + (group,))
    g = group[order]
    start = np.searchsorted(g, g)
    out = np.empty(len(g), int)
    out[order] = np.arange(len(g)) - start
    return out


def bloom(xy, radius, *keys):
    """Separa las filas que caen en el mismo sitio, en espiral, como las pipas de un girasol. El área
    de cada grupo es proporcional a las filas que tiene; el mayor llega a ``radius``."""
    if not len(xy):
        return xy
    g = groups(xy)
    size = np.bincount(g)
    r = _rank(g, *keys)
    length = np.where(size[g] > 1, radius * np.sqrt((r + .5) / size.max()), 0)
    angle = r * np.pi * (3 - np.sqrt(5))
    return xy + np.c_[np.cos(angle), np.sin(angle)] * length[:, None]


def stacks(x, up, shape=2.4, *keys):
    """Con dos clases, las filas se apilan sobre el segmento: las de una clase hacia arriba y las de la
    otra hacia abajo. La altura dice cuántas hay.

    ``shape``: ancho entre alto del dibujo. Devuelve (posiciones, alto de cada fila de puntos)."""
    values, at = np.unique(np.round(x, 7), return_inverse=True)
    at = np.ravel(at)
    if len(values) <= 25:
        centre, gap = values, np.diff(values).min(initial=.1)
    else:
        bins = 40
        at = np.minimum((x * bins).astype(int), bins - 1)
        centre, gap = (np.arange(bins) + .5) / bins, 1 / bins
    wide = .86 * min(gap, .1)
    pile = at * 2 + up
    most = np.bincount(pile).max(initial=1)
    # celdas cuadradas: la más alta ocupa la mitad del alto
    across = int(np.clip(np.round(np.sqrt(most * wide * shape * 2)), 1, most))
    r = _rank(pile, *keys)
    high = 1 / max(np.ceil(most / across), 1)
    size = np.bincount(pile)[pile]
    in_line = np.minimum(size - r // across * across, across)
    dx = ((r % across) - (in_line - 1) / 2) / across * wide
    dy = (r // across + .5) * high * .96 + .03
    return np.c_[centre[at] + dx, np.where(up, dy, -dy)], high
