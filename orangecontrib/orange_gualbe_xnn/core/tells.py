# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Cuánto dice una columna, ella sola, de la clase: para comparar las nuevas con las de siempre.

Con clases, la media del área bajo la curva ROC de cada una contra el resto, sin importar el sentido:
0,5 no dice nada y 1 lo dice todo. Con un valor nominal se ordena por la frecuencia de la clase en él.
Con clase numérica, la correlación por rangos de Spearman sin signo o, si la columna es nominal, la
razón de correlación. Los huecos toman el valor central.
"""
import numpy as np
from scipy.stats import rankdata


def tells(v, y, nominal=False, classes=None):
    """``v`` y ``y``: valores de la columna y de la clase; ``classes``: las que hay, si es discreta."""
    ok = np.isfinite(y)
    v, y = np.asarray(v, float)[ok], y[ok]
    known = np.isfinite(v)
    if not known.any() or len(np.unique(v[known])) < 2:
        return .5 if classes is not None else 0.
    if nominal:
        v = np.where(known, v, np.nanmax(v) + 1).astype(int)
        n = np.bincount(v)
    else:
        v = np.where(known, v, np.median(v[known]))
    if classes is None:
        if nominal:
            mean = np.bincount(v, y) / np.maximum(n, 1)
            return float(np.sqrt(((mean[v] - y.mean()) ** 2).sum() / max(((y - y.mean()) ** 2).sum(), 1e-300)))
        a, b = rankdata(v), rankdata(y)
        return float(abs(np.corrcoef(a, b)[0, 1])) if a.std() and b.std() else 0.
    out = []
    for c in classes:
        mine = y == c
        a, b = int(mine.sum()), int((~mine).sum())
        if a and b:
            score = (np.bincount(v, mine) / np.maximum(n, 1))[v] if nominal else v
            area = (rankdata(score)[mine].sum() - a * (a + 1) / 2) / (a * b)
            out.append(max(area, 1 - area))
    return float(np.mean(out)) if out else .5


__all__ = ["tells"]
