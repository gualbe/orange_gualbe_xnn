# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Tiempo y memoria del motor con una tabla grande.

    /Applications/Orange.app/Contents/MacOS/python assets/medir_tiempos.py [FILAS [COLUMNAS [CLASES]]]
"""
import os
import resource
import sys
import time
import warnings

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
from Orange.data import ContinuousVariable, DiscreteVariable, Domain, Table  # noqa: E402

from orangecontrib.orange_gualbe_xnn.core.neighbors import CACHE  # noqa: E402
from orangecontrib.orange_gualbe_xnn.core.profile import GEOMETRIC, Study  # noqa: E402
from orangecontrib.orange_gualbe_xnn.core.xnn import Training, XNNLearner  # noqa: E402

n, p, c = (list(map(int, sys.argv[1:])) + [20000, 30, 3][len(sys.argv) - 1:])[:3]
rng = np.random.default_rng(0)
y = rng.integers(0, c, n)
x = rng.normal(size=(n, p)) + y[:, None] * .4
data = Table.from_numpy(Domain([ContinuousVariable("x%d" % i) for i in range(p)],
                               DiscreteVariable("c", values=[str(i) for i in range(c)])), x, y)


def peak():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20


def measure(text, do):
    t = time.perf_counter()
    out = do()
    print("%-48s %6.2f s   pico %5.0f MB   caché %4.0f MB" % (
        text, time.perf_counter() - t, peak(), CACHE.bytes() / 2 ** 20), flush=True)
    return out


print("%d filas, %d columnas, %d clases; al empezar, %.0f MB" % (n, p, c, peak()))
study = measure("tabla de vecinos y estudio", lambda: Study(data, 30))
measure("otra vez, de la caché", lambda: Study(data, 30))
measure("perfil de vecinos", lambda: study.profile("neighbors", 10))
measure("perfil geométrico", lambda: study.profile(GEOMETRIC, 10))
CACHE.clear()
model = measure("entrenar XNN, k fijo", lambda: XNNLearner()(data))
CACHE.clear()
measure("entrenar XNN, k elegido hasta 30", lambda: XNNLearner(k_mode="auto")(data))
CACHE.clear()
measure("geométrico, k elegido hasta 30", lambda: XNNLearner("geometric", k_mode="auto")(data))
training = Training(XNNLearner(k_mode="auto"), data)
measure("la curva del kNN normal", training.plain_curve)
measure("predecir 5.000 filas nuevas", lambda: model(data.X[:5000] + .01))
row = measure("entrenar con un k por fila", lambda: XNNLearner(k_mode="row")(data))
measure("predecir 5.000 con un k por fila", lambda: row(data.X[:5000] + .01))
