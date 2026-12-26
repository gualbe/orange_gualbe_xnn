# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Lo que hace cada widget: con datos normales, con los raros y al usarlo."""
from _util import check, fin, grupos, parecido, tabla
from _qt import abre, cierra, espera, eventos, mensajes

import pickle
import sys

import numpy as np
from AnyQt.QtCore import Qt
from Orange.data import Domain, StringVariable, Table
from Orange.evaluation import CrossValidation

from orangecontrib.orange_gualbe_xnn.core.xnn import XNNLearner
from orangecontrib.orange_gualbe_xnn.widgets.owclassspace import OWClassSpace
from orangecontrib.orange_gualbe_xnn.widgets.owneighborhoodexplorer import OWNeighborhoodExplorer
from orangecontrib.orange_gualbe_xnn.widgets.owrowreliability import OWRowReliability
from orangecontrib.orange_gualbe_xnn.widgets.owxnn import OWXNN

TODOS = [OWClassSpace, OWNeighborhoodExplorer, OWXNN, OWRowReliability]
iris, NADA, SHIFT = Table("iris"), Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.ShiftModifier


def pon(w, data):
    w.set_data(data)
    w.handleNewSignals()
    return espera(w)


# - datos raros: cada widget calcula o dice qué falta, sin romperse -
x, y = grupos(60, 3, 3)
hueca = x.copy()
hueca[:, 1] = np.nan
con_huecos = x.copy()
con_huecos[::4, 0] = np.nan
sin_algunas = np.where(np.arange(60) % 5 == 0, np.nan, y)
muchas = tabla(*grupos(240, 4, 24), ["c%d" % i for i in range(24)])
RAROS = {
    "dos clases": (tabla(x, y > 0, ["no", "sí"]), "1111"),
    "24 clases": (muchas, "1111"),
    "sin clase": (tabla(x), "0100"),
    "clase numérica": (tabla(x, x[:, 0]), "0110"),
    "una fila": (tabla(x[:1], y[:1], list("abc")), "0000"),
    "dos filas": (tabla(x[:2], y[:2], list("abc")), "1111"),
    "sin filas": (tabla(x, y, list("abc"))[:0], "0000"),
    "una columna vacía": (tabla(hueca, y, list("abc")), "1111"),
    "todas vacías": (tabla(np.full((60, 2), np.nan), y, list("abc")), "0000"),
    "huecos": (tabla(con_huecos, y, list("abc")), "1111"),
    "filas sin clase": (tabla(x, sin_algunas, list("abc")), "1111"),
    "una sola clase": (tabla(x, y * 0, list("abc")), "0110"),
    "clases que no salen": (tabla(x, y % 2, ["a", "b", "vacía", "otra"]), "1111"),
    "todas iguales": (tabla(np.ones((30, 2)), y[:30], list("abc")), "0000"),
    "una clase con una fila": (tabla(x, np.r_[2, y[1:] % 2], list("abc")), "1111"),
    "sin variables": (tabla(x, y, list("abc")).transform(Domain([], iris.domain.class_var)), "0000")}
for nombre, (t, calcula) in RAROS.items():
    for cls, si in zip(TODOS, calcula):
        w, out = abre(cls)
        w.show()
        bien = pon(w, t)
        eventos()
        hecho = w.found is not None
        dicho = bool(w.Error.active)
        check(bien and hecho == (si == "1") and hecho != dicho,
              "%s con %s: %s" % (cls.name, nombre, "calcula" if hecho else mensajes(w)))
        w.send_report()
        cierra(w)

# - Class Space -
w, out = abre(OWClassSpace)
pon(w, iris)
d = out["annotated"]
check(len(d) == 150 and out["selected"] is None and d.domain.attributes == iris.domain.attributes
      and [v.name for v in d.domain.metas[-3:]] == ["XNN x", "XNN y", "Selected"],
      "Data lleva el perfil en las metas y ninguna variable nueva")
