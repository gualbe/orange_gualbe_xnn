# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.

"""Los workflows de Help → Example Workflows, abiertos con los widgets de verdad.

La primera parte vale para cualquier add-on del grupo; ``comprueba_contenido`` contrasta
lo que dicen las notas de estos ejemplos con lo que calculan.
"""
import os
import sys
from xml.etree import ElementTree

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
if not os.path.isdir(ASSETS):
    print("SALTADO: necesita assets/, que está en el repositorio y no en el sdist")
    sys.exit(0)
sys.path.insert(0, ASSETS)

import ejemplos_lienzo as lienzo  # noqa: E402  (antes que nada de Orange)
from generar_ejemplos import EJEMPLOS  # noqa: E402

from Orange.classification import TreeLearner  # noqa: E402
from Orange.evaluation import AUC, CA, CrossValidation  # noqa: E402
from orangecontrib.orange_gualbe_xnn.core.split import SplitLearner  # noqa: E402
from orangecontrib.orange_gualbe_xnn.core.xnn import XNNLearner  # noqa: E402

from orangecanvas.preview.scanner import preview_parse, scheme_svg_thumbnail  # noqa: E402
from orangecanvas.registry import set_global_registry  # noqa: E402

MAXIMO = 15         # segundos para abrir cada uno, con margen para un ordenador ocupado
fallos = 0


def check(bien, texto):
    global fallos
    print("  ✔" if bien else "  FAIL", texto, flush=True)
    fallos += not bien


def tabla(esquema, titulo):
    """La tabla que envía un nodo."""
    (enviada, *_) = [v for enlace in esquema.links if enlace.source_node.title == titulo
                     for v in esquema.signal_manager.link_contents(enlace).values()]
    return enviada


def nodo(esquema, titulo):
    (n,) = [n for n in esquema.nodes if n.title == titulo]
    return esquema.widget_for_node(n)


# ------------------------------------------------------- común a los add-ons
set_global_registry(lienzo.REGISTRO)
ficheros = sorted(f for f in os.listdir(lienzo.CARPETA) if f.endswith(".ows"))
check(len(ficheros) >= 3, f"hay al menos tres ejemplos ({len(ficheros)})")
check(ficheros == sorted(e["fichero"] for e in EJEMPLOS), "son los del generador")
usados, titulos, abiertos = set(), set(), {}
for ejemplo in EJEMPLOS:
    print(ejemplo["fichero"])
    ruta = os.path.join(lienzo.CARPETA, ejemplo["fichero"])
    arbol = ElementTree.parse(ruta)
    titulo, descripcion, _ = preview_parse(ruta)
    check(titulo == ejemplo["titulo"] and descripcion == ejemplo["descripcion"],
          "título y descripción")
    titulos.add(titulo)
    check(len(arbol.findall(".//annotations/text")) == len(ejemplo["notas"]) > 0, "notas")
    miniatura = scheme_svg_thumbnail(ruta)
    check(miniatura.count("<path") > len(ejemplo["nodos"]), "Orange le genera la miniatura")
    personales = lienzo.rutas_personales(ruta)
    check(not personales, f"sin rutas personales {personales or ''}")

    esquema, errores, segundos = lienzo.abre(ruta)
    check(not errores, f"se carga entero {errores or ''}")
    check((len(esquema.nodes), len(esquema.links))
          == (len(ejemplo["nodos"]), len(ejemplo["enlaces"])), "están los nodos y los enlaces")
    check(all(e.enabled for e in esquema.links), "enlaces activos")
    problemas = lienzo.revisa(esquema, ejemplo.get("avisos", ()), ejemplo.get("vacios", ()))
    check(not problemas, f"salidas con datos y sin errores {problemas or ''}")
    faltan = {n.title: lienzo.ajustes_que_faltan(esquema).get(n.title)
              for n in esquema.nodes if lienzo.es_propio(n)}
    check(not any(faltan.values()), f"fija todos los ajustes del add-on {faltan if any(faltan.values()) else ''}")
    enviados = [id(v) for e in esquema.links
                for v in esquema.signal_manager.link_contents(e).values()]
    lienzo.espera(esquema, calma=1)
    check(enviados == [id(v) for e in esquema.links
                       for v in esquema.signal_manager.link_contents(e).values()],
          "al dar por abierto el flujo ya había acabado todo el cálculo")
    check(segundos < MAXIMO, f"se abre en {segundos:.1f} s")
    usados |= {n.description.qualified_name for n in esquema.nodes if lienzo.es_propio(n)}
    abiertos[ejemplo["fichero"]] = esquema
propios = {w.qualified_name for w in lienzo.REGISTRO.widgets()
           if w.qualified_name.startswith(f"orangecontrib.{lienzo.PAQUETE}.")}
check(usados == propios, f"entre todos usan todos los widgets {propios - usados or ''}")
check(len(titulos) == len(EJEMPLOS), "títulos distintos")


