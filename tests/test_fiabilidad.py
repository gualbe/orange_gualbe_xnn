# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Tipos de fila, etiquetas sospechosas y el preprocesador que solo limpia el entrenamiento."""
from _util import check, fin, grupos, parecido, tabla

import pickle

import numpy as np
from Orange.base import Learner, Model
from Orange.data import Table
from Orange.evaluation import CrossValidation

from orangecontrib.orange_gualbe_xnn.core import tables
from orangecontrib.orange_gualbe_xnn.core.profile import Study
from orangecontrib.orange_gualbe_xnn.core.reliability import (
    Reliability, RemoveDoubtful, by_chance, count_types, set_aside, suspicious)

# una fila de cada tipo, a mano: grupos de seis separados y una intrusa
x = np.r_[np.arange(6) * .1, 100 + np.arange(6) * .1, 100.25][:, None]
y = np.r_[np.zeros(6), np.ones(6), 0]
s = Study(tabla(x, y, ["a", "b"]), 5, scaling="none")
r = Reliability(s, 5)
check((r.kind[:6] == 0).all() and r.kind[12] == 3 and r.suspicion[12] == 1 and r.other[12] == 1,
      "la intrusa es aislada y sus vecinos dicen la otra clase")
parecido(r.difficulty[[0, 12]], [0, 1], "dificultad")
check(list(np.flatnonzero(suspicious(r, .6))) == [12], "y es la única sospechosa")

# etiquetas cambiadas a propósito
rng = np.random.default_rng(0)
x, y = grupos(600, 5, 3, lejos=3, semilla=1)
mal = rng.choice(600, 30, replace=False)
z = y.copy()
z[mal] = (z[mal] + 1) % 3
r = Reliability(Study(tabla(x, z, list("abc")), 10), 10)
f = np.flatnonzero(suspicious(r, .6))
dentro = np.isin(f, mal)
check(len(f) and dentro.mean() > .7 and dentro.sum() >= 24 and (r.other[f[dentro]] == y[f[dentro]]).all(),
      "encuentra %d de 30 cambiadas, con %d avisos" % (dentro.sum(), len(f)))
s = Study(tabla(x, y, list("abc")), 10)
tipos = by_chance(s, 10)
parecido(tipos.sum(1), np.bincount(y), "la referencia al azar reparte todas las filas")
r = Reliability(s, 10)
check(count_types(r.kind, s.y, 3)[:, 0].sum() > 5 * tipos[:, 0].sum(),
      "con las clases de verdad hay muchas más seguras")

# la regla no se lleva una clase entera
y2 = np.r_[np.zeros(597), 1, 1, 1]
s = Study(tabla(x, y2, ["a", "b"]), 10)
fuera, salvadas = set_aside(Reliability(s, 10), s.y, (2, 3), .6)
check(salvadas == [1] and not fuera[y2 == 1].any(), "ninguna clase desaparece")
fuera, _ = set_aside(Reliability(s, 10), s.y)
check(not fuera.any(), "sin regla no se aparta nada")


class Apunta(Learner):
    """Anota con cuántas filas entrena y cuántas predice."""
    entrena, predice = [], []

    def fit_storage(self, data):
        Apunta.entrena.append(len(data))
        m = Model(data.domain)
        m.predict_storage = lambda d: (Apunta.predice.append(len(d)), np.zeros(len(d)))[1]
        return m


datos = tabla(x, z, list("abc"))
pre = RemoveDoubtful(10, (3,), .6)
CrossValidation(k=5, random_state=0)(datos, [Apunta(preprocessors=pre)])
check(max(Apunta.entrena) < 475 and sum(Apunta.predice) == 600,
      "limpia el entrenamiento (%s) y predice todas las filas" % Apunta.entrena)
CrossValidation(k=5, random_state=0)(datos, [Apunta()], preprocessor=pre)
check(max(Apunta.entrena[5:]) < 475 and sum(Apunta.predice) == 1200, "también desde la entrada de Test and Score")
check(pre(datos).domain is datos.domain and len(pickle.loads(pickle.dumps(pre))(datos)) == len(pre(datos)),
      "no cambia las columnas y se puede guardar")
for nombre, t in (("clase numérica", Table("housing")), ("sin clase", tabla(x)), ("una fila", datos[:1]),
                  ("todo constante", tabla(np.ones((9, 2)), np.arange(9) % 2, ["a", "b"]))):
    check(pre(t) is t, "%s: se queda como está" % nombre)

# las metas que se añaden
t = tables.add_metas(datos, [(tables.number("x0"), np.arange(600)), (tables.number("m", 0), y == 1)])
check([v.name for v in t.domain.metas] == ["x0 (1)", "m"] and t.domain.attributes == datos.domain.attributes
      and (t.metas[:, 0] == np.arange(600)).all() and (t.ids == datos.ids).all(), "metas sin pisar nombres %s" %
      [v.name for v in t.domain.metas])
fin()
