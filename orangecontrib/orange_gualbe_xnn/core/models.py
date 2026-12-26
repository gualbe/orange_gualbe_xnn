# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Lo común a los modelos que envuelven a otro: preguntarle, limpiar lo que contesta y repetir filas."""
import numpy as np

from Orange.base import Model
from Orange.data import Domain

#: Si un modelo no admite pesos, las filas se repiten: cuántas veces, la que más
MOST_COPIES = 4


class Wrapped(Model):
    """Orange da por iguales dos nominales con los valores en otro orden, y no los convierte."""

    def data_to_model_domain(self, data, *args, **kwargs):
        return super().data_to_model_domain(same_values(data, self.original_domain), *args, **kwargs)


def same_values(data, domain):
    """``data`` con los nominales en el orden de ``domain``."""
    mine = {v.name: v.values for v in domain.attributes if v.is_discrete}
    if any(v.is_discrete and mine.get(v.name, v.values) != v.values for v in data.domain.attributes):
        return data.transform(domain)
    return data


def bare(data):
    """Las filas sin su clase: a un modelo no se le enseña lo que tiene que contestar."""
    d = data.domain
    return data.transform(Domain(d.attributes, None, d.metas)) if d.class_vars else data


def clean(p, value=None, prior=None):
    """Probabilidades válidas. Donde no las hay, la clase que se haya dado o ``prior``."""
    p = np.where(np.isfinite(p), np.maximum(p, 0), 0)
    total = p.sum(axis=1)
    bad = np.flatnonzero(total <= 0)
    if len(bad):
        p[bad] = 1 / p.shape[1] if prior is None else prior
        if value is not None:
            known = bad[np.isfinite(value[bad])]
            p[known] = np.eye(p.shape[1])[value[known].astype(int)]
        total = p.sum(axis=1)
    return p / total[:, None]


def answer(model, data):
    """``(clase o valor, probabilidades)`` de cada fila; sin probabilidades si es numérica."""
    data = bare(data)
    if not model.domain.class_var.is_discrete:
        return np.asarray(model(data), float).ravel(), None
    value, p = model(data, Model.ValueProbs)
    value = np.asarray(value, float).ravel()
    p = clean(np.asarray(p, float), value)
    return np.where(np.isfinite(value), value, p.argmax(axis=1)), p


def constant(y, classes):
    """La respuesta de quien solo mira la clase: frecuencias suavizadas (Laplace)."""
    n = np.bincount(y.astype(int), minlength=classes) + 1.
    return n / n.sum()


def with_weights(learner, data, weights):
    """``data`` con pesos de media 1 o, si el modelo no los admite, con las filas repetidas."""
    weights = np.asarray(weights, float)
    if getattr(learner, "supports_weights", False):
        data = data[weights > 0]
        weights = weights[weights > 0]
        data = data.copy()
        with data.unlocked():
            data.set_weights(1)
            data.W[:] = weights / weights.mean()
        return data
    copies = np.rint(MOST_COPIES * weights / weights.max()).astype(int)
    return data[np.repeat(np.arange(len(data)), copies)]


__all__ = ["MOST_COPIES", "Wrapped", "answer", "bare", "clean", "constant", "same_values", "with_weights"]
