# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""¿Ayuda limpiar el entrenamiento? Acierto de cuatro modelos con y sin el Preprocessor de Row
Reliability, con los datos como vienen y con un 10 % y un 20 % de las etiquetas de entrenamiento
cambiadas. Las filas que se predicen no se tocan nunca. Y, con la tabla entera, cuántas de las etiquetas
cambiadas encuentra y cuántas de las que señala lo estaban.

    /Applications/Orange.app/Contents/MacOS/python assets/medir_limpieza.py [REPETICIONES [SALIDA.json]]
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

from medir_xnn import DE_ORANGE, DE_SKLEARN, DE_WEKA, conjunto  # primero: fija los hilos

import numpy as np
from Orange.classification import (KNNLearner, LogisticRegressionLearner, RandomForestLearner,
                                   SklTreeLearner)
from scipy.stats import wilcoxon
from sklearn.model_selection import RepeatedStratifiedKFold

from orangecontrib.orange_gualbe_xnn.core.profile import Study
from orangecontrib.orange_gualbe_xnn.core.reliability import Reliability, RemoveDoubtful, suspicious

MODELOS = {"kNN": lambda: KNNLearner(n_neighbors=5), "árbol": lambda: SklTreeLearner(random_state=0),
           "bosque": lambda: RandomForestLearner(n_estimators=50, random_state=0),
           "logística": LogisticRegressionLearner}
REGLAS = {"nada": None, "erróneas": dict(threshold=.6), "aisladas y raras": dict(kinds=(2, 3)),
          "todas menos las seguras": dict(kinds=(1, 2, 3))}


def cambia(y, parte, rng):
    """``y`` con esa parte de las etiquetas cambiada por otra, y cuáles."""
    presentes, y = np.unique(y), y.copy()
    i = rng.choice(len(y), int(round(parte * len(y))), False)
    at = np.searchsorted(presentes, y[i])
    y[i] = presentes[(at + rng.integers(1, len(presentes), len(i))) % len(presentes)]
    return y, i


def busca(t, parte, vueltas=5):
    """(encontradas de las cambiadas, cambiadas de las señaladas, señaladas del total)"""
    out, rng = [], np.random.default_rng(0)
    for _ in range(vueltas if parte else 1):
        otra = t.copy()
        y, i = cambia(t.Y, parte, rng)
        with otra.unlocked():
            otra.Y = y
        f = np.flatnonzero(suspicious(Reliability(Study(otra, 10), 10), .6))
        bien = len(np.intersect1d(f, i))
        out.append((bien / max(len(i), 1), bien / max(len(f), 1), len(f) / len(t)))
    return np.mean(out, axis=0).tolist()


def mide(tarea):
    nombre, vueltas = tarea
    t = conjunto(nombre)
    rng = np.random.default_rng(0)
    aciertos = {}
    for tr, te in RepeatedStratifiedKFold(n_splits=10, n_repeats=vueltas, random_state=0).split(t.X, t.Y):
        for ruido in (0, .1, .2):
            train = t[tr].copy()
            if ruido:
                with train.unlocked():
                    train.Y = cambia(train.Y, ruido, rng)[0]
            for regla, r in REGLAS.items():
                limpio = train if r is None else RemoveDoubtful(10, r.get("kinds", ()), r.get("threshold"))(train)
                aciertos.setdefault("%g|%s|filas" % (ruido, regla), []).append(1 - len(limpio) / len(train))
                for m, crea in MODELOS.items():
                    aciertos.setdefault("%g|%s|%s" % (ruido, regla, m), []).append(
                        float((crea()(limpio)(t[te]) == t[te].Y).mean()))
    out = {k: float(np.mean(v)) for k, v in aciertos.items()}
    out.update({"busca|%g" % parte: busca(t, parte) for parte in (0, .05, .1)})
    return nombre, out


if __name__ == "__main__":
    vueltas = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    nombres = [n for n in DE_ORANGE + DE_SKLEARN + DE_WEKA if n != "brown-selected"]
    with ProcessPoolExecutor(8) as pool:
        r = dict(pool.map(mide, [(n, vueltas) for n in nombres]))
    for ruido in ("0", "0.1", "0.2"):
        print("\n%s de etiquetas cambiadas" % ruido)
        for regla in REGLAS:
            quita = np.mean([r[n]["%s|%s|filas" % (ruido, regla)] for n in r])
            print("  %-24s quita %4.1f %%" % (regla, 100 * quita), end="")
            for m in MODELOS:
                a = np.array([r[n]["%s|%s|%s" % (ruido, regla, m)] for n in r])
                b = np.array([r[n]["%s|nada|%s" % (ruido, m)] for n in r])
                p = wilcoxon(a, b).pvalue if (a != b).any() else 1
                print("  %s %.1f (%+.1f, p=%.2g)" % (m, 100 * a.mean(), 100 * (a - b).mean(), p), end="")
            print()
    for parte in ("0", "0.05", "0.1"):
        print("%s cambiadas: encuentra %.0f %%, acierta %.0f %%, señala %.1f %%" % (
            (parte,) + tuple(100 * np.mean([r[n]["busca|" + parte] for n in r], axis=0))))
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            json.dump(dict(vueltas=vueltas, conjuntos=r), f, ensure_ascii=False, indent=1, sort_keys=True)
