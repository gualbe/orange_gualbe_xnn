# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Qué filas son de fiar según sus vecinos, y cuáles pueden tener mal la etiqueta.

* Tipo (seguro, de frontera, raro o aislado): la parte de los k vecinos que es de su clase, con los
  cortes de Napierala y Stefanowski (2016), en ``profile``.
* Dificultad: la parte que es de otra clase (*k-disagreeing neighbors*). Smith, M. R., Martinez, T. y
  Giraud-Carrier, C. (2014). An instance level analysis of data complexity. Machine Learning 95,
  225-256.
* Sospecha: la ventaja de la mejor de las otras clases sobre la propia, de −1 a 1. Quitar las filas
  que sus vecinos clasifican mal es de Wilson, D. L. (1972). Asymptotic properties of nearest neighbor
  rules using edited data. IEEE Trans. SMC 2, 408-421. Aquí solo se señalan: decide el usuario.
"""
import numpy as np

from Orange.preprocess.preprocess import Preprocess

from ..i18n import LocalizedError
from .profile import OUTLIER, SAFE, TYPES, Study, margins, types_of
from .space import EUCLIDEAN, STD


class Reliability:
    """Tipo, dificultad y sospecha de cada fila. NaN en las que no tienen clase."""

    def __init__(self, study, k, y=None):
        """``y``: otras clases para las filas del índice (las barajadas de la referencia)."""
        h = study.h if y is None else np.eye(study.classes)[y]
        own = study.y if y is None else study._spread(y.astype(float))
        self.p = study.neighbors(k, h=h)
        self.known = np.isfinite(own)
        ok = np.flatnonzero(self.known)
        self.own = np.full(len(own), np.nan)
        self.own[ok] = self.p[ok, own[ok].astype(int)]
        self.kind = types_of(self.own)
        self.difficulty = 1 - self.own
        rest = self.p.copy()
        rest[ok, own[ok].astype(int)] = -1
        #: la clase que proponen los vecinos: la mejor de las otras
        self.other = rest.argmax(axis=1)
        self.suspicion = np.full(len(own), np.nan)
        self.suspicion[ok] = -margins(self.p[ok], own[ok])


def count_types(kind, y, classes):
    """Filas de cada tipo en cada clase: (clases, 4)."""
    out = np.zeros((classes, len(TYPES)))
    ok = np.isfinite(kind) & np.isfinite(y)
    np.add.at(out, (y[ok].astype(int), kind[ok].astype(int)), 1)
    return out


def by_chance(study, k, times=20):
    """Con las clases barajadas: filas de cada tipo en cada clase, de media."""
    y, rng = study.y[study.trained].astype(int), np.random.default_rng(0)
    kinds = np.zeros((study.classes, len(TYPES)))
    times = times if len(y) <= 2000 else 3
    for _ in range(times):
        shuffled = rng.permutation(y)
        r = Reliability(study, k, shuffled)
        kinds += count_types(r.kind[study.trained], shuffled.astype(float), study.classes)
    return kinds / times


def suspicious(r, threshold):
    with np.errstate(invalid="ignore"):
        return r.known & (r.suspicion >= threshold - 1e-9)


def set_aside(r, y, kinds=(), threshold=None):
    """``(filas que se apartan, clases que se han respetado)`` según una regla.

    Ninguna clase desaparece: si la regla se llevaría todas sus filas, no se le quita ninguna."""
    out = np.isin(r.kind, list(kinds))
    if threshold is not None:
        out |= suspicious(r, threshold)
    spared = []
    for c in np.unique(y[np.isfinite(y)]):
        mine = y == c
        if out[mine].all():
            out[mine] = False
            spared.append(int(c))
    return out, spared


class RemoveDoubtful(Preprocess):
    """Quita filas dudosas. Orange lo aplica solo al entrenamiento: las filas que hay que predecir
    pasan enteras, porque un preprocesador de un modelo solo les cambia las columnas."""

    def __init__(self, k=10, kinds=(), threshold=None, metric=EUCLIDEAN, scaling=STD):
        self.k, self.kinds, self.threshold = k, tuple(kinds), threshold
        self.metric, self.scaling = metric, scaling

    def __call__(self, data):
        var = data.domain.class_var
        if var is None or not var.is_discrete or not self.kinds and self.threshold is None:
            return data
        try:
            study = Study(data, self.k, self.metric, self.scaling)
        except LocalizedError:              # nada con lo que medir: se queda como está
            return data
        out, _ = set_aside(Reliability(study, self.k), study.y, self.kinds, self.threshold)
        return data[~out] if out.any() else data

    def __repr__(self):
        return "RemoveDoubtful(k=%d, kinds=%r, threshold=%r)" % (self.k, self.kinds, self.threshold)


__all__ = ["OUTLIER", "SAFE", "Reliability", "RemoveDoubtful", "by_chance", "count_types",
           "set_aside", "suspicious"]
