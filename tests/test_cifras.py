# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Las cifras de la ayuda son las medidas que se guardan en ``tests/datos``."""
from _util import check, fin

import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
DOC = os.path.join(AQUI, "..", "doc", "widgets")
if not os.path.isdir(DOC):
    print("SALTADO: necesita doc/, que está en el repositorio y no en el sdist")
    sys.exit(0)


def lee(nombre):
    with open(os.path.join(AQUI, "datos", nombre), encoding="utf-8") as f:
        return json.load(f)


def media(claves):
    return sum(claves) / len(claves)


def esta(textos, pagina, coma):
    faltan = [t for t in textos if (t.replace(".", ",") if coma else t) not in pagina]
    check(not faltan, "%s: %d cifras %s" % ("español" if coma else "inglés", len(textos), faltan))


paginas = {}
for nombre in ("xnn", "rowreliability"):
    with open(os.path.join(DOC, nombre + ".rst"), encoding="utf-8") as f:
        paginas[nombre] = f.read().split(".. container:: lang-es")

m = lee("medidas_xnn.json")
casos, n = m["casos"], len(m["conjuntos"])
check(n == 15 and m["repeticiones"] == 3, "15 conjuntos, 3 repeticiones")
for lengua, pagina in enumerate(paginas["xnn"]):
    filas = []
    for k in (3, 5, 10, 20):
        a, b = casos["plain k=%d uniform" % k], casos["extended k=%d uniform" % k]
        filas.append("%-4d %-14s %-14s %-14s %-14s " % (
            k, "%.1f %%" % (100 * a["media"][0]), "%.1f %%" % (100 * b["media"][0]),
            "%.3f" % a["media"][1], "%.3f" % b["media"][1]) + "%d %s 15" % (b["gana"][1], ("of", "de")[lengua]))
    filas += ["%.1f %%" % (100 * casos["%s k=auto uniform" % e]["media"][0]) for e in ("extended", "plain")]
    filas.append("%.3f" % casos["geometric k=3 uniform"]["media"][1])
    esta(filas, pagina, lengua == 1)

r = lee("medidas_limpieza.json")["conjuntos"]
check(len(r) == 14, "14 conjuntos")
for lengua, pagina in enumerate(paginas["rowreliability"]):
    filas = []
    for ruido in ("0", "0.1", "0.2"):
        filas.append("  ".join("%.1f → %.1f" % tuple(
            100 * media([c["%s|%s|%s" % (ruido, regla, modelo)] for c in r.values()])
            for regla in ("nada", "erróneas")) for modelo in ("kNN", "árbol", "bosque", "logística")))
    filas += ["%.0f %%" % (100 * media([c["busca|0.05"][i] for c in r.values()])) for i in (0, 1)]
    filas.append("%.1f %%" % (100 * media([c["busca|0"][2] for c in r.values()])))
    esta(filas, pagina, lengua == 1)
fin()
