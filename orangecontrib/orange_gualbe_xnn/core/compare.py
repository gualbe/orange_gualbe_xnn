# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Varios modelos con las mismas particiones: cuál gana, y si la diferencia es más que ruido.

Validación cruzada estratificada. Dos medidas de particiones distintas comparten casi todo el
entrenamiento, así que su varianza se corrige: Nadeau, C. y Bengio, Y. (2003). Inference for the
generalization error. Machine Learning 52, 239-281.
"""
import warnings

import numpy as np
from scipy.stats import rankdata, t as student

from ..i18n import LocalizedError
from .cancel import Cancelled, check
from .models import answer

#: medidas y si es mejor que sean altas
CLASS_MEASURES = (("accuracy", True), ("auc", True), ("brier", False))
NUMBER_MEASURES = (("rmse", False), ("mae", False))
#: Una diferencia menor que esta parte de la medida no se cuenta
LEAST = .005


def folds_for(y, discrete, n=None, seed=0):
    """La partición de cada fila, con las clases repartidas por igual."""
    n = n or (10 if len(y) <= 3000 else 5)
    if len(y) < 4:
        raise LocalizedError("There are too few rows to compare models.")
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(y))
    if discrete:
        order = order[np.argsort(y[order], kind="stable")]
        count = np.bincount(y.astype(int))
        n = min(n, max(int(count[count > 0].min()), 3))
    n = min(n, len(y) // 2)
    out = np.empty(len(y), int)
    out[order] = np.arange(len(y)) % n
    return out


def auc(y, p):
    """Media, entre las clases, del área bajo la curva de cada una contra el resto."""
    out = []
    for c in range(p.shape[1]):
        mine = y == c
        a, b = int(mine.sum()), int((~mine).sum())
        if a and b:
            out.append((rankdata(p[:, c])[mine].sum() - a * (a + 1) / 2) / (a * b))
    return float(np.mean(out)) if out else np.nan


def measure(y, value, p):
    if p is None:
        e = value - y
        return [np.sqrt(np.mean(e ** 2)), np.mean(np.abs(e))]
    h = np.eye(p.shape[1])[y.astype(int)]
    top = p >= p.max(axis=1, keepdims=True) - 1e-12
    # la clase que dice el modelo, si es una de las más probables
    hit = np.where(top[np.arange(len(y)), value.astype(int)], value == y, (top & (h > 0)).any(axis=1))
    return [hit.mean(), auc(y, p), ((p - h) ** 2).sum(axis=1).mean()]


class Versus:
    """Lo que ha sacado cada modelo en cada partición, y lo que ha contestado a cada fila."""

    def __init__(self, keys, discrete, fold):
        self.discrete, self.fold, self.n = discrete, fold, int(fold.max()) + 1
        self.measures = CLASS_MEASURES if discrete else NUMBER_MEASURES
        self.scores = {k: np.full((self.n, len(self.measures)), np.nan) for k in keys}
        self.answers, self.errors = {}, {}

    def mean(self, key, m):
        v = self.scores[key][:, m]
        return float(np.nanmean(v)) if np.isfinite(v).any() else np.nan

    def difference(self, a, b, m):
        """Cuánto mejora ``a`` a ``b`` en la medida ``m`` (positivo: mejora) y su margen al 95 %."""
        d = self.scores[a][:, m] - self.scores[b][:, m]
        d = d[np.isfinite(d)] * (1 if self.measures[m][1] else -1)
        if len(d) < 2:
            return np.nan, np.nan
        error = np.sqrt(d.var(ddof=1) * (1 / len(d) + 1 / (self.n - 1)))
        return float(d.mean()), float(student.ppf(.975, len(d) - 1) * error)

    def verdict(self, a, b, m):
        """1 si ``a`` es mejor, −1 si es peor, 0 si no se puede decir."""
        gain, noise = self.difference(a, b, m)
        if not np.isfinite(gain) or abs(gain) <= max(noise, LEAST * abs(self.mean(b, m))):
            return 0
        return 1 if gain > 0 else -1


def compare(data, entries, folds=None, seed=0, should_stop=None, progress=None, most=None):
    """``entries``: pares (clave, Learner). Uno que falla no para a los demás: queda en ``errors``.

    La clave ``None`` es la referencia: contestar siempre lo mismo. ``most``: con más filas se usa una
    muestra de ese tamaño."""
    var = data.domain.class_var
    if var is None:
        raise LocalizedError("The data need one target variable.")
    y = np.asarray(data.Y, float).ravel()
    known = np.isfinite(y)
    if not known.all():
        data, y = data[known], y[known]
    if var.is_discrete and len(np.unique(y)) < 2:
        raise LocalizedError("Rows of at least two classes are needed.")
    rows = np.flatnonzero(known)
    if most is not None and len(y) > most:
        # una partición de tantas que caben: con las clases como estaban
        part = folds_for(y, var.is_discrete, int(np.ceil(len(y) / most)), seed) \
            if len(y) >= 2 * most else None
        at = np.flatnonzero(part == 0) if part is not None else np.sort(
            np.random.default_rng(seed).choice(len(y), most, replace=False))
        data, y, rows = data[at], y[at], rows[at]
    out = Versus([None] + [k for k, _ in entries], var.is_discrete, folds_for(y, var.is_discrete, folds, seed))
    out.rows, out.y = rows, y
    out.sampled = len(y) < known.sum()
    size = len(var.values) if var.is_discrete else 0
    for k, _ in entries:
        out.answers[k] = np.full(len(y), np.nan), np.zeros((len(y), size)) if size else None
    for f in range(out.n):
        test = np.flatnonzero(out.fold == f)
        train = np.flatnonzero(out.fold != f)
        a, b = data[train], data[test]
        if size:
            p = np.tile(np.bincount(y[train].astype(int), minlength=size) / len(train), (len(test), 1))
            out.scores[None][f] = measure(y[test], p.argmax(axis=1), p)
        else:
            out.scores[None][f] = measure(y[test], np.full(len(test), y[train].mean()), None)
        for i, (key, learner) in enumerate(entries):
            check(should_stop)
            if progress is not None:
                progress((f + i / len(entries)) / out.n)
            if key in out.errors:
                continue
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    value, p = answer(learner(a), b)
                if not np.isfinite(value).all():
                    raise ValueError("NaN")
            except Cancelled:
                raise
            except Exception as ex:  # pylint: disable=broad-except
                out.errors[key] = ex
                out.scores[key][:] = np.nan
                continue
            out.scores[key][f] = measure(y[test], value, p)
            out.answers[key][0][test] = value
            if p is not None:
                out.answers[key][1][test] = p
    if progress is not None:
        progress(1)
    return out


__all__ = ["Versus", "auc", "compare", "folds_for", "measure"]
