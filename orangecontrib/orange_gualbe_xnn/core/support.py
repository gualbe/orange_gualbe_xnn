# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Contestar solo cuando se está seguro: cuántas filas quedan y cuánto se acierta en ellas.

*Soporte*: la parte de las filas a las que se contesta. *Confianza*: la parte de esas en que se acierta.
Es la tabla 2 de Asencio y otros (2003), para todos los umbrales a la vez y con cualquier modelo. La
regla (no contestar si la mejor probabilidad no llega a un mínimo) es de Chow, C. K. (1970). On optimum
recognition error and reject tradeoff. IEEE Trans. Information Theory 16, 41-46.

El margen de cada acierto es el de Wilson, E. B. (1927). Probable inference, the law of succession, and
statistical inference. J. Amer. Stat. Assoc. 22, 209-212.
"""
import numpy as np
from scipy.stats import rankdata

from ..i18n import LocalizedError
from .models import clean

CONFIDENCE, SHARE, ACCURACY = RULES = ("confidence", "share", "accuracy")
#: Para fiarse de un acierto alto hacen falta al menos estas filas
LEAST = 10


def wilson(hits, n, z=1.959964):
    """Margen al 95 % de un acierto de ``hits`` entre ``n``."""
    hits, n = np.asarray(hits, float), np.maximum(np.asarray(n, float), 1)
    p = hits / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z / (1 + z * z / n) * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return centre - half, centre + half


class Trust:
    """Lo seguro que estaba un modelo en cada fila y si acertó."""

    def __init__(self, results, method=0):
        var = results.domain.class_var if results.domain is not None else None
        if var is None or not var.is_discrete or results.probabilities is None:
            raise LocalizedError("it does not predict classes")
        failed = results.failed[method] if results.failed else False
        if failed:
            raise LocalizedError("it failed when it was tested ({})", str(failed))
        actual = np.asarray(results.actual, float)
        value = np.asarray(results.predicted[method], float)
        p = np.asarray(results.probabilities[method], float)
        self.at = np.flatnonzero(np.isfinite(actual) & np.isfinite(value))
        if not len(self.at):
            raise LocalizedError("it has no answers to look at")
        #: sitio de cada fila en los resultados y en los datos
        self.row = self.at if results.row_indices is None else np.asarray(results.row_indices)[self.at]
        self.var = var
        self.y, self.value = actual[self.at].astype(int), value[self.at].astype(int)
        self.p = clean(p[self.at], self.value.astype(float))
        # la probabilidad de lo que contesta, aunque no sea la mayor
        self.sure = np.round(self.p[np.arange(len(self.y)), self.value], 12)
        self.hit = self.value == self.y
        order = np.argsort(-self.sure, kind="stable")
        s = self.sure[order]
        last = np.flatnonzero(np.r_[s[1:] != s[:-1], True])     # las que empatan, juntas
        self.threshold = s[last]
        self.n = last + 1
        self.hits = np.cumsum(self.hit[order])[last]
        self.support, self.confidence = self.n / len(s), self.hits / self.n
        self.low, self.high = wilson(self.hits, self.n)

    def __len__(self):
        return len(self.y)

    @property
    def accuracy(self):
        return float(self.hit.mean())

    @property
    def ordering(self):
        """Con qué frecuencia está más seguro en un acierto que en un fallo: 0,5, le da igual."""
        a, b = int(self.hit.sum()), int((~self.hit).sum())
        if not a or not b:
            return np.nan
        return float((rankdata(self.sure)[self.hit].sum() - a * (a + 1) / 2) / (a * b))

    def pick(self, rule, value):
        """El sitio de la curva que cumple la regla, o −1 si no contesta a ninguna."""
        if rule == CONFIDENCE:
            return int((self.threshold >= value - 1e-9).sum()) - 1
        if rule == SHARE:
            # lo más cerca de esa parte
            return int(np.abs(self.support - value).argmin())
        fine = np.flatnonzero((self.confidence >= value - 1e-9) & (self.n >= min(LEAST, len(self))))
        return int(fine[-1]) if len(fine) else -1

    def accepted(self, i):
        return self.sure >= self.threshold[i] if i >= 0 else np.zeros(len(self), bool)

    def by_class(self, taken):
        """Por clase real: filas, contestadas y acertadas entre ellas."""
        n = len(self.var.values)
        return tuple(np.bincount(self.y[m], minlength=n)
                     for m in (slice(None), taken, taken & self.hit))


__all__ = ["ACCURACY", "CONFIDENCE", "RULES", "SHARE", "Trust", "wilson"]
