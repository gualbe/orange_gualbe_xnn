#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Dos cosas que la ayuda y el manual dicen con cifras:

- las columnas del vecindario con varias filas casi iguales por sujeto: cuánto delatan la clase cuando
  no hay nada que aprender y cuánto cambian un árbol cuando sí;
- Neighborhood Subset: cuántas veces ve algo donde no hay nada, y cuántas lo reconoce donde sí.

    /Applications/Orange.app/Contents/MacOS/python assets/medir_azar.py [veces] [salida.json]
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", PYTHONNOUSERSITE="1")
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SUJETOS = (2, 3, 4, 5, 6, 8, 11, 14)
TABLAS = ((30, 5), (60, 3), (60, 12), (150, 12), (300, 12), (100, 40))
SENAL = 1.5


def _prepara():
    import orangecontrib
    orangecontrib.__path__ = [os.path.join(RAIZ, "orangecontrib"), *orangecontrib.__path__]


def _tabla(x, y):
    from Orange.data import ContinuousVariable, DiscreteVariable, Domain, Table
    return Table.from_numpy(Domain([ContinuousVariable("x%d" % j) for j in range(x.shape[1])],
                                   DiscreteVariable("clase", ("a", "b"))), x, y)


def sujetos(caso):
    """AUC al azar de las columnas, y del árbol solo y con ellas: ``cada`` filas casi iguales por sujeto."""
    cada, semilla = caso
    _prepara()
    import numpy as np
    from Orange.evaluation import AUC, CrossValidation
    from Orange.modelling import TreeLearner
    from orangecontrib.orange_gualbe_xnn.core.enhance import COLUMNS, EnhancedLearner
    from orangecontrib.orange_gualbe_xnn.core.features import Neighborhood
    r = np.random.default_rng(semilla)
    n = 440 // cada
    g = np.repeat(np.arange(n), cada)
    x = (r.normal(size=(n, 3)) * 10)[g] + r.normal(size=(len(g), 3)) * .001
    tira = r.choice([-1, 1], n)

    def prueba(t, *modelos):
        return AUC(CrossValidation(k=5, random_state=semilla)(t, list(modelos))).tolist()

    azar = _tabla(x, r.integers(0, 2, len(g)).astype(float))
    hay = _tabla(x, (r.random(len(g)) < .5 + .3 * tira[g]).astype(float))
    arbol = TreeLearner(min_samples_leaf=5)
    fuga = prueba(_tabla(Neighborhood(azar, 10).own, azar.Y), arbol)
    return caso, fuga + prueba(hay, arbol, EnhancedLearner(arbol, COLUMNS))


def subconjunto(caso):
    """¿Dice que hay algo? Sin nada, y con una variable a 1,5 desviaciones entre clases."""
    (filas, variables), semilla = caso
    _prepara()
    import numpy as np
    from orangecontrib.orange_gualbe_xnn.core.subset import Subsets
    out = []
    for separa in (0, SENAL):
        r = np.random.default_rng(10000 + semilla)
        y = (np.arange(filas) % 2).astype(float)
        x = r.normal(size=(filas, variables))
        x[:, 0] += separa * y
        s = Subsets(_tabla(x, y), seed=semilla)
        out.append(s.believable(s.path.best()))
    return caso, out


def main():
    import numpy as np
    veces = int(sys.argv[1]) if len(sys.argv) > 1 else 120
    salida = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RAIZ, "tests", "datos", "medidas_azar.json")
    with ProcessPoolExecutor(8) as p:
        a = list(p.map(sujetos, [(c, s) for c in SUJETOS for s in range(veces // 3)], chunksize=4))
        b = list(p.map(subconjunto, [(t, s) for t in TABLAS for s in range(veces)], chunksize=4))
    de = lambda filas, c, j: float(np.mean([v[j] for (k, _), v in filas if k == c]))  # noqa: E731
    d = dict(veces=veces, sujetos={str(c): dict(fuga=round(de(a, c, 0), 3), solo=round(de(a, c, 1), 3),
                                                columnas=round(de(a, c, 2), 3)) for c in SUJETOS},
             subconjunto={"%dx%d" % t: dict(azar=round(de(b, t, 0), 3), senal=round(de(b, t, 1), 3)) for t in TABLAS})
    with open(salida, "w") as f:
        json.dump(d, f, indent=1)
    for bloque in ("sujetos", "subconjunto"):
        for k, v in d[bloque].items():
            print("%-12s %-7s %s" % (bloque, k, v))


if __name__ == "__main__":
    main()
