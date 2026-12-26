# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Capturas de los widgets para la ayuda y el README, sin enseñar ventanas.

    /Applications/Orange.app/Contents/MacOS/python assets/capturas_ayuda.py es
    /Applications/Orange.app/Contents/MacOS/python assets/capturas_ayuda.py en [carpeta]

Con una carpeta, las deja en ella en vez de en ``doc/images``.
"""
import os
import sys
import tempfile
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from orangewidget.settings import set_widget_settings_dir_components  # noqa: E402

TEMPORAL = tempfile.TemporaryDirectory()
set_widget_settings_dir_components(TEMPORAL.name, "capturas")
os.environ["XDG_CONFIG_HOME"] = TEMPORAL.name

from AnyQt.QtCore import Qt                              # noqa: E402
from AnyQt.QtWidgets import QApplication                 # noqa: E402

from PIL import Image                                    # noqa: E402

import numpy as np                                       # noqa: E402
from Orange.classification import (LogisticRegressionLearner, NaiveBayesLearner,  # noqa: E402
                                   RandomForestLearner, TreeLearner)
from Orange.data import ContinuousVariable, DiscreteVariable, Domain, Table  # noqa: E402
from Orange.evaluation import CrossValidation, Results   # noqa: E402
from orangecontrib.orange_gualbe_xnn import i18n         # noqa: E402
from orangecontrib.orange_gualbe_xnn.widgets import (  # noqa: E402
    owclassspace, owclasssplitter, owenhancedlearner, owneighborhoodexplorer, owneighborhoodfeatures,
    owneighborhoodsubset, owrowreliability, owsubproblemlearner, owsupportconfidence, owxnn)

IDIOMA = sys.argv[1]
SALIDA = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RAIZ, "doc", "images")
i18n.write_help_pref = lambda lang: None

app = QApplication([])
i18n.set_language(IDIOMA, persist=False)
os.makedirs(SALIDA, exist_ok=True)


def calcula(w):
    fin, quieto = time.time() + 60, 0
    while quieto < 15 and time.time() < fin:
        app.processEvents()
        time.sleep(.01)
        quieto = 0 if w.task is not None else quieto + 1


def abre(modulo, clase, datos, modelo=None, **ajustes):
    cls = getattr(modulo, clase)
    w = cls.__new__(cls, stored_settings=ajustes)
    w.__init__()
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    w.show()
    w.resize(w.sizeHint())                  # antes de show() no tiene efecto
    if modelo is not None:
        w.set_learner(modelo)
    if isinstance(datos, Results):
        w.set_results(datos)
    else:
        w.set_data(Table(datos) if isinstance(datos, str) else datos)
    if hasattr(w, "handleNewSignals"):
        w.handleNewSignals()
    calcula(w)
    return w


def captura(w, nombre):
    calcula(w)
    imagen = w.grab().toImage()
    if imagen.width() > 1600:               # las de pantalla Retina ocupan el triple
        imagen = imagen.scaledToWidth(1600, Qt.TransformationMode.SmoothTransformation)
    ruta = os.path.join(SALIDA, f"{nombre}_{IDIOMA}.png")
    imagen.save(ruta, "PNG", 0)
    with Image.open(ruta) as foto:          # 256 colores, sin perder los que ocupan poco
        chica = foto.convert("RGB").quantize(256, Image.Quantize.MAXCOVERAGE, kmeans=1,
                                             dither=Image.Dither.NONE)
    chica.save(ruta, optimize=True)
    print(os.path.basename(ruta), os.path.getsize(ruta) // 1024, "kB",
          [str(m) for g in w.message_groups for m in g.active], flush=True)
    w.onDeleteWidget()


w = abre(owclassspace, "OWClassSpace", "iris")
w.map_view.point(77)
captura(w, "classspace")
captura(abre(owclassspace, "OWClassSpace", "heart_disease", k=15), "classspace_two")
captura(abre(owclassspace, "OWClassSpace", "zoo", k=5), "classspace_many")
w = abre(owneighborhoodexplorer, "OWNeighborhoodExplorer", "iris")
w.go(70)
captura(w, "neighborhoodexplorer")
captura(abre(owxnn, "OWXNN", "heart_disease", k_value=3), "xnn")
captura(abre(owrowreliability, "OWRowReliability", "heart_disease", take_wrong=True), "rowreliability")
corazon = Table("heart_disease")
arbol = TreeLearner(min_samples_leaf=2, max_depth=100, sufficient_majority=.95)
captura(abre(owneighborhoodfeatures, "OWNeighborhoodFeatures", corazon), "neighborhoodfeatures")
captura(abre(owenhancedlearner, "OWEnhancedLearner", corazon, arbol), "enhancedlearner")
# datos inventados: una clase en tres sitios
sitios = (((0, 0), 90, 0), ((5, 0), 80, 0), ((0, 5), 70, 0), ((4.2, 4.4), 60, 1), ((2.4, 2.2), 50, 1),
          ((-1.5, 2.5), 40, 2))
azar = np.random.default_rng(1)
animales = Table.from_numpy(
    Domain([ContinuousVariable("width"), ContinuousVariable("height")],
           DiscreteVariable("kind", ("bird", "fish", "plant"))),
    np.vstack([azar.normal(size=(n, 2)) * .75 + s for s, n, _ in sitios]),
    np.concatenate([np.full(n, c, float) for _, n, c in sitios]))
captura(abre(owclasssplitter, "OWClassSplitter", animales, LogisticRegressionLearner()), "classsplitter")
captura(abre(owsubproblemlearner, "OWSubproblemLearner", corazon, arbol), "subproblemlearner")
captura(abre(owneighborhoodsubset, "OWNeighborhoodSubset", corazon), "neighborhoodsubset")
captura(abre(owsupportconfidence, "OWSupportConfidence", CrossValidation(
    k=10, random_state=0, store_data=True)(corazon, [
        LogisticRegressionLearner(), RandomForestLearner(random_state=0), arbol])), "supportconfidence")
os._exit(0)                                 # Qt a veces falla al cerrarse
