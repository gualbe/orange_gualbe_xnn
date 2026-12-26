# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Lo que deben cumplir los diez widgets: nombres, textos que caben, idioma, ajustes, informe y
memoria."""
from _util import check, fin
from _qt import abre, app, cierra, espera, eventos, mensajes

import gc
import inspect
import os
import re
import weakref

from AnyQt.QtCore import QEvent
from AnyQt.QtSvg import QSvgRenderer
from AnyQt.QtWidgets import (QAbstractButton, QCheckBox, QComboBox, QGroupBox, QLabel, QPushButton,
                             QRadioButton, QScrollArea, QStyle, QStyleOptionButton)
from Orange.classification import NaiveBayesLearner, TreeLearner
from Orange.data import Table
from Orange.evaluation import CrossValidation
from Orange.widgets.settings import Setting
from Orange.widgets.widget import OWWidget

from orangecontrib.orange_gualbe_xnn import i18n, widgets
from orangecontrib.orange_gualbe_xnn.widgets import _common as c
from orangecontrib.orange_gualbe_xnn.widgets._table import Table as TableView
from orangecontrib.orange_gualbe_xnn.widgets._i18n_qt import switch_language
from orangecontrib.orange_gualbe_xnn.widgets.owclassspace import OWClassSpace
from orangecontrib.orange_gualbe_xnn.widgets.owclasssplitter import OWClassSplitter
from orangecontrib.orange_gualbe_xnn.widgets.owenhancedlearner import OWEnhancedLearner
from orangecontrib.orange_gualbe_xnn.widgets.owneighborhoodexplorer import OWNeighborhoodExplorer
from orangecontrib.orange_gualbe_xnn.widgets.owneighborhoodfeatures import OWNeighborhoodFeatures
from orangecontrib.orange_gualbe_xnn.widgets.owneighborhoodsubset import OWNeighborhoodSubset
from orangecontrib.orange_gualbe_xnn.widgets.owrowreliability import OWRowReliability
from orangecontrib.orange_gualbe_xnn.widgets.owsubproblemlearner import OWSubproblemLearner
from orangecontrib.orange_gualbe_xnn.widgets.owsupportconfidence import OWSupportConfidence
from orangecontrib.orange_gualbe_xnn.widgets.owxnn import OWXNN

MEJORAN = [OWEnhancedLearner, OWClassSplitter, OWSubproblemLearner]
TODOS = [OWClassSpace, OWNeighborhoodExplorer, OWXNN, OWRowReliability, OWNeighborhoodFeatures,
         OWNeighborhoodSubset, OWSupportConfidence] + MEJORAN
datos, zoo = Table("iris"), Table("zoo")


def pon(w, data):
    if isinstance(w, OWSupportConfidence):
        w.set_results(None if data is None else CrossValidation(k=3, store_data=True)(
            data, [NaiveBayesLearner(), TreeLearner()]))
        return
    if type(w) in MEJORAN:
        w.set_learner(NaiveBayesLearner())
    w.set_data(data)
    w.handleNewSignals()


# - declaración -
aqui = os.path.dirname(widgets.__file__)
check([w.name for w in sorted(TODOS, key=lambda w: w.priority)] == [
    "Class Space", "Neighborhood Explorer", "XNN", "Row Reliability", "Neighborhood Features", "Enhanced Learner",
    "Class Splitter", "Subproblem Learner", "Neighborhood Subset", "Support & Confidence"],
      "nombres y orden")
for icono in [w.icon for w in TODOS] + [widgets.ICON]:
    ruta = os.path.join(aqui, icono)
    svg = open(ruta, encoding="utf-8").read() if os.path.exists(ruta) else ""
    colores = set(re.findall("#[0-9A-Fa-f]{6}", svg))
    check(QSvgRenderer(ruta).isValid() and 'viewBox="0 0 48 48"' in svg and "<rect" not in svg
          and colores <= {"#333333", "#666666", "#B2B2B2", "#FFFFFF"}, "icono " + icono)
metodos = {n for n, v in inspect.getmembers(OWWidget) if callable(v)}
for cls in TODOS:
    propios = {n for n, v in vars(cls).items() if isinstance(v, Setting)}
    check(not propios & metodos, "%s: ajustes sin nombre de método" % cls.name)

# - formatos -
i18n.set_language("en", persist=False)
check([c.num(1234.5, 1), c.percent(.123, 1), c.num(float("nan"))]
      == ["1,234.5", "12.3\u00a0%", "–"], "formatos en inglés")
i18n.set_language("es", persist=False)
check([c.num(1234.5, 1), c.num(-.5, 1), c.num(-.001, 1)] == ["1.234,5", "−0,5", "0,0"], "y en español")


# - los textos caben: panel, botones, casillas, desplegables y etiquetas -
def cortados(w):
    out = []
    for b in w.controlArea.findChildren(QAbstractButton):
        if not b.isVisible() or not b.text() or not isinstance(b, (QCheckBox, QRadioButton,
                                                                   QPushButton)):
            continue
        opt = QStyleOptionButton()
        b.initStyleOption(opt)
        que = QStyle.SubElement.SE_CheckBoxContents if isinstance(b, QCheckBox) else \
            QStyle.SubElement.SE_RadioButtonContents if isinstance(b, QRadioButton) else \
            QStyle.SubElement.SE_PushButtonContents
        sitio = b.style().subElementRect(que, opt, b).width()
        falta = b.fontMetrics().horizontalAdvance(b.text()) - sitio
        if falta > 0:
            out.append((b.text(), falta))
    for l_ in w.controlArea.findChildren(QLabel):
        if l_.isVisible() and l_.text() and not l_.wordWrap() \
                and l_.width() < l_.sizeHint().width():
            out.append((l_.text(), l_.sizeHint().width() - l_.width()))
    for cb in w.controlArea.findChildren(QComboBox):
        # vale lo que hay elegido: los nombres de columnas pueden ser de cualquier largo
        falta = cb.fontMetrics().horizontalAdvance(cb.currentText()) - (cb.width() - 34)
        if cb.isVisible() and falta > 0:
            out.append((cb.currentText(), falta))
    return out


VARIANTES = [(OWClassSpace, {"form": "blended"}), (OWClassSpace, {"k": 5, "focus": "mammal"}),
             (OWNeighborhoodExplorer, {}), (OWNeighborhoodExplorer, {"metric_key": "gower"}), (OWXNN, {}),
             (OWXNN, {"k_mode": "row", "label": "geometric"}),
             (OWRowReliability, {"take_rare": True, "take_wrong": True}),
             (OWNeighborhoodFeatures, {"with_own": True}), (OWEnhancedLearner, {}),
             (OWEnhancedLearner, {"way": "columns"}), (OWEnhancedLearner, {"way": "weights"}),
             (OWClassSplitter, {"mode": "equal"}), (OWClassSplitter, {"mode": "seen"}),
             (OWSubproblemLearner, {"source": "profile"}), (OWNeighborhoodSubset, {"size_mode": "given"}),
             (OWSupportConfidence, {"rule": "accuracy"})]
for idioma in ("es", "en"):
    i18n.set_language(idioma, persist=False)
    for cls, ajustes in VARIANTES:
        w, _ = abre(cls, dict(ajustes))
        w.show()
        eventos()
        pon(w, zoo if "k" in ajustes or "metric_key" in ajustes else datos)
        espera(w)
        for ancho, alto in ((w.sizeHint().width(), w.sizeHint().height()), (640, 480)):
            w.resize(ancho, alto)
            eventos()
            panel = w.controlArea
            while not isinstance(panel, QScrollArea):
                panel = panel.parentWidget()
            mal = cortados(w)
            check(w.controlArea.width() - 4 <= panel.viewport().width() and not mal,
                  "%s %s (%s, %d×%d): cabe todo %s" % (
                      cls.name, list(ajustes.values()), idioma, w.width(), w.height(),
                      mal or (w.controlArea.width(), panel.viewport().width())))
        check(w.width() <= 760 and w.height() <= 560, "%s: se puede dejar pequeña (%d×%d)" % (
            cls.name, w.width(), w.height()))
        cierra(w)

# - ajustes que no valen -
MALOS = {
    OWClassSpace: dict(form="x", k=0, by_distance="no", own_percent=None, focus=3, chosen=[1], metric_key=7,
                       scaling_key="z"),
    OWNeighborhoodExplorer: dict(k="muchos", position=-4, metric_key=None),
    OWXNN: dict(label=1, own_percent=900, profile_k=float("nan"), k_mode="?", k_value=-1, k_most="a",
                choose_by=0, given_name=5),
    OWRowReliability: dict(k=[], threshold="x", show_rows=2, take_wrong=3, by_hand=[[1, 2], [[5, True]]]),
    OWNeighborhoodFeatures: dict(k=0, use_shares=None, with_own="x", metric_key=3),
    OWEnhancedLearner: dict(way="x", k="z", own_percent=-1, class_measure="rmse", number_measure=0, given_name=None),
    OWClassSplitter: dict(mode=1, parts=99, seed=-1, scaling_key="x"),
    OWSubproblemLearner: dict(source="x", groups=0, soft="no", k=None, seed="a"),
    OWNeighborhoodSubset: dict(metric_key="cosine", k=-1, most=0, size_mode="x", wanted=None),
    OWSupportConfidence: dict(rule="x", sure_percent=200, share_percent=None, right_percent="a", model_name=4)}
for cls, malos in MALOS.items():
    w, out = abre(cls, malos)
    pon(w, datos)
    w.show()
    bien = espera(w)
    check(bien and not w.Error.active and any(v is not None for v in out.values()),
          "%s: se abre con ajustes no válidos y funciona %s" % (cls.name, mensajes(w)))
    cierra(w)

# - idioma en caliente, informe, cierre con una tarea en marcha y memoria -
for cls in TODOS:
    w, out = abre(cls)
    w.show()
    pon(w, datos)
    espera(w)
    switch_language("es")
    espera(w)
    titulos = {b.title() for b in w.controlArea.findChildren(QGroupBox) if b.title()}
    check(titulos and titulos <= set(i18n.ES.values()), "%s: en español %s" % (
        cls.name, sorted(titulos)[:3]))
    check(w.locale().toString(1.5) == "1,5", "%s: coma decimal" % cls.name)
    w.create_report_html()
    w.send_report()
    check(True, "%s: informe" % cls.name)
    switch_language("en")
    espera(w)
    pon(w, None)
    pon(w, datos)
    ref = weakref.ref(w)
    cierra(w)
    del w, out
    for _ in range(3):
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        eventos()
        gc.collect()
    check(ref() is None, "%s: no se queda en memoria" % cls.name)
# las barras son lo que se mira: con textos largos ceden los textos
w, _ = abre(OWNeighborhoodExplorer, metric_key="gower")
pon(w, Table("heart_disease"))
espera(w)
for t in w.findChildren(TableView):
    if t.isVisibleTo(w):
        check(t.horizontalHeader().length() <= t.viewport().width() + 1, "las columnas caben: %d de %d" % (
            t.horizontalHeader().length(), t.viewport().width()))
cierra(w)
check(not i18n.missing_keys(), "nada sin traducir %s" % i18n.missing_keys())
fin()
