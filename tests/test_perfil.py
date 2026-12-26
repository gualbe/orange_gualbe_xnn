# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""El perfil de clase: los ejemplos del artículo y que la clase no se cuele."""
from _util import check, fin, grupos, lanza, parecido, tabla

import numpy as np
from Orange.data import DiscreteVariable, Domain, Table

from orangecontrib.orange_gualbe_xnn.core import layout
from orangecontrib.orange_gualbe_xnn.core.profile import (
    FORMS, Study, base_distances, base_points, geometric, margins, paper_profile, positions, types_of)
from orangecontrib.orange_gualbe_xnn.i18n import LocalizedError

r3 = np.sqrt(3)
# -- ejemplos 1 y 2 del artículo
parecido(base_points(3), [[0, 0], [1, 0], [.5, r3 / 2]], "ejemplo 1: el triángulo")
parecido(base_points(4), [[0, 0, 0], [1, 0, 0], [.5, r3 / 2, 0], [.5, r3 / 6, np.sqrt(6) / 3]],
         "ejemplo 2: el tetraedro")
for n in range(2, 10):
    b = base_points(n)
    d = np.linalg.norm(b[:, None] - b[None], axis=2)
    check(np.allclose(d, 1 - np.eye(n)), "%d puntos base, todos a distancia 1" % n)
b = base_points(3)
z = np.mean([(.35, .25), (.42, .15), (.5, .8)], axis=0)
parecido(np.linalg.norm(b - z, axis=1), [.582, .702, .472], "ejemplo 1: distancias de Z a las bases", 6e-4)
# de un punto a su perfil y vuelta
p = np.linalg.solve(np.c_[b, np.ones(3)].T, np.r_[z, 1])[None]
parecido(positions(p)[0], z, "un punto del triángulo es una mezcla de los puntos base")
parecido(base_distances(p)[0], np.linalg.norm(b - z, axis=1), "la distancia a las bases sale del perfil")
check(base_distances(p)[0].argmin() == p[0].argmax() == 2, "la base más cercana es la clase más probable")
# -- ejemplo 3, con los pesos de la ecuación 6 bien aplicados
p = paper_profile([0, .75, .3], 0, farther=True)
parecido(positions(p[None])[0], [.1393, .0866], "ejemplo 3: F = (0,139, 0,087), y no (0,146, 0,09)", 1e-4)
cerca = paper_profile([0, .75, .3], 0)
check(cerca[2] > p[2] and cerca[1] < p[1], "con el peso al enemigo cercano, F se acerca más a él")
# con dos clases, la forma geométrica es la del artículo con distancias relativas
for amigo, enemigo in ((1, 3), (2, 2.5), (.1, 9)):
    t = (enemigo - amigo) / (enemigo + amigo)
    parecido(geometric(np.array([amigo, enemigo])), paper_profile([0, t], 0),
             "dos clases, amigo a %s y enemigo a %s" % (amigo, enemigo))
parecido(geometric(np.array([[0, 1, 2], [0, 0, 2], [np.inf, 1, 1]])), [[1, 0, 0], [.5, .5, 0], [0, .5, .5]],
         "geométrica: distancias nulas y clases sin nadie más")

# -- la clase no se cuela
rng = np.random.default_rng(3)
x, y = grupos(600, 4, 3, semilla=2)
y = np.where(rng.random(600) < .5, 0, y)         # clases desiguales
for forma in ("neighbors", "geometric"):
    for pesos in ("uniform", "distance"):
        dentro = []
        for i in range(12):
            z = rng.permutation(y)
            p = Study(tabla(x, z, list("abc")), 10).profile(forma, 10, pesos)
            # frente a lo que da a esa clase a las filas que no son de ella
            dentro.append(np.mean([p[z == c, c].mean() - p[z != c, c].mean() for c in range(3)]))
        media, error = np.mean(dentro), np.std(dentro) / np.sqrt(len(dentro))
        check(abs(media) < .015 + 3 * error,
              "clases barajadas, %s %s: no favorece la clase propia (%.4f)" % (forma, pesos, media))
s = Study(tabla(x, y, list("abc")), 10)
for forma in FORMS:
    p = s.profile(forma, 10)
    z = [Study(tabla(x, rng.permutation(y), list("abc")), 10) for _ in range(5)]
    azar = np.mean([q.profile(forma, 10)[np.arange(600), q.y.astype(int)].mean() for q in z])
    dicho = s.by_chance(forma, 10)
    check(abs(dicho - azar) < .02, "%s: la referencia al azar es la que sale barajando (%.3f, %.3f)" % (
        forma, dicho, azar))
    check(p[np.arange(600), y].mean() > dicho + .04, "y con las clases de verdad da más")

