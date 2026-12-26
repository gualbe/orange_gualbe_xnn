# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Lo que ganan o pierden otros modelos con el vecindario: validación cruzada de 10, con las mismas
particiones para el modelo solo y para cada forma de ayudarlo.

    /Applications/Orange.app/Contents/MacOS/python assets/medir_mejoras.py [REPETICIONES [SALIDA.json]]

Los conjuntos son los de ``medir_xnn.py``. Además: cuántas variables se queda Neighborhood Subset, cuánto
acierta cada modelo si solo contesta al 80 % y al 50 % de las filas de las que está más seguro (Support &
Confidence), y el error con tres conjuntos de objetivo numérico. Lo que dice la ayuda sale de
``tests/datos/medidas_mejoras.json``, que se escribe dando esa ruta como salida.
"""
import json
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor

from medir_xnn import DE_ORANGE, DE_SKLEARN, DE_WEKA, conjunto

import numpy as np  # noqa: E402
from Orange.classification import LogisticRegressionLearner, NaiveBayesLearner  # noqa: E402
from Orange.data import ContinuousVariable, Domain, Table  # noqa: E402
from Orange.modelling import KNNLearner, RandomForestLearner, TreeLearner  # noqa: E402
from Orange.regression import LinearRegressionLearner  # noqa: E402
from scipy.stats import wilcoxon  # noqa: E402
from sklearn.datasets import load_diabetes, make_friedman1  # noqa: E402
from sklearn.model_selection import RepeatedKFold, RepeatedStratifiedKFold  # noqa: E402

from orangecontrib.orange_gualbe_xnn.core.compare import measure  # noqa: E402
from orangecontrib.orange_gualbe_xnn.core.enhance import EnhancedLearner  # noqa: E402
from orangecontrib.orange_gualbe_xnn.core.models import answer  # noqa: E402
from orangecontrib.orange_gualbe_xnn.core.split import SplitLearner  # noqa: E402
from orangecontrib.orange_gualbe_xnn.core.subproblems import SubproblemLearner  # noqa: E402
from orangecontrib.orange_gualbe_xnn.core.subset import SelectNeighborhoodSubset  # noqa: E402

warnings.filterwarnings("ignore")
MODELOS = {"árbol": lambda: TreeLearner(min_samples_leaf=2, max_depth=100, sufficient_majority=.95),
           "logística": LogisticRegressionLearner, "bosque": lambda: RandomForestLearner(random_state=0),
           "bayes": NaiveBayesLearner, "kNN": lambda: KNNLearner(n_neighbors=5)}
FORMAS = {
    "solo": lambda b: b,
    "columnas": lambda b: EnhancedLearner(b, "columns"),
    "etiquetas": lambda b: EnhancedLearner(b, "labels"),
    "pesos": lambda b: EnhancedLearner(b, "weights"),
    "trozos para igualar": lambda b: SplitLearner(b, "balance"),
    "trozos que se ven": lambda b: SplitLearner(b, "seen"),
    "tres trozos": lambda b: SplitLearner(b, "equal", 3),
    "grupos por variables": SubproblemLearner,
    "grupos por perfil": lambda b: SubproblemLearner(b, "profile"),
    "grupos sin reparto": lambda b: SubproblemLearner(b, soft=False),
    "subconjunto": lambda b: (lambda t: b(SelectNeighborhoodSubset()(t)))}
MEDIDAS = ("CA", "AUC", "Brier")
NUMERICOS = ("housing", "diabetes", "friedman")
CON_NUMEROS = ("solo", "columnas", "etiquetas", "grupos por variables", "grupos por perfil", "subconjunto")
SOPORTES = (.8, .5)


def numerico(nombre):
    if nombre == "housing":
        return Table(nombre)
    x, y = load_diabetes(return_X_y=True) if nombre == "diabetes" else \
        make_friedman1(500, 10, noise=1, random_state=0)
    return Table.from_numpy(Domain([ContinuousVariable("x%d" % i) for i in range(x.shape[1])],
                                   ContinuousVariable("y")), x, y)


def particion_numerica(tarea):
    nombre, tr, te = tarea
    t = numerico(nombre)
    a, b, y = t[tr], t[te], t.Y[te]
    modelos = {"árbol": MODELOS["árbol"], "lineal": LinearRegressionLearner, "bosque": MODELOS["bosque"],
               "kNN": MODELOS["kNN"]}
    return nombre, {"%s|%s" % (m, f): measure(y, answer(FORMAS[f](modelo())(a), b)[0], None)[0] / y.std()
                    for m, modelo in modelos.items() for f in CON_NUMEROS}


def particion(tarea):
    nombre, tr, te = tarea
    t = conjunto(nombre)
    a, b, y = t[tr], t[te], t.Y[te]
    out, solos = {}, {}
    for m, modelo in MODELOS.items():
        for f, forma in FORMAS.items():
            valor, p = answer(forma(modelo())(a), b)
            out["%s|%s" % (m, f)] = measure(y, valor, p)
            if f == "solo":
                solos[m] = p[np.arange(len(y)), valor.astype(int)], valor == y
    quedan = len(SelectNeighborhoodSubset()(a).domain.attributes) / len(a.domain.attributes)
    return nombre, out, solos, quedan


def main():
    veces = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    nombres = DE_ORANGE + DE_SKLEARN + DE_WEKA
    tareas = [(n, a, b) for n in nombres for t in (conjunto(n),)
              for a, b in RepeatedStratifiedKFold(n_splits=10, n_repeats=veces, random_state=0).split(t.X, t.Y)]
    suma, solos, quedan, numeros = {}, {}, {}, {}
    with ProcessPoolExecutor(8) as ex:
        for n, out, solo, queda in ex.map(particion, tareas):
            for k, v in out.items():
                suma.setdefault(k, {}).setdefault(n, []).append(v)
            for m, v in solo.items():
                solos.setdefault(m, {}).setdefault(n, []).append(v)
            quedan.setdefault(n, []).append(queda)
        for n, out in ex.map(particion_numerica, [
                (n, a, b) for n in NUMERICOS for a, b in RepeatedKFold(
                    n_splits=10, n_repeats=veces, random_state=0).split(numerico(n).X)]):
            for k, v in out.items():
                numeros.setdefault(k, {}).setdefault(n, []).append(v)
    medias = {k: {n: np.nanmean(v, axis=0) for n, v in d.items()} for k, d in suma.items()}
    casos = {}
    for m in MODELOS:
        solo = medias["%s|solo" % m]
        for f in FORMAS:
            d = medias["%s|%s" % (m, f)]
            dif = np.array([(d[n] - solo[n]) * (1, 1, -1) for n in nombres])
            p = [1. if not np.abs(dif[:, j]).max() > 1e-9 else float(wilcoxon(dif[:, j]).pvalue)
                 for j in range(3)]
            casos["%s|%s" % (m, f)] = dict(
                media=[round(float(v), 5) for v in np.mean([d[n] for n in nombres], axis=0)],
                gana=[int((dif[:, j] > 1e-9).sum()) for j in range(3)],
                pierde=[int((dif[:, j] < -1e-9).sum()) for j in range(3)], p=[round(v, 4) for v in p])
            c = casos["%s|%s" % (m, f)]
            print("%-10s %-22s CA %.1f AUC %.3f Brier %.3f | " % ((m, f, 100 * c["media"][0]) + tuple(c["media"][1:]))
                  + "  ".join("%s %d-%d p=%.3f" % (w, g, q, v) for w, g, q, v in
                              zip(MEDIDAS, c["gana"], c["pierde"], c["p"])), flush=True)
    soporte = {}
    for m, d in solos.items():
        filas = []
        for partes in d.values():
            p, bien = (np.concatenate(v) for v in zip(*partes))
            orden = np.argsort(-p, kind="stable")
            filas.append([bien.mean()] + [bien[orden[:int(len(p) * s)]].mean() for s in SOPORTES])
        soporte[m] = [round(float(v), 5) for v in np.mean(filas, axis=0)]
        print("%-10s contesta a todas %.1f, al 80 %% %.1f, al 50 %% %.1f; mejor en %d" % (
            (m,) + tuple(100 * v for v in soporte[m]) + (sum(f[1] > f[0] for f in filas),)))
    errores = {k: {n: round(float(np.mean(v)), 4) for n, v in d.items()} for k, d in numeros.items()}
    for k, d in errores.items():
        print("%-32s %s" % (k, d))
    variables = round(float(np.mean([np.mean(v) for v in quedan.values()])), 4)
    print("variables que se quedan: %.0f %%" % (100 * variables))
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            json.dump(dict(conjuntos=nombres, repeticiones=veces, medidas=MEDIDAS, casos=casos, soporte=soporte,
                           numericos=errores, variables=variables), f,
                      ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