p = np.c_[[d.get_column("XNN p(%s)" % v) for v in iris.domain.class_var.values]].T
parecido(p.sum(1), np.ones(150), "los perfiles suman 1", 1e-9)
antes = w.xy.copy()
check(len(np.unique(np.round(antes, 6), axis=0)) == 150, "ninguna fila tapa a otra")
w.map_view.pointed.emit(70)
check("71" in w.detail.text() and "Iris-versicolor" in w.detail.text() and len(w.ring.data) == 1,
      "al señalar una fila sale su perfil")
w.map_view.pointed.emit(-1)
box = antes[60]
w.map_view._boxed((box[0] - .001, box[0] + .001, box[1] - .001, box[1] + .001), NADA)
check(list(out["selected"].ids) == [iris.ids[60]], "el rectángulo elige las filas que se ven dentro")
w.map_view.picked.emit(np.array([3]), SHIFT)
check(list(out["selected"].ids) == [iris.ids[3], iris.ids[60]]
      and out["annotated"].get_column("Selected").sum() == 2, "Mayúsculas añade")
guardado = w.settingsHandler.pack_data(w)
w2, out2 = abre(OWClassSpace, pickle.loads(pickle.dumps(guardado)))
pon(w2, iris)
check(len(out2["selected"]) == 2, "la selección se guarda con el flujo")
pon(w2, iris[:100])
check(out2["selected"] is None, "y no pasa a otra tabla")
w.map_view.picked.emit(np.zeros(0, int), NADA)
check(out["selected"] is None, "un clic en un hueco no deja ninguna")
orden = np.random.default_rng(3).permutation(150)
pon(w, iris[orden])
parecido(np.sort(w.xy, axis=0), np.sort(antes, axis=0), "el dibujo no depende del orden de las filas", 1e-9)
zoo = Table("zoo")
pon(w, zoo)
check(not w.many_box.isHidden() and "%" in w.many_note.text(), "con siete clases dice lo que se pierde")
w.focus_combo.setCurrentIndex(1)
w._focused(1)
check(w.layout_.kind == "triangle" and w.focus == w.found.var.values[w.found.present[0]],
      "y se puede mirar una contra el resto")
barajada = iris.copy()
with barajada.unlocked():
    barajada.Y = np.random.default_rng(0).permutation(barajada.Y)
pon(w, barajada)
check(abs(w.found.mean - w.found.chance) < .06 and "hardly" in w.summary_text(),
      "con las clases barajadas lo dice: %.2f frente a %.2f" % (w.found.mean, w.found.chance))
cierra(w, w2)

# - Neighborhood Explorer -
w, out = abre(OWNeighborhoodExplorer)
pon(w, iris)
w.go(70)
a = w.around
d = np.sqrt((((iris.X - iris.X[70]) / iris.X.std(0)) ** 2).sum(1))
d[70] = np.inf
parecido(a.dist[:10], np.sort(d)[:10], "las distancias son las de verdad", 1e-9)
check(70 not in a.rows and list(out["row"].ids) == [iris.ids[70]] and len(out["neighbors"]) == len(a.rows)
      and out["neighbors"].domain.attributes == iris.domain.attributes, "salen la fila y sus vecinos")
check(all(a.foe[c] == np.where(iris.Y == c, d, np.inf).argmin() for c in range(3)), "la más cercana de cada clase")
check(a.foe[2] == w.other and w.part_table.rows.rowCount() == 4, "se compara con la más cercana de otra clase")
w.near_table.pointed.emit(1)
check(w.other == a.rows[1], "o con la que se pulse")
radio = np.hypot(*w.wheel.xy.T)[:len(a.rows)]
parecido(radio, a.dist, "en el dibujo, la distancia al centro es la real", 1e-9)
w.set_new(iris[[5, 90]])
w.handleNewSignals()
espera(w)
w.go(1)
check(w.around.i == 90 and len(w.found.data) == 150, "New Data con filas de Data: son las mismas")
nueva = Table.from_numpy(Domain(iris.domain.attributes), iris.X[:3] + .01)
w.set_new(nueva)
w.handleNewSignals()
espera(w)
w.go(0)
check(w.around.i == 150 and w.around.rows.max() < 150 and "New row 1" in w.who.text()
      and w.around.support.argmax() == 0, "y con otras, se buscan sus vecinos en Data")
