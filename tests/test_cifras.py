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
for nombre in ("xnn", "rowreliability", "neighborhoodfeatures", "enhancedlearner", "classsplitter",
               "subproblemlearner", "neighborhoodsubset", "supportconfidence"):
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

m = lee("medidas_mejoras.json")
casos = m["casos"]
check(len(m["conjuntos"]) == 15 and m["repeticiones"] == 3, "15 conjuntos, 3 repeticiones")
for pagina, formas, j in (
        ("neighborhoodfeatures", ("columnas",), 1), ("enhancedlearner", ("etiquetas", "columnas", "pesos"), 1),
        ("classsplitter", ("trozos que se ven", "trozos para igualar", "tres trozos"), 0),
        ("subproblemlearner", ("grupos por variables", "grupos por perfil", "grupos sin reparto"), 1),
        ("neighborhoodsubset", ("subconjunto",), 1)):
    filas = []
    for modelo in ("árbol", "logística", "bosque", "bayes", "kNN"):
        fila = []
        for forma in ("solo",) + formas:
            c = casos["%s|%s" % (modelo, forma)]
            fila.append("%.1f %%" % (100 * c["media"][0]) if j == 0 else "%.3f" % c["media"][j])
            if forma != "solo":
                clara = c["p"][j] < .05
                fila[-1] += " (%d–%d)%s" % (c["gana"][j], c["pierde"][j],
                                            "" if not clara else " ✓" if c["gana"][j] > c["pierde"][j] else " ✗")
        filas.append(" ".join(fila))
    if pagina == "neighborhoodsubset":
        filas.append(" %.0f %% " % (100 * m["variables"]))
    for lengua in (0, 1):
        esta(filas, " ".join(paginas[pagina][lengua].split()), lengua == 1)
for lengua in (0, 1):
    esta([" ".join("%.1f %%" % (100 * v) for v in m["soporte"][k]) for k in m["soporte"]],
         " ".join(paginas["supportconfidence"][lengua].split()), lengua == 1)
    esta(["%.2f → %.2f" % (m["numericos"]["%s|solo" % k][c], m["numericos"]["%s|grupos por variables" % k][c])
          for k in ("árbol", "lineal", "bosque", "kNN") for c in ("housing", "diabetes", "friedman")],
         paginas["subproblemlearner"][lengua], lengua == 1)
if os.path.exists(os.path.join(AQUI, "..", "README.md")):
    with open(os.path.join(AQUI, "..", "README.md"), encoding="utf-8") as f:
        en, es = f.read().split("## Español")
    a, b = casos["árbol|solo"]["media"][1], casos["árbol|etiquetas"]
    for coma, texto in enumerate((en, es)):
        esta(["%.3f" % a, "%.3f" % b["media"][1]], texto, coma)
    check(b["gana"][1] == 15 and casos["bosque|grupos por variables"]["gana"][1] == 14 and all(
        casos["%s|pesos" % k]["p"][j] > .05 or casos["%s|pesos" % k]["gana"][j] < casos["%s|pesos" % k]["pierde"][j]
        for k in ("árbol", "logística", "bosque", "bayes", "kNN") for j in range(3)), "lo que dice el README")
fin()
