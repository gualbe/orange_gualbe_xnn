# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Los diez widgets en un workflow de Orange, como en el lienzo: crear, conectar, guardar y volver
a abrir. Los tests que crean el widget a mano no ven los fallos del lienzo."""
import io
import os
import sys
import time
import traceback

# Aquí se comprueban las conexiones, no la velocidad de Orange: con el ordenador ocupado, su Test and
# Score tarda minutos, porque OpenBLAS se reparte entre todos los procesadores
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import _qt  # noqa: E402
from _util import check, fin

import numpy as np
from AnyQt.QtWidgets import QDialog
from Orange.canvas.config import Config
from Orange.widgets.widget import OWWidget
from orangecanvas import config
from orangecanvas.registry import WidgetRegistry
from orangecanvas.scheme import SchemeLink, SchemeNode
from orangecanvas.scheme.readwrite import scheme_load
from orangewidget.workflow.discovery import WidgetDiscovery
from orangewidget.workflow.widgetsscheme import WidgetsScheme

NUESTRO = "orangecontrib.orange_gualbe_xnn"
MODULOS = ["_fuente", "Orange.widgets.evaluate.owtestandscore", "Orange.widgets.evaluate.owpredictions",
           "Orange.widgets.model.owstack", "Orange.widgets.model.owlogisticregression",
           "Orange.widgets.data.owtable", "Orange.widgets.model.owsavemodel"] + [
    NUESTRO + ".widgets.ow" + m for m in (
        "classspace", "neighborhoodexplorer", "xnn", "rowreliability", "neighborhoodfeatures", "enhancedlearner",
        "classsplitter", "subproblemlearner", "neighborhoodsubset", "supportconfidence")]
# lo que un widget de Orange redefine a propósito
A_PROPOSITO = {"Error", "Warning", "Information", "Inputs", "Outputs", "name", "description",
               "icon", "priority", "keywords", "settingsHandler", "settings_version", "sizeHint",
               "want_main_area", "changeEvent", "handleNewSignals", "onDeleteWidget",
               "send_report"}


def main():
    errores = []

    def apunta(tipo, valor, traza):
        errores.append("".join(traceback.format_exception(tipo, valor, traza)))
    sys.excepthook = apunta             # lo que falla dentro de una señal de Qt acaba aquí

    config.set_default(Config())
    registro = WidgetRegistry()
    descubre = WidgetDiscovery(registro)
    for m in MODULOS:
        descubre.process_widget_module(m, category_name="Prueba")
    widgets = {w.qualified_name.rsplit(".", 1)[-1]: w for w in registro.widgets()}
    check(len(widgets) == len(MODULOS), "Orange descubre todos los widgets")

    def abre():
        s = WidgetsScheme()
        s.widget_manager.set_creation_policy(s.widget_manager.Immediate)
        return s

    def el(esquema, clase):
        return esquema.widget_for_node(next(
            n for n in esquema.nodes if n.description.qualified_name.endswith("." + clase)))

    def hasta(condicion, segundos=40):
        t = time.monotonic()
        while not condicion() and time.monotonic() - t < segundos:
            _qt.app.processEvents()
            time.sleep(.005)
        return condicion()

    s = abre()
    nodos = {k: SchemeNode(w) for k, w in widgets.items()}
    for n in nodos.values():
        s.add_node(n)
    check(not errores, "el lienzo crea los widgets sin errores")
    for de, salida, a, entrada in (
            ("OWFuente", "Data", "OWClassSpace", "Data"),
            ("OWFuente", "Data", "OWNeighborhoodExplorer", "Data"),
            ("OWClassSpace", "Selected Data", "OWNeighborhoodExplorer", "New Data"),
            ("OWClassSpace", "Data", "OWTable", "Data"),
            ("OWFuente", "Data", "OWRowReliability", "Data"),
            ("OWFuente", "Data", "OWXNN", "Data"),
            ("OWRowReliability", "Preprocessor", "OWXNN", "Preprocessor"),
            ("OWFuente", "Data", "OWTestAndScore", "Data"),
            ("OWXNN", "Learner", "OWTestAndScore", "Learner"),
            ("OWXNN", "Learner", "OWStackedLearner", "Learners"),
            ("OWLogisticRegression", "Learner", "OWStackedLearner", "Learners"),
            ("OWStackedLearner", "Learner", "OWTestAndScore", "Learner"),
            ("OWFuente", "Data", "OWPredictions", "Data"),
            ("OWXNN", "Model", "OWSaveModel", "Model"),
            ("OWXNN", "Model", "OWPredictions", "Predictors")):
        s.add_link(SchemeLink(nodos[de], nodos[de].output_channel(salida),
                              nodos[a], nodos[a].input_channel(entrada)))
    # los que mejoran otros modelos, uno detrás de otro
    for de, salida, a, entrada in (
            ("OWFuente", "Data", "OWNeighborhoodSubset", "Data"),
            ("OWNeighborhoodSubset", "Data", "OWNeighborhoodFeatures", "Data"),
            ("OWFuente", "Data", "OWEnhancedLearner", "Data"),
            ("OWLogisticRegression", "Learner", "OWEnhancedLearner", "Learner"),
            ("OWFuente", "Data", "OWClassSplitter", "Data"),
            ("OWEnhancedLearner", "Learner", "OWClassSplitter", "Learner"),
            ("OWFuente", "Data", "OWSubproblemLearner", "Data"),
            ("OWClassSplitter", "Learner", "OWSubproblemLearner", "Learner"),
            ("OWNeighborhoodFeatures", "Preprocessor", "OWLogisticRegression", "Preprocessor"),
            ("OWTestAndScore", "Evaluation Results", "OWSupportConfidence", "Evaluation Results")):
        s.add_link(SchemeLink(nodos[de], nodos[de].output_channel(salida),
                              nodos[a], nodos[a].input_channel(entrada)))
    for clase in ("OWClassSpace", "OWNeighborhoodExplorer", "OWRowReliability", "OWXNN", "OWNeighborhoodSubset",
                  "OWNeighborhoodFeatures", "OWEnhancedLearner", "OWClassSplitter", "OWSubproblemLearner"):
        check(hasta(lambda c=clase: el(s, c).found is not None), "%s calcula" % clase)
    prueba = el(s, "OWTestAndScore")
    check(hasta(lambda: len(prueba.learners) == 2 and all(
        x.results is not None and x.results.success for x in map(lambda k: prueba.learners[k], prueba.learners))),
        "Test and Score prueba XNN y la pila que lo lleva")
    for clase in ("OWEnhancedLearner", "OWClassSplitter", "OWSubproblemLearner"):
        check(hasta(lambda c=clase: el(s, c).found is not None and el(s, c).found.model is not None
                    and el(s, c).found.versus is not None) and not el(s, clase).found.versus.errors,
              "%s mejora un modelo que ya viene envuelto" % clase)
    seguro = el(s, "OWSupportConfidence")
    check(hasta(lambda: len(seguro.trusts) == 2) and seguro.results.data is not None,
          "Support & Confidence lee los resultados de Test and Score")
    mapa, vecinos = el(s, "OWClassSpace"), el(s, "OWNeighborhoodExplorer")
    mapa.select(np.arange(150) == 70)
    check(hasta(lambda: vecinos.found is not None and len(vecinos.found.at) == 1
                and vecinos.around.i == 70 and 70 not in vecinos.around.rows),
          "la fila elegida en el mapa se mira en el explorador, sin contarse a sí misma")
    dice = el(s, "OWPredictions")
    check(hasta(lambda: dice.predictors and dice.predictors[0].results is not None
                and not isinstance(dice.predictors[0].results, str)), "Predictions usa el modelo")
    fiable = el(s, "OWRowReliability")
    fiable.take_rare = True
    fiable._rules_changed()
    check(hasta(lambda: el(s, "OWXNN").preprocessor.kinds == (2,)) and hasta(
        lambda: el(s, "OWXNN").task is None and el(s, "OWXNN").found.rows == 147),
        "el preprocesador limpia el entrenamiento de XNN")

    el(s, "OWXNN").k_value = 7
    archivo = io.BytesIO()
    s.sync_node_properties()
    s.save_to(archivo, pretty=True, pickle_fallback=True)
    check(NUESTRO.encode() in archivo.getvalue() and b'format="pickle"' not in "".join(
        l for l in archivo.getvalue().decode().splitlines(True) if "xnn" in l).encode(),
        "el workflow se guarda")
    archivo.seek(0)
    otro, fallos = abre(), []
    scheme_load(otro, archivo, registry=registro, error_handler=fallos.append)
    check(not fallos and len(otro.links) == len(s.links)
          and el(otro, "OWXNN").k_value == 7, "y se vuelve a abrir con sus ajustes")
    check(hasta(lambda: el(otro, "OWNeighborhoodExplorer").found is not None and len(
        el(otro, "OWNeighborhoodExplorer").found.at) == 1), "y la selección sigue ahí")

    for clase in (c for c in widgets if NUESTRO in widgets[c].qualified_name):
        w = el(s, clase)
        propios = {n for k in type(w).__mro__ if k.__module__.startswith(NUESTRO)
                   for n in vars(k) if not n.startswith("__")}
        tapados = {n for n in propios if hasattr(OWWidget, n)} - A_PROPOSITO
        tapados |= {n for n in vars(w) if hasattr(QDialog, n)}
        check(not tapados, "%s no tapa nada de Qt ni de Orange %s" % (clase, sorted(tapados)))
    for e in errores:
        print(e)
    check(not errores, "ningún error en todo el recorrido")
    s.clear()
    otro.clear()
    _qt.eventos()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        check(False, traceback.format_exc())      # main() cambia el excepthook
    fin()