# -- probabilidades válidas, con k = 1, copias, huecos y clases vacías
raros = x.copy()
raros[::7] = raros[0]
raros[rng.random(x.shape) < .1] = np.nan
falta = y.astype(float)
falta[::11] = np.nan
for nombre, (a, b) in {"normales": (x, y), "raros": (raros, falta)}.items():
    s = Study(tabla(a, b, ["a", "b", "vacía", "c"]) if nombre == "raros" else tabla(a, b, list("abc")), 12)
    for forma in FORMS:
        for k in (1, 5, 12):
            for pesos in ("uniform", "distance"):
                p = s.profile(forma, k, pesos)
                check(np.isfinite(p).all() and p.min() >= -1e-12 and np.allclose(p.sum(1), 1),
                      "datos %s, %s, k = %d, %s" % (nombre, forma, k, pesos))

# -- nombres y orden de las clases
iris = Table("iris")
v = iris.domain.class_var
otra = DiscreteVariable("otra", values=("z", "y", "x"))
nueva = Table.from_numpy(Domain(iris.domain.attributes, otra), iris.X, 2 - iris.Y)
for forma in FORMS:
    parecido(Study(nueva, 8).profile(forma, 8)[:, ::-1], Study(iris, 8).profile(forma, 8),
             "%s: da igual cómo se llamen y en qué orden estén las clases" % forma)

# -- tipos y márgenes
check(list(types_of([1, .8, .7, .6, .4, .3, .2, .1, 0, np.nan])[:9]) == [0, 0, 1, 1, 1, 2, 2, 3, 3],
      "tipos: 5 vecinos dan 5-4 seguras, 3-2 frontera, 1 rara y 0 aislada")
parecido(margins(np.array([[.7, .2, .1]] * 3), np.array([0, 1, np.nan])), [.5, -.5, .5], "márgenes")

# -- mensajes
lanza(LocalizedError, lambda: Study(iris[:1], 5), "una fila", "2 rows")
lanza(LocalizedError, lambda: Study(tabla(x[:5], [0, np.nan] + [np.nan] * 3, ["a", "b"]), 5),
      "una fila con clase", "with a class")
una = Study(tabla(x[:9], np.zeros(9), ["a"]), 5)
check((una.profile("neighbors", 5) == 1).all() and (una.profile("geometric", 5) == 1).all(), "una sola clase")
sin = Study(tabla(x[:9]), 5)
check(len(sin.hood(2, 5)[0]) == 5 and not sin.discrete, "sin clase también hay vecinos")
check(len(Study(iris[:4], 50).hood(0, 50)[0]) == 3, "menos filas que k: todas las que hay")

# -- el mapa
p = np.random.default_rng(0).dirichlet(np.ones(5) * .3, 400)
m = layout.Layout(p)
check(m.kind == "polygon" and 0 < m.kept < 1, "cinco clases: polígono que conserva el %.0f %%" % (100 * m.kept))
orden = [c for (c,) in m.members]
check(sorted(orden) == list(range(5)), "con todas las clases")
m = layout.Layout(p, focus=2)
check(m.kind == "triangle" and m.members[0] == [2] and len(m.members[2]) == 3 and np.allclose(m.p.sum(1), 1),
      "una clase frente a su rival y el resto")
check(layout.Layout(p[:, :3] / p[:, :3].sum(1, keepdims=True)).kept == 1, "con tres no se pierde nada")
q = np.zeros((300, 6))
q[np.arange(300), np.arange(300) % 6] = .6
q[np.arange(300), (np.arange(300) + 3) % 6] = .4       # cada clase se mezcla con la de enfrente
orden = [c for (c,) in layout.Layout(q).members]
check(all(abs(orden.index(c) - orden.index(c + 3)) in (1, 5) for c in range(3)),
      "las que se mezclan quedan juntas %s" % orden)
xy = np.array([[0., 0]] * 50 + [[1., 1]] * 5 + [[2, 0]])
f = layout.bloom(xy, .1, np.arange(56))
lejos = np.linalg.norm(f - xy, axis=1)
check(lejos.max() <= .1 and lejos[-1] == 0 and len(np.unique(f.round(9), axis=0)) == 56
      and lejos[50:55].max() < lejos[:50].max() / 2, "las que coinciden se separan sin irse lejos")
u = np.r_[np.zeros(80), np.ones(20), .5]
up = np.r_[np.ones(60), np.zeros(41)].astype(bool)
z, alto = layout.stacks(u, up, 2.4, np.arange(101))
check((z[up, 1] > 0).all() and (z[~up, 1] < 0).all() and np.abs(z[:, 1]).max() < 1.05
      and np.abs(z[:, 0] - u).max() < .06 and len(np.unique(z.round(9), axis=0)) == 101,
      "con dos clases se apilan, cada una a su lado")
fin()
