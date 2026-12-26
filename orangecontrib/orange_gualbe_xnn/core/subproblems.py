# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Un modelo para cada grupo de filas, y un reparto suave entre ellos.

Los grupos salen de las variables o de lo que dicen los vecinos de cada fila. Una fila entre dos
grupos entrena a los dos y la contestan los dos, cada uno según lo cerca que esté: es la idea de
Jacobs, R. A., Jordan, M. I., Nowlan, S. J. y Hinton, G. E. (1991). Adaptive mixtures of local
experts. Neural Computation 3, 79-87. La pertenencia es la de k-medias borroso, que no depende de las
unidades: Bezdek, J. C. (1981). Pattern Recognition with Fuzzy Objective Function Algorithms.
"""
import numpy as np

from Orange.base import Learner
from Orange.data import Table

from ..i18n import LocalizedError
from .features import SHARES, Neighborhood
from .models import Wrapped, answer, bare, constant, with_weights
from .space import EUCLIDEAN, STD, Space, dense
from .zones import zones

VARIABLES, PROFILE = SOURCES = ("variables", "profile")
#: exponente de la pertenencia: con 1 sería todo o nada
SOFTNESS = 1.5
#: Una fila entrena a los grupos a los que pertenece al menos en esta parte
TRAINS = .1
#: Con menos filas, el grupo se queda con el modelo de todas
FEW = 10


class Gate:
    """A qué grupo pertenece cada fila, y cuánto."""

    def __init__(self, data, source=VARIABLES, groups=3, soft=True, k=10, scaling=STD, seed=0):
        if len(data) < 2:
            raise LocalizedError("At least 2 rows are needed.")
        self.source, self.soft = source, soft
        self.space = self.near = None
        if source == PROFILE:
            self.near = Neighborhood(data, k, (SHARES,), scaling=scaling)
            x = self.near.own
            if not self.near.discrete:
                x = x[:, :1] / self.near.unit
        else:
            self.space = Space(data, EUCLIDEAN, scaling)
            x = self.space.encode(dense(data.X))
        self.x = x
        _, self.centres = zones(x, groups, seed)
        self.share = self.belongs(x)

    def where(self, data):
        """Las coordenadas de unas filas."""
        if self.near is None:
            return self.space.encode(dense(data.X))
        x = self.near(data)
        return x if self.near.discrete else x[:, :1] / self.near.unit

    def belongs(self, x):
        """(filas, grupos): cada fila suma 1."""
        d = ((x[:, None] - self.centres) ** 2).sum(axis=2) if len(x) * self.centres.size < 2e7 else \
            np.column_stack([((x - c) ** 2).sum(axis=1) for c in self.centres])
        if not self.soft:
            return (np.arange(d.shape[1]) == d.argmin(axis=1)[:, None]).astype(float)
        near = d.min(axis=1, keepdims=True)
        # respecto al más cercano: no se desborda, y si está justo en un centro es solo suya
        w = np.where(near > 0, near, 1) / np.where(near > 0, d, np.where(d > 0, np.inf, 1))
        w = w ** (1 / (SOFTNESS - 1))
        return w / w.sum(axis=1, keepdims=True)


class SubproblemLearner(Learner):
    name = "Subproblems"
    preprocessors = ()

    def __init__(self, base, source=VARIABLES, groups=3, soft=True, k=10, scaling=STD, seed=0,
                 preprocessors=None):
        super().__init__(preprocessors=preprocessors)
        if source not in SOURCES:
            raise ValueError(source)
        self.base, self.source, self.groups, self.soft = base, source, groups, soft
        self.k, self.scaling, self.seed = k, scaling, seed

    def incompatibility_reason(self, domain):
        if domain.class_var is None:
            return LocalizedError("The data need one target variable.").text()
        return self.base.incompatibility_reason(domain)

    def fit_storage(self, data):
        y = np.asarray(data.Y, float).ravel()
        if not np.isfinite(y).all():
            data, y = data[np.isfinite(y)], y[np.isfinite(y)]
        gate = Gate(data, self.source, self.groups, self.soft, self.k, self.scaling, self.seed)
        discrete = data.domain.class_var.is_discrete
        models, whole, borrowed = [], None, []
        for g in range(len(gate.centres)):
            w = gate.share[:, g]
            rows = np.flatnonzero(w >= TRAINS)
            model = None
            if len(rows) >= FEW:
                if discrete and len(np.unique(y[rows])) == 1:
                    model = constant(y[rows], len(data.domain.class_var.values))
                else:
                    table = data[rows]
                    if self.soft:
                        table = with_weights(self.base, table, w[rows])
                    try:
                        model = self.base(table)
                    except Exception:  # pylint: disable=broad-except
                        pass                    # no puede con ese grupo: le vale el de todas
            if model is None:
                whole = whole or self.base(data)
                model = whole
                borrowed.append(g)
            models.append(model)
        return SubproblemModel(data.domain, gate, models, borrowed)


class SubproblemModel(Wrapped):
    """``borrowed``: los grupos que usan el modelo de todas las filas."""

    def __init__(self, domain, gate, models, borrowed):
        super().__init__(domain)
        self.gate, self.models, self.borrowed = gate, models, borrowed

    def predict_storage(self, data):
        if not isinstance(data, Table):
            data = Table.from_list(self.domain, [data])
        data = bare(data)
        share = self.gate.belongs(self.gate.where(data))
        var = self.domain.class_var
        out = np.zeros((len(data), len(var.values) if var.is_discrete else 1))
        for g, model in enumerate(self.models):
            rows = np.flatnonzero(share[:, g] > 1e-3)
            if not len(rows):
                continue
            if isinstance(model, np.ndarray):
                p = model
            else:
                value, p = answer(model, data[rows])
                p = value[:, None] if p is None else p
            out[rows] += share[rows, g, None] * p
        out /= np.where(share > 1e-3, share, 0).sum(axis=1, keepdims=True)
        return (out.argmax(axis=1).astype(float), out) if var.is_discrete else out[:, 0]


__all__ = ["Gate", "PROFILE", "SOURCES", "SubproblemLearner", "VARIABLES"]
