# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Partir las clases grandes en zonas, para que un modelo aprenda cada una por separado.

Al modelo se le enseñan las clases partidas, y lo que contesta se suma: la probabilidad de una clase es
la de todos sus trozos. Así siempre devuelve las clases de siempre. Las zonas se buscan solo en las
filas de entrenamiento.
"""
import numpy as np

from Orange.base import Learner
from Orange.data import DiscreteVariable, Domain, Table
from Orange.data.util import get_unique_names

from ..i18n import LocalizedError
from .cancel import check
from .models import Wrapped, answer, bare
from .space import EUCLIDEAN, STD, Space, dense
from .zones import absorb, natural, zones

BALANCE, SEEN, EQUAL = MODES = ("balance", "seen", "equal")
#: Filas que ha de tener un trozo, como poco
LEAST = 10


class Split:
    """Los trozos de cada clase.

    mode: "balance", en tantos como veces sea mayor que la más pequeña; "seen", en los que se
    distingan solos; "equal", todas en ``parts``. Nunca más de ``parts`` ni con menos de ``LEAST``
    filas: un trozo más pequeño se junta con el más próximo, así que pueden salir menos."""

    def __init__(self, data, mode=BALANCE, parts=4, scaling=STD, seed=0, should_stop=None):
        var = data.domain.class_var
        if var is None or not var.is_discrete:
            raise LocalizedError("A categorical target is needed. For a numeric one, use Discretize first.")
        self.var, y = var, np.asarray(data.Y, float)
        known = np.isfinite(y)
        self.classes, count = np.unique(y[known].astype(int), return_counts=True)
        if len(self.classes) < 2:
            raise LocalizedError("Rows of at least two classes are needed.")
        self.space = Space(data[known], EUCLIDEAN, scaling)
        self.x = self.space.encode(dense(data.X))
        #: trozo de cada fila (−1, sin clase); clase y nombre de cada trozo; filas que tiene
        self.part = np.full(len(data), -1)
        self.owner, self.names, self.size = [], [], []
        for c, n in zip(self.classes, count):
            check(should_stop)
            mine = np.flatnonzero(known & (y == c))
            most = max(min(parts, n // LEAST), 1)
            if mode == BALANCE:
                most = min(most, max(int(n / count.min() + .5), 1))
            group = np.zeros(n, int)
            if most > 1:
                group, _ = natural(self.x[mine], most, LEAST, seed) if mode == SEEN else \
                    absorb(self.x[mine], *zones(self.x[mine], most, seed), LEAST)
            pieces = group.max() + 1
            self.part[mine] = len(self.owner) + group
            self.owner += [int(c)] * pieces
            self.names += [var.values[c]] if pieces == 1 else \
                ["%s (%d)" % (var.values[c], i + 1) for i in range(pieces)]
            self.size += np.bincount(group).tolist()
        self.names = _distinct(self.names)
        self.owner = np.array(self.owner)

    @property
    def split(self):
        """¿Se ha partido alguna?"""
        return len(self.owner) > len(self.classes)

    def pieces(self, c):
        return np.flatnonzero(self.owner == c)

    def table(self, data):
        """``data`` con los trozos como clase; la clase de siempre, en las metas."""
        d = data.domain
        name = get_unique_names([v.name for v in d.variables + d.metas], self.var.name)
        var = DiscreteVariable(name, values=self.names)
        out = data.transform(Domain(d.attributes, var, d.metas + (self.var,)))
        with out.unlocked(out.Y):
            out.Y[:] = np.where(self.part < 0, np.nan, self.part)
        out.name = data.name
        return out


def _distinct(names):
    """Un trozo podría llamarse como otra clase."""
    out = []
    for n in names:
        while n in out:
            n += "'"
        out.append(n)
    return out


class SplitLearner(Learner):
    name = "Split"
    preprocessors = ()

    def __init__(self, base, mode=BALANCE, parts=4, scaling=STD, seed=0, preprocessors=None):
        super().__init__(preprocessors=preprocessors)
        if mode not in MODES:
            raise ValueError(mode)
        self.base, self.mode, self.parts, self.scaling, self.seed = base, mode, parts, scaling, seed

    def incompatibility_reason(self, domain):
        if domain.class_var is None or not domain.class_var.is_discrete:
            return LocalizedError("A categorical target is needed. For a numeric one, use Discretize "
                                  "first.").text()
        return self.base.incompatibility_reason(domain)

    def fit_storage(self, data):
        known = np.isfinite(data.Y)
        if not known.all():
            data = data[known]
        split = Split(data, self.mode, self.parts, self.scaling, self.seed)
        if not split.split:
            return SplitModel(data.domain, self.base(data), np.arange(len(data.domain.class_var.values)))
        return SplitModel(data.domain, self.base(split.table(data)), split.owner)


class SplitModel(Wrapped):
    """Suma lo que el modelo da a los trozos de cada clase. ``owner``: de qué clase es cada uno."""

    def __init__(self, domain, model, owner):
        super().__init__(domain)
        self.model, self.owner = model, np.asarray(owner)

    def predict_storage(self, data):
        if not isinstance(data, Table):
            data = Table.from_list(self.domain, [data])
        _, p = answer(self.model, bare(data))
        out = np.zeros((len(p), len(self.domain.class_var.values)))
        np.add.at(out.T, self.owner, p.T)
        return out.argmax(axis=1).astype(float), out


__all__ = ["BALANCE", "EQUAL", "MODES", "SEEN", "Split", "SplitLearner"]
