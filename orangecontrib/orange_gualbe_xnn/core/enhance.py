# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Un modelo cualquiera, ayudado por el vecindario de cada fila. Todo se calcula al entrenar.

* ``columns``: a sus variables se añaden las del vecindario (``features``).
* ``labels``: aprende la etiqueta extendida, una parte la clase y otra lo que dicen los vecinos. Si
  el modelo predice números, una regresión por clase, recortadas y repartidas para que sumen 1. Si
  solo clasifica, cada fila entra una vez por clase con el peso de esa clase.
* ``weights``: las filas a las que sus vecinos dan la razón pesan más.

Los modelos que no admiten pesos reciben las filas repetidas (``models.with_weights``).
"""
import numpy as np

from Orange.base import Learner
from Orange.data import ContinuousVariable, Domain, Table

from ..i18n import LocalizedError
from .features import PARTS, SHARES, Neighborhood
from .models import Wrapped, answer, bare, clean, with_weights
from .neighbors import UNIFORM
from .space import EUCLIDEAN, STD

COLUMNS, LABELS, WEIGHTS = WAYS = ("columns", "labels", "weights")
#: Lo que pesa, como poco, una fila rodeada de otra clase
LEAST = .1


def learns_numbers(learner, domain):
    """¿Puede este modelo aprender un número?"""
    numeric = Domain(domain.attributes, ContinuousVariable("y"))
    try:
        return learner.incompatibility_reason(numeric) is None and not _only_classes(learner)
    except Exception:  # pylint: disable=broad-except
        return False


def _only_classes(learner):
    return type(learner).__module__.startswith("Orange.classification")


class EnhancedLearner(Learner):
    name = "Enhanced"
    preprocessors = ()

    def __init__(self, base, way=COLUMNS, k=10, parts=PARTS, own=.5, weights=UNIFORM, metric=EUCLIDEAN,
                 scaling=STD, preprocessors=None):
        super().__init__(preprocessors=preprocessors)
        if way not in WAYS:
            raise ValueError(way)
        self.base, self.way, self.k, self.parts, self.own = base, way, k, tuple(parts), own
        self.weights, self.metric, self.scaling = weights, metric, scaling

    @property
    def supports_weights(self):
        return False

    def incompatibility_reason(self, domain):
        if domain.class_var is None:
            return LocalizedError("The data need one target variable.").text()
        if self.way == WEIGHTS and not domain.class_var.is_discrete:
            return LocalizedError("Weights need a categorical target.").text()
        return self.base.incompatibility_reason(domain)

    def fit_storage(self, data):
        known = np.isfinite(np.asarray(data.Y, float).ravel())
        if not known.all():
            data = data[known]
        parts = self.parts if self.way == COLUMNS else (SHARES,)
        found = Neighborhood(data, self.k, parts, self.weights, self.metric, self.scaling,
                             crossed=self.way == COLUMNS)
        if self.way == COLUMNS:
            domain = found.extend(data.domain)
            return EnhancedModel(data.domain, [self.base(data.transform(domain))], domain)
        if self.way == WEIGHTS:
            w = LEAST + (1 - LEAST) * found.share()
            return EnhancedModel(data.domain, [self.base(with_weights(self.base, data, w))])
        return self._labels(data, found)

    def _labels(self, data, found):
        """La etiqueta extendida de cada fila, y los modelos que la aprenden."""
        y = np.asarray(data.Y, float).ravel()
        if not found.discrete:
            soft = self.own * y + (1 - self.own) * found.alone[:, 0]
            return EnhancedModel(data.domain, [self.base(self._numeric(data, soft))])
        classes = found.classes
        soft = self.own * (y[:, None] == classes) + (1 - self.own) * found.alone
        prior = np.zeros(len(data.domain.class_var.values))
        prior[classes] = soft.mean(axis=0)
        if learns_numbers(self.base, data.domain):
            # con dos clases basta una: la otra es lo que falta hasta 1
            which = classes[1:] if len(classes) == 2 else classes
            try:
                models = [self.base(self._numeric(data, soft[:, np.searchsorted(classes, c)]))
                          for c in which]
                return EnhancedModel(data.domain, models, None, which, classes, prior)
            except Exception:  # pylint: disable=broad-except
                pass                        # decía que podía con números, y no: por el otro camino
        rows, at = np.nonzero(soft > 0)
        table = data[rows]
        with table.unlocked(table.Y):
            table.Y[:] = classes[at]
        return EnhancedModel(data.domain, [self.base(with_weights(self.base, table, soft[rows, at]))])

    @staticmethod
    def _numeric(data, y):
        d = data.domain
        table = data.transform(Domain(d.attributes, ContinuousVariable(d.class_var.name), d.metas))
        with table.unlocked(table.Y):
            table.Y[:] = y
        return table


class EnhancedModel(Wrapped):
    def __init__(self, domain, models, extended=None, which=None, classes=None, prior=None):
        """``extended``: el dominio con las columnas. ``which``: la clase de cada regresión."""
        super().__init__(domain)
        self.models, self.extended, self.which = models, extended, which
        self.classes, self.prior = classes, prior

    def predict_storage(self, data):
        if not isinstance(data, Table):
            data = Table.from_list(self.domain, [data])
        data = bare(data)
        if self.extended is not None:
            e = self.extended
            data = data.transform(Domain(e.attributes, None, e.metas))
        if self.which is None:
            value, p = answer(self.models[0], data)
            return value if p is None else (value, p)
        out = np.zeros((len(data), len(self.domain.class_var.values)))
        for c, m in zip(self.which, self.models):
            out[:, c] = np.clip(answer(m, data)[0], 0, 1)
        if len(self.which) < len(self.classes):
            out[:, self.classes[0]] = 1 - out[:, self.which[0]]
        out = clean(out, prior=self.prior)
        return out.argmax(axis=1).astype(float), out


__all__ = ["COLUMNS", "EnhancedLearner", "LABELS", "WAYS", "WEIGHTS", "learns_numbers"]