cierra(w)

# - XNN -
w, out = abre(OWXNN)
espera(w)
check(isinstance(out["learner"], XNNLearner) and out["learner"].name == "XNN", "el Learner sale sin datos")
pon(w, iris)
check(out["model"](iris[:5]).tolist() == [0] * 5 and w.found.k == 5 and "Test and Score" in w.verdict.text(),
      "el modelo predice")
k5 = w.found
w.k_mode, w.given_name = "auto", "mío"
w.run()
espera(w)
check(out["learner"].k_mode == "auto" and out["model"].name == out["learner"].name == "mío"
      and w.found.k == w.found.ks[w.found.xnn["quadratic"].argmin()], "k elegido: el del mínimo de la curva")
parecido(w.found.xnn["quadratic"], k5.xnn["quadratic"][:30], "la curva no depende de cómo se elija k", 1e-6)
r = CrossValidation(k=3)(iris, [out["learner"]])
check((r.predicted[0] == r.actual).mean() > .9, "el Learner enviado vale para validar")
w.label = "plain"
w.run()
espera(w)
check(np.allclose(w.found.xnn["quadratic"], w.found.plain["quadratic"]), "con la etiqueta sola es el kNN normal")
pon(w, barajada)
check("does not improve" in w.verdict.text(), "con las clases barajadas dice que no mejora")
cierra(w)

# - Row Reliability -
xg, yg = grupos(300, 4, 3, 5.)
mal = np.random.default_rng(1).choice(300, 15, False)
yg = yg.copy()
yg[mal] = (yg[mal] + 1) % 3
t = tabla(xg, yg, list("abc"))
w, out = abre(OWRowReliability)
pon(w, t)
check(len(out["reliable"]) == 300 and out["doubtful"] is None and not w.aside.any(), "de entrada no quita nada")
check(set(mal) <= set(w.listed.tolist()) and len(w.listed) <= 25,
      "la tabla enseña las 15 etiquetas cambiadas (de %d filas)" % len(w.listed))
w.take_wrong = True
w._rules_changed()
check(set(t.ids[mal]) <= set(out["doubtful"].ids) and len(out["doubtful"]) + len(out["reliable"]) == 300
      and out["preprocessor"].threshold == .6, "la regla las aparta, y va en el Preprocessor")
limpio = out["preprocessor"](t)
check(set(limpio.ids) == set(out["reliable"].ids), "el Preprocessor quita las mismas")
w.set_by_hand([mal[0]], False)
buena = int(np.flatnonzero(~w.aside)[0])
w.set_by_hand([buena], True)
check(t.ids[mal[0]] in out["reliable"].ids and t.ids[buena] in out["doubtful"].ids and len(w.hand) == 2,
      "lo marcado a mano manda")
guardado = pickle.loads(pickle.dumps(w.settingsHandler.pack_data(w)))
w2, out2 = abre(OWRowReliability, guardado)
pon(w2, t)
check((w2.aside == w.aside).all(), "y se guarda con el flujo")
w.forget()
check(not w.hand and t.ids[mal[0]] in out["doubtful"].ids, "o se deshace")
i = w.list.rows.index(0, 0)
w.list.rows.setData(i, Qt.CheckState.Unchecked, Qt.ItemDataRole.CheckStateRole)
check(len(w.hand) == 1, "la casilla de la tabla vale igual")
w.list.sortByColumn(2, Qt.SortOrder.AscendingOrder)
clases = [w.list.rows.data(w.list.rows.index(j, 2)) for j in range(w.list.rows.rowCount())]
check(clases == sorted(clases), "se ordena por columnas")
n = [np.nan_to_num(out["reliable"].get_column("XNN Lead")).max(), out["reliable"].domain.attributes]
check(n[0] < .61 or len(w.hand) and n[1] == t.domain.attributes, "lo calculado va en metas")
cierra(w, w2)

