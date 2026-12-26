# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""XNN frente al kNN normal: validación cruzada de 10, repetida, con las mismas particiones.

    /Applications/Orange.app/Contents/MacOS/python assets/medir_xnn.py [REPETICIONES [SALIDA.json]]

Usa los conjuntos que traen Orange y scikit-learn y, si está Weka, los suyos. Lo que dice la ayuda
sale de ``tests/datos/medidas_xnn.json``, que se escribe dando esa ruta como salida.
"""
import io
import json
import os
import re
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[v] = "1"
warnings.filterwarnings("ignore")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import numpy as np  # noqa: E402
from Orange.data import ContinuousVariable, DiscreteVariable, Domain, Table  # noqa: E402
from scipy.stats import wilcoxon  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402
from sklearn.model_selection import RepeatedStratifiedKFold  # noqa: E402

from orangecontrib.orange_gualbe_xnn.core.xnn import XNNLearner  # noqa: E402

WEKA = "/Applications/weka-3.9.6.app/Contents/app/data/%s.arff"
DE_WEKA = ("glass", "diabetes", "credit-g", "vote", "ionosphere", "breast-cancer",
           "segment-challenge", "soybean", "unbalanced")
DE_ORANGE = ("iris", "heart_disease", "zoo", "brown-selected")
DE_SKLEARN = ("wine", "breast_cancer")


def de_weka(nombre):
    from scipy.io import arff
    with open(WEKA % nombre, errors="replace") as f:
        d, m = arff.loadarff(io.StringIO(re.sub(r"([{,])\s+", r"\1", f.read())))
    variables, columnas = [], []
    for c in m.names():
        if m[c][0] == "numeric":
            variables.append(ContinuousVariable(c))
            columnas.append(d[c].astype(float))
        else:
            valores = sorted(set(d[c]) - {b"?"})
            variables.append(DiscreteVariable(c, [v.decode() for v in valores]))
            columnas.append(np.array([valores.index(v) if v != b"?" else np.nan for v in d[c]]))
    return Table.from_numpy(Domain(variables[:-1], variables[-1]),
                            np.column_stack(columnas[:-1]), columnas[-1])


def conjunto(nombre):
    if nombre in DE_SKLEARN:
        from sklearn import datasets
        b = getattr(datasets, "load_" + nombre)()
        t = Table.from_numpy(Domain([ContinuousVariable(str(f)) for f in b.feature_names],
                                    DiscreteVariable("c", [str(v) for v in b.target_names])),
                             b.data, b.target.astype(float))
    else:
        t = Table(nombre) if nombre in DE_ORANGE else de_weka(nombre)
    t = t[np.isfinite(t.Y)]
    n = np.bincount(t.Y.astype(int))
    return t[n[t.Y.astype(int)] >= 10]          # con menos no hay una por partición


#: nombre: opciones de XNNLearner
CASOS = {"%s k=%d %s" % (e, k, w): dict(label=e, k=k, weights=w)
         for e in ("plain", "extended", "geometric") for k in (3, 5, 10, 20)
         for w in ("uniform", "distance")}
for e in ("plain", "extended", "geometric"):
    CASOS["%s k=auto uniform" % e] = dict(label=e, k_mode="auto")
    CASOS["%s k=row uniform" % e] = dict(label=e, k_mode="row")
for m in ("manhattan", "cosine", "gower"):
    CASOS["plain k=10 %s" % m] = dict(label="plain", k=10, metric=m)
for s in ("range", "robust", "none"):
    CASOS["plain k=10 %s" % s] = dict(label="plain", k=10, scaling=s)
for o in (0, .25, .75):
    CASOS["extended k=3 own=%s" % o] = dict(label="extended", k=3, own=o)
    CASOS["extended k=10 own=%s" % o] = dict(label="extended", k=10, own=o)


def particion(tarea):
    nombre, tr, te = tarea
    t = conjunto(nombre)
    a, b, y = t[tr], t[te], t.Y[te].astype(int)
    out = {}
    for caso, o in CASOS.items():
        v, p = XNNLearner(**o)(a).predict(b.X)
        h = np.eye(p.shape[1])[y]
        auc = [roc_auc_score(y == c, p[:, c]) for c in range(p.shape[1]) if 0 < (y == c).sum() < len(y)]
        q = np.clip(p, 1e-3, 1)
        q /= q.sum(axis=1, keepdims=True)
        out[caso] = (np.mean(v == y), np.mean(auc), ((p - h) ** 2).sum(axis=1).mean(),
                     -np.log(q[np.arange(len(y)), y]).mean())
    return nombre, out


def main():
    veces = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    nombres = list(DE_ORANGE + DE_SKLEARN) + (list(DE_WEKA) if os.path.exists(WEKA % "glass") else [])
    tareas = []
    for nombre in nombres:
        y = conjunto(nombre).Y
        for tr, te in RepeatedStratifiedKFold(n_splits=10, n_repeats=veces, random_state=0).split(y, y):
            tareas.append((nombre, tr, te))
    todo = {}
    with ProcessPoolExecutor(8) as ex:
        for nombre, out in ex.map(particion, tareas, chunksize=2):
            for caso, v in out.items():
                todo.setdefault(caso, {}).setdefault(nombre, []).append(v)
    media = {c: np.array([np.mean(d[n], axis=0) for n in nombres]) for c, d in todo.items()}
    print("%d conjuntos: %s" % (len(nombres), ", ".join(nombres)))
    print("%-28s acierto    AUC  Brier  log-loss | gana a su kNN en (acierto, AUC, Brier, log-loss) y p" % "")
    guarda = {}
    for caso, m in media.items():
        ref = re.sub("^(extended|geometric)", "plain", caso).split(" own=")[0]
        ref = media[ref if ref in media else ref + " uniform"]
        signo = np.array([1, 1, -1, -1])
        d = (m - ref) * signo
        texto = ""
        if not np.allclose(d, 0):
            p = [wilcoxon(d[:, j])[1] if np.abs(d[:, j]).max() > 0 else 1. for j in range(4)]
            texto = "  ".join("%2d p=%.3f" % ((d[:, j] > 1e-9).sum(), p[j]) for j in range(4))
        print("%-28s %6.2f %.4f %.4f %.4f | %s" % (caso, 100 * m[:, 0].mean(), *m.mean(axis=0)[1:], texto))
        guarda[caso] = dict(media=m.mean(axis=0).round(5).tolist(),
                            gana=[int(v) for v in (d > 1e-9).sum(axis=0)])
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            json.dump(dict(conjuntos=nombres, repeticiones=veces, medidas=["CA", "AUC", "Brier", "log-loss"],
                           casos=guarda), f, indent=1)


if __name__ == "__main__":
    main()