# ---------------------------------------------------------- lo de este add-on
def notas(esquema, titulo):
    """{modelo: (CA, AUC)} de un Test and Score."""
    return {x.learner.name: (float(CA(x.results.value)[0]), float(AUC(x.results.value)[0]))
            for x in nodo(esquema, titulo).learners.values()}


def comprueba_contenido():
    """Cada cifra o afirmación de las notas, contrastada con lo que calcula el flujo."""
    print("Lo que dicen las notas")
    for ejemplo in EJEMPLOS:
        for *_, texto in ejemplo["notas"]:
            check(len(texto.split("\n\n")) == 2, "en los dos idiomas: " + texto[:40])
    ver, frente, limpiar, arbol, columnas, trozos = (abiertos[e["fichero"]] for e in EJEMPLOS)
    mapa = nodo(ver, "Class Space").found
    p, y = mapa.p, mapa.study.y
    check((p[y == 0, 0] > .5).all() and p[y > 0, 0].max() == 0, "1: setosa, sola en su vértice")
    w = nodo(ver, "Neighborhood Explorer")
    check("Row 71" in w._name(w.around.i) and w._class_text(w.around.i) == "Iris-versicolor"
          and w.around.foe_dist.argmin() == 2, "1: la fila 71, versicolor, tiene más cerca una virginica")
    dudosas = tabla(ver, "Row Reliability")
    check(len(dudosas) == 3 and set(dudosas.Y) == {2}, "1: tres filas raras, todas virginica")
    check(nodo(ver, "XNN").k_mode == "auto", "1: XNN elige k")

    v = notas(frente, "Test and Score")
    check([round(v[n][1], 2) for n in ("XNN", "Ordinary kNN")] == [.89, .86]
          and abs(v["XNN"][0] - v["Ordinary kNN"][0]) < .02, f"2: AUC 0,89 frente a 0,86 {v}")
    a, b = (nodo(frente, n) for n in ("XNN", "Ordinary kNN"))
    check((a.k_value, b.k_value, a.k_mode, b.k_mode, a.label, b.label)
          == (3, 3, "fixed", "fixed", "extended", "plain"), "2: tres vecinos en los dos")
    datos = a.data
    veinte = [AUC(CrossValidation(k=10, random_state=s)(datos, [
        XNNLearner(k=20), XNNLearner("plain", k=20)])) for s in range(5)]
    dif = sum(float(x[0] - x[1]) for x in veinte) / 5
    check(abs(dif) < .005, f"2: con 20 vecinos la ventaja desaparece ({dif:+.4f})")

    fiables = nodo(limpiar, "Row Reliability")
    check(fiables.aside.sum() == 20 and len(fiables.listed) == 20, "3: 20 etiquetas parecen erróneas")
    trampa, bien = notas(limpiar, "Cheating"), notas(limpiar, "Fair")
    check([round(100 * x) for x in (trampa["Tree"][0], bien["Tree"][0], bien["Clean tree"][0])] == [84, 75, 77],
          f"3: 84 % con trampa; del 75 % al 77 % sin ella {trampa} {bien}")

    v = notas(arbol, "Test and Score")
    check([round(v[n][1], 2) for n in ("Tree", "Extended labels", "By groups")] == [.71, .82, .82]
          and max(abs(v[n][0] - v["Tree"][0]) for n in v) < .025, f"4: AUC 0,71 y 0,82 {v}")
    w = nodo(arbol, "Support & Confidence")
    t, i = w.trust(), w.at()
    check(w.names[w.which] == "By groups" and w.sure_percent == 80 and
          [round(100 * x) for x in (t.support[i], t.confidence[i], t.accuracy)] == [80, 82, 76],
          "4: contesta al 80 % y acierta el 82 %, no el 76 %")

    v = notas(columnas, "Test and Score")
    check([round(v[n][1], 2) for n in ("kNN, all", "kNN, chosen", "Tree", "Tree, new columns")]
          == [.89, .89, .71, .74], f"5: AUC 0,89 con todas y con las elegidas; el árbol, de 0,71 a 0,74 {v}")
    check(nodo(columnas, "Neighborhood Subset").kept() == 6, "5: 6 variables de 13")

    v = notas(trozos, "Test and Score")
    check([round(x[1], 2) for x in v.values()] == [.70, .76], f"6: AUC 0,70 y 0,76 {v}")
    w = nodo(trozos, "Class Splitter")
    check([len(w.found.look.split.pieces(c)) for c in (0, 1)] == [4, 4], "6: 4 zonas en cada clase")
    datos, solo = w.data, TreeLearner()
    a, b = AUC(CrossValidation(k=10, random_state=0)(datos, [solo, SplitLearner(solo, "seen")]))
    check(b < a + .005, f"6: el árbol no gana nada ({a:.3f} y {b:.3f})")

comprueba_contenido()
print("OK" if not fallos else f"FAIL: {fallos}", flush=True)
lienzo.termina(1 if fallos else 0)