# - nombres de las filas -
con = zoo.domain.metas[0]
check(isinstance(con, StringVariable), "zoo tiene nombres")
w, out = abre(OWNeighborhoodExplorer)
pon(w, zoo)
check(str(zoo[0][con]) in w.who.text(), "las filas se llaman por su nombre")
cierra(w)

# - parar -
w, out = abre(OWXNN, {"k_mode": "auto"})
w.set_data(tabla(*grupos(20000, 40, 5), list("abcde")))
w.handleNewSignals()
w.stopped()
check(w.task is None and w.found is None and "Stopped" in " ".join(mensajes(w)), "se puede parar")
cierra(w)

# -- lo que se corrigió tras la primera revisión
def entra(w, t):
    w.set_data(t)
    if hasattr(w, "handleNewSignals"):
        w.handleNewSignals()


def con(cls, t, ajustes=None):
    w, _ = abre(cls, ajustes)
    entra(w, t)
    return w


for modo in ("auto", "row"):
    w = con(OWXNN, Table("heart_disease"), dict(k_mode=modo, k_value=50))
    espera(w)
    r = w.found
    check(r is not None and len(r.ks) == 30 and len(r.plain["second"]) == 30,
          "XNN con k %s, aunque el fijo guardado sea 50" % modo)
    cierra(w)
errores, antes = [], sys.excepthook
sys.excepthook = lambda *a: errores.append(a[1])
for cls in (OWClassSpace, OWNeighborhoodExplorer, OWRowReliability, OWXNN):
    for uno, otro in (("heart_disease", "zoo"), ("zoo", "heart_disease")):
        w = con(cls, Table(uno))
        espera(w)
        w.show()
        entra(w, Table(otro))
        check(w.task is not None and w.found is None, "%s: al llegar %s olvida lo de %s" % (cls.name, otro, uno))
        w.grab()
        if cls is OWNeighborhoodExplorer:
            w.next_.click()
            w.go(3)
        if cls is OWRowReliability:
            w.turn_chosen()
            w.set_by_hand([200], True)
            check(w.by_hand is None, "   y no guarda marcas a medias")
        if cls is OWClassSpace:
            w._picked(np.array([200]), None)
            check(w.chosen is None, "   ni filas elegidas a medias")
        w.grab()
        espera(w)
        check(w.found is not None, "   y acaba con lo nuevo")
        cierra(w)
sys.excepthook = antes
check(not errores, "sin errores al pintar mientras calcula %s" % errores[:1])
x = np.random.default_rng(0).normal(size=(60, 3))
for grande in (1e20, 1e200):
    w = con(OWXNN, tabla(x, (x[:, 0] > 0) * grande))
    espera(w)
    check((w.found is not None) == (grande == 1e20) and w.Error.failure.is_shown() == (grande == 1e200),
          "XNN con un objetivo de %g: %s" % (grande, "lo calcula" if grande == 1e20 else "lo dice"))
    cierra(w)
w = con(OWNeighborhoodExplorer, tabla(x * [1e200, 1, 1], (x[:, 0] > 0), ["a", "b"]))
espera(w)
check(np.isfinite(w.found.reach).all() and len(w.found.study.space.names) == 3, "variables de 1e200: cuentan como las demás")
cierra(w)
w = con(OWNeighborhoodExplorer, Table("titanic"))
espera(w)
dicho = " ".join(w.verdict_lines())
check("174 rows are identical to it: 32" in dicho and "All its neighbors are identical" in dicho, "filas idénticas: " + dicho)
cierra(w)
w = con(OWXNN, Table("titanic"))
espera(w)
check("about as good" in w.verdict_text(), "una diferencia de menos del 1 % no es una diferencia")
cierra(w)
fin()
