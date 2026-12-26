# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Hace de verdad los ejercicios del manual (el 11 es el ejemplo de Python), guarda sus capturas y
contrasta sus cifras.

    python ejercicios.py CARPETA_DE_CAPTURAS [1 2 … 11] [--fija]     (con el Python de Orange)

Las cifras del manual no se escriben a mano: los textos las piden por su nombre ([[e3_auc]]) y salen
de cifras.json. Este guion las vuelve a calcular y falla si alguna ha cambiado; con ``--fija``, las
guarda.
"""
import fcntl
import json
import os
import re
import subprocess
import sys

import numpy as np

from lienzo import AQUI, DATA, RAIZ, Flujo, _oculta, errores, foto, hasta, limpio, listo, notas, pausa

from Orange.evaluation import AUC, CA

from orangecontrib.orange_gualbe_xnn.widgets._common import num

FIJA = "--fija" in sys.argv
CUALES = [a for a in sys.argv[2:] if a.isdigit()] or [str(i) for i in range(1, 12)]
FICHERO = os.path.join(AQUI, "cifras.json")
LEA, PRE, RES = "Learner", "Preprocessor", "Evaluation Results"
cifras = {}


def apunta(**valores):
    for k, v in valores.items():
        cifras[k] = v if isinstance(v, str) else num(v, 0)
        print("   >", k, "=", cifras[k], flush=True)


def tanto(v, d=0):
    return num(100 * v, d) + " %"


def elige(combo, i):
    combo.setCurrentIndex(i)
    combo.activated.emit(i)


def prueba(f, *modelos, clave="ts", datos="d", salida=DATA):
    """Un Test and Score con validación cruzada de 10 partes."""
    ts = f.pon(clave, "TS", n_folds=3)
    f.une((datos, salida, clave, DATA), *[(m, LEA, clave, LEA) for m in modelos])
    return ts


def medidas(ts, n):
    """{modelo: (acierto, AUC)} cuando acaben los ``n``."""
    _oculta(ts)
    hasta(lambda: len(ts.learners) == n and all(x.results is not None for x in ts.learners.values()), 240)
    pausa(1)
    for x in ts.learners.values():
        assert x.results.success, x.results.exception
    out = {x.learner.name: (float(CA(x.results.value)[0]), float(AUC(x.results.value)[0]))
           for x in ts.learners.values()}
    print("     ", out)
    return out


def arbol(f, clave="t", nombre="Tree"):
    return f.pon(clave, "Tree", learner_name=nombre)


def compara(w, forma, medida=0):
    """(solo, con ayuda, diferencia, margen, veredicto) de la comparación de una ventana."""
    v = w.found.versus
    d, m = v.difference(forma, "alone", medida)
    return v.mean("alone", medida), v.mean(forma, medida), d, m, v.verdict(forma, "alone", medida)


VEREDICTO = {1: "Sí, ayuda", 0: "No hay una diferencia clara", -1: "No, lo empeora"}


def signo(v, d=3):
    t = num(abs(v), d)
    return t if not t.strip("0,.") else ("+" if v > 0 else "−") + t


def uno():
    f = Flujo()
    f.datos("iris")
    w = f.pon("m", "Spa")
    f.une(("d", DATA, "m", DATA))
    listo(w)
    notas(w)
    foto(w, "e1_mapa", (1000, 680))
    r = w.found
    tipos = np.bincount(r.kind.astype(int), minlength=4)
    y = r.study.y
    raras = np.flatnonzero(r.kind >= 2)
    apunta(e1_media=tanto(r.mean), e1_azar=tanto(r.chance), e1_seguras=tipos[0], e1_frontera=tipos[1],
           e1_raras=tipos[2], e1_aisladas=tipos[3], e1_lejos=int(((r.p[np.arange(150), y.astype(int)] < .5)).sum()),
           e1_setosa=tanto(r.p[y == 0, 0].mean()), e1_versi=tanto(r.p[y == 1, 1].mean()),
           e1_virgi=tanto(r.p[y == 2, 2].mean()), e1_filas=", ".join(str(i + 1) for i in raras))
    w._tell_detail(int(raras[0]))
    f2 = Flujo()
    f2.datos("zoo")
    w = f2.pon("m", "Spa")
    f2.une(("d", DATA, "m", DATA))
    listo(w)
    notas(w)
    foto(w, "e1_zoo", (1000, 680))
    apunta(e1_zoo_media=tanto(w.found.mean), e1_zoo_azar=tanto(w.found.chance))
    f3 = Flujo()
    f3.datos("heart_disease")
    w = f3.pon("m", "Spa")
    f3.une(("d", DATA, "m", DATA))
    listo(w)
    notas(w)
    foto(w, "e1_dos", (1000, 680))
    apunta(e1_heart_media=tanto(w.found.mean), e1_heart_azar=tanto(w.found.chance))
    tipos = np.bincount(w.found.kind.astype(int), minlength=4)
    apunta(e1_heart_seguras=tanto(tipos[0] / 303), e1_heart_frontera=tanto(tipos[1] / 303),
           e1_heart_resto=tipos[2] + tipos[3])


def dos():
    f = Flujo()
    f.datos("iris")
    w = f.pon("e", "Exp")
    f.une(("d", DATA, "e", DATA))
    listo(w)
    w.row_spin.setValue(71)
    listo(w)
    notas(w)
    foto(w, "e2_fila", (1060, 700))
    a, y = w.around, w.found.study.y
    votos = np.bincount(y[a.rows].astype(int), minlength=3)
    orden = np.argsort(a.foe_dist)
    sp = w.found.study.space
    parte = sp.shares(w.found.study.x[a.i], w.found.study.x[int(a.foe[2])])[0]
    j = np.argsort(-parte)
    nombres = {"petal width": "la anchura del pétalo", "petal length": "la longitud del pétalo",
               "sepal width": "la anchura del sépalo", "sepal length": "la longitud del sépalo"}
    print("votos", votos, "foe", a.foe, a.foe_dist, "partes", dict(zip(sp.names, parte)))
    apunta(e2_votos_virginica=tanto(votos[2] / votos.sum()), e2_votos_versicolor=tanto(votos[1] / votos.sum()),
           e2_veces=num(a.foe_dist[orden[1]] / a.foe_dist[orden[0]], 1), e2_cerca=int(a.foe[2]) + 1,
           e2_variable=nombres[sp.names[j[0]]], e2_parte=tanto(parte[j[0]]))
    w.row_spin.setValue(42)
    listo(w)
    notas(w)
    foto(w, "e2_apartada", (1060, 700))
    lejos = re.search(r"más lejos que el del\D*(\d+)", limpio(w.verdict.text())).group(1)
    apunta(e2_apartada=lejos + " %")


def tres():
    f = Flujo()
    f.datos("heart_disease")
    x = f.pon("x", "Xnn", k_value=3, given_name="XNN")
    k = f.pon("k", "Xnn", k_value=3, label="plain", given_name="Ordinary kNN")
    f.pon("c", "Con")
    f.une(("d", DATA, "x", DATA), ("d", DATA, "k", DATA))
    listo(x)
    listo(k)
    ts = prueba(f, "x", "k", "c")
    m = medidas(ts, 3)
    foto(ts, "e3_prueba", (980, 420))
    notas(x)
    apunta(e3_auc=num(m["XNN"][1], 3), e3_auc_knn=num(m["Ordinary kNN"][1], 3), e3_ca=tanto(m["XNN"][0], 1),
           e3_ca_knn=tanto(m["Ordinary kNN"][0], 1), e3_ca_nada=tanto(m["Constant"][0], 1))
    for w in (x, k):
        w.k_spin.setValue(20)
        listo(w)
    pausa(1)
    m = medidas(ts, 3)
    apunta(e3_auc20=num(m["XNN"][1], 3), e3_auc20_knn=num(m["Ordinary kNN"][1], 3),
           e3_ca20=tanto(m["XNN"][0], 1), e3_ca20_knn=tanto(m["Ordinary kNN"][0], 1))
    f = Flujo()
    f.datos("heart_disease")
    x = f.pon("x", "Xnn", k_mode="auto")
    f.une(("d", DATA, "x", DATA))
    listo(x)
    notas(x)
    foto(x, "e3_curva", (1000, 680))


def cuatro():
    f = Flujo()
    f.datos("heart_disease")
    r = f.pon("r", "Rel", take_wrong=True)
    f.une(("d", DATA, "r", DATA))
    listo(r)
    notas(r)
    foto(r, "e4_filas", (1060, 720))
    apunta(e4_apartadas=int(r.aside.sum()), e4_quedan=303 - int(r.aside.sum()), e4_media=tanto(r.found.mean),
           e4_azar=tanto(r.found.chance))
    arbol(f)
    arbol(f, "l", "Clean tree")
    f.une(("r", PRE, "l", PRE))
    m = medidas(prueba(f, "t", datos="r", salida="Reliable Data", clave="mal"), 1)
    apunta(e4_trampa=tanto(m["Tree"][0], 1))
    ts = prueba(f, "t", "l", clave="bien")
    m = medidas(ts, 2)
    foto(ts, "e4_prueba", (980, 420))
    apunta(e4_solo=tanto(m["Tree"][0], 1), e4_limpio=tanto(m["Clean tree"][0], 1),
           e4_solo_auc=num(m["Tree"][1], 3), e4_limpio_auc=num(m["Clean tree"][1], 3))
    # el reto: quedarse solo con las seguras
    f = Flujo()
    f.datos("heart_disease")
    r = f.pon("r", "Rel", take_wrong=True, take_outliers=True, take_rare=True, take_borderline=True)
    arbol(f)
    arbol(f, "l", "Clean tree")
    f.une(("d", DATA, "r", DATA), ("r", PRE, "l", PRE))
    listo(r)
    m = medidas(prueba(f, "t", datos="r", salida="Reliable Data", clave="mal"), 1)
    apunta(e4_reto_quedan=303 - int(r.aside.sum()), e4_reto_trampa=tanto(m["Tree"][0], 1))
    m = medidas(prueba(f, "l", clave="bien"), 1)
    apunta(e4_reto_limpio=tanto(m["Clean tree"][0], 1))


def ayuda(w, prefijo, forma, medidas_=((0, "auc", 3), (1, "ca", 1), (2, "brier", 3))):
    names = [m[0] for m in w.found.versus.measures]
    print("medidas", names)
    for i, k, d in medidas_:
        a, b, dif, margen, v = compara(w, forma, i)
        t = (lambda x: tanto(x, 1)) if k == "ca" else (lambda x: num(x, d))
        apunta(**{"%s_%s_solo" % (prefijo, k): t(a), "%s_%s" % (prefijo, k): t(b),
                  "%s_%s_dif" % (prefijo, k): signo(100 * dif, 1) if k == "ca" else signo(dif, d),
                  "%s_%s_margen" % (prefijo, k): num(100 * margen, 1) if k == "ca" else num(margen, d),
                  "%s_%s_v" % (prefijo, k): VEREDICTO[v]})


def cinco():
    f = Flujo()
    f.datos("heart_disease")
    arbol(f)
    e = f.pon("e", "Enh")
    f.une(("d", DATA, "e", DATA), ("t", LEA, "e", LEA))
    listo(e)
    notas(e)
    orden = [m[0] for m in e.found.versus.measures]
    i = {k: orden.index(k) for k in ("auc", "accuracy", "brier")}
    M = ((i["auc"], "auc", 3), (i["accuracy"], "ca", 1), (i["brier"], "brier", 3))
    foto(e, "e5_arbol", (1000, 640))
    for forma, k in (("labels", "e5_etiquetas"), ("columns", "e5_columnas"), ("weights", "e5_pesos")):
        ayuda(e, k, forma, M)
    e3 = f.pon("e3", "Enh", own_percent=100)
    f.une(("d", DATA, "e3", DATA), ("t", LEA, "e3", LEA))
    listo(e3)
    apunta(e5_reto=num(compara(e3, "labels", i["auc"])[1], 3))
    f.pon("lr", "LR")
    e2 = f.pon("e2", "Enh")
    f.une(("d", DATA, "e2", DATA), ("lr", LEA, "e2", LEA))
    listo(e2)
    notas(e2)
    foto(e2, "e5_logistica", (1000, 640))
    ayuda(e2, "e5_lr", "labels", M[:1])
    mira(f, "e", "e5")


def mira(f, clave, prefijo):
    """El árbol solo y el ayudado, en Test and Score."""
    n = f.w(clave)
    ts = prueba(f, "t", clave)
    m = medidas(ts, 2)
    otro = next(k for k in m if k != "Tree")
    apunta(**{prefijo + "_ts_solo": num(m["Tree"][1], 3), prefijo + "_ts": num(m[otro][1], 3),
              prefijo + "_ts_solo_ca": tanto(m["Tree"][0], 1), prefijo + "_ts_ca": tanto(m[otro][0], 1)})
    return n


def seis():
    f = Flujo()
    f.datos("heart_disease")
    arbol(f)
    s = f.pon("s", "Sub")
    f.une(("d", DATA, "s", DATA), ("t", LEA, "s", LEA))
    listo(s)
    notas(s)
    foto(s, "e6_grupos", (1000, 640))
    orden = [m[0] for m in s.found.versus.measures]
    M = ((orden.index("auc"), "auc", 3), (orden.index("accuracy"), "ca", 1))
    ayuda(s, "e6", "mine", M)
    look = s.found.look
    for i in range(len(look.rows)):
        apunta(**{"e6_g%d_n" % (i + 1): int(look.rows[i]), "e6_g%d" % (i + 1): look.traits[i]})
    apunta(e6_g1_sanos=tanto((look.y[look.group == 0] == 0).mean()),
           e6_g3_enfermos=tanto((look.y[look.group == 2] == 1).mean()))
    s = f.pon("s2", "Sub", soft=False)
    f.une(("d", DATA, "s2", DATA), ("t", LEA, "s2", LEA))
    listo(s)
    ayuda(s, "e6_reto", "mine", M[:1])
    f2 = Flujo()
    f2.datos("housing")
    arbol(f2)
    s = f2.pon("s", "Sub")
    f2.une(("d", DATA, "s", DATA), ("t", LEA, "s", LEA))
    listo(s)
    notas(s)
    foto(s, "e6_casas", (1000, 640))
    ayuda(s, "e6_casas", "mine", ((0, "rmse", 2),))


def siete():
    f = Flujo()
    f.datos("heart_disease")
    arbol(f)
    s = f.pon("s", "Sub", given_name="By groups")
    f.une(("d", DATA, "s", DATA), ("t", LEA, "s", LEA))
    listo(s)
    f.pon("lr", "LR")
    ts = prueba(f, "t", "s", "lr")
    medidas(ts, 3)
    w = f.pon("c", "Sup", model_name="By groups")
    f.une(("ts", RES, "c", RES))
    pausa(1)
    notas(w)
    foto(w, "e7_curva", (1000, 640))
    for j, k in enumerate(("arbol", "grupos", "lr")):
        elige(w.model_combo, next(i for i, n in enumerate(w.names) if n == ("Tree", "By groups", "Logistic Regression")[j]))
        w._model_changed(w.model_combo.currentIndex())
        t, i = w.trust(), w.at()
        apunta(**{"e7_%s_todas" % k: tanto(t.accuracy), "e7_%s_contesta" % k: tanto(t.support[i]),
                  "e7_%s_acierta" % k: tanto(t.confidence[i]), "e7_%s_orden" % k: tanto(t.ordering)})
        notas(w)
    for j, k in ((w.names.index("By groups"), "grupos"), (w.names.index("Logistic Regression"), "lr")):
        elige(w.model_combo, j)
        w._model_changed(j)
        w.rule_buttons["accuracy"].click()
        w.spin.setValue(90)
        pausa()
        notas(w)
        t, i = w.trust(), w.at()
        if k == "grupos":
            assert i < 0, "el ejercicio 7 dice que ninguna fila llega al 90 %"
        else:
            apunta(e7_90_contesta=tanto(t.support[i]), e7_90_acierta=tanto(t.confidence[i]),
                   e7_90_desde=tanto(t.threshold[i]))
    # el reto: las que se deja la regresión logística con el 80 %, ¿son de frontera?
    w.rule_buttons["confidence"].click()
    pausa()
    t = w.trust()
    calla = ~t.accepted(w.at())
    tipo = tipos_de(w.results)
    apunta(e7_callan=int(calla.sum()), e7_callan_no_seguras=tanto((tipo[calla] > 0).mean()),
           e7_contesta_no_seguras=tanto((tipo[~calla] > 0).mean()))


def tipos_de(resultados):
    """El tipo de fila (0, segura) de las filas de unos resultados, en su orden."""
    from orangecontrib.orange_gualbe_xnn.core.profile import Study
    s = Study(resultados.data, 10)
    propia = s.neighbors(10)[np.arange(len(s)), s.y.astype(int)]
    return (propia <= .7 + 1e-9).astype(int)[resultados.row_indices]


def ocho():
    f = Flujo()
    f.datos("heart_disease")
    v = f.pon("v", "Var")
    f.une(("d", DATA, "v", DATA))
    listo(v)
    notas(v)
    foto(v, "e8_curva", (1000, 640))
    s = v.found.found
    n = v.kept()
    apunta(e8_n=n, e8_merito=num(s.path.merit[n - 1], 3), e8_todas=num(s.all, 3),
           e8_azar=num(s.by_chance(), 3), e8_hace_falta=num(s.needed(), 3), e8_vueltas=len(s.shuffled),
           e8_cuales=", ".join("*%s*" % s.merit.names[j] for j in s.path.order[:n]))
    f.pon("knn", "Xnn", label="plain", k_value=10, given_name="kNN, all")
    f.pon("knn6", "Xnn", label="plain", k_value=10, given_name="kNN, chosen")
    f.une(("v", PRE, "knn6", PRE))
    m = medidas(prueba(f, "knn", "knn6"), 2)
    apunta(e8_knn=num(m["kNN, all"][1], 3), e8_knn_n=num(m["kNN, chosen"][1], 3))
    # las mismas columnas con las clases barajadas: nada que encontrar
    f.pon("a", "Azar", shuffle_class=True, shuffle_attrs=False, shuffle_metas=False, scope_prop=100,
          random_seed=True)
    v2 = f.pon("v2", "Var")
    f.une(("d", DATA, "a", DATA), ("a", DATA, "v2", DATA))
    pausa(1)
    listo(v2)
    notas(v2)
    foto(v2, "e8_azar", (1000, 640))
    s = v2.found.found
    assert not s.believable(v2.kept()), "el ejercicio 8 dice que avisa de que puede ser azar"
    apunta(e8_b_n=v2.kept(), e8_b_merito=num(s.path.merit[v2.kept() - 1], 3), e8_b_hace_falta=num(s.needed(), 3))


def nueve():
    f = Flujo()
    f.datos("heart_disease")
    c = f.pon("c", "Fea")
    f.une(("d", DATA, "c", DATA))
    listo(c)
    notas(c)
    foto(c, "e9_columnas", (1000, 640))
    d = c.found.data
    apunta(e9_nuevas=len(c.found.new), e9_columnas=len(d.domain.attributes))
    arbol(f)
    arbol(f, "n", "Tree, new columns")
    f.une(("c", PRE, "n", PRE))
    m = medidas(prueba(f, "t", "n"), 2)
    apunta(e9_solo=num(m["Tree"][1], 3), e9_con=num(m["Tree, new columns"][1], 3))
    m = medidas(prueba(f, "t", datos="c", clave="mal"), 1)
    apunta(e9_trampa=num(m["Tree"][1], 3))
    f.pon("lr", "LR")
    e = f.pon("e", "Enh", way="columns")
    f.une(("d", DATA, "e", DATA), ("lr", LEA, "e", LEA))
    listo(e)
    a, b, _, _, v = compara(e, "columns", [q[0] for q in e.found.versus.measures].index("auc"))
    assert not v, "el ejercicio 9 dice que a la regresión logística no le cambia nada claro"
    apunta(e9_lr=num(a, 3), e9_lr_con=num(b, 3))
    # y con las clases barajadas, donde no hay nada que aprender
    f.pon("a", "Azar", shuffle_class=True, shuffle_attrs=False, shuffle_metas=False, scope_prop=100,
          random_seed=True)
    c2 = f.pon("c2", "Fea")
    f.une(("d", DATA, "a", DATA), ("a", DATA, "c2", DATA))
    pausa(1)
    listo(c2)
    m = medidas(prueba(f, "t", "n", datos="a", clave="azar"), 2)
    apunta(e9_b_con=num(m["Tree, new columns"][1], 3), e9_b_solo=num(m["Tree"][1], 3))


def diez():
    f = Flujo()
    f.datos("titanic")
    f.pon("nb", "NB")
    s = f.pon("s", "Spl")
    f.une(("d", DATA, "s", DATA), ("nb", LEA, "s", LEA))
    listo(s)
    notas(s)
    foto(s, "e10_zonas", (1000, 640))
    orden = [m[0] for m in s.found.versus.measures]
    M = ((orden.index("auc"), "auc", 3), (orden.index("accuracy"), "ca", 1))
    ayuda(s, "e10", "mine", M)
    sp = s.found.look.split
    apunta(e10_no=len(sp.pieces(0)), e10_si=len(sp.pieces(1)))
    arbol(f)
    s2 = f.pon("s2", "Spl")
    f.une(("d", DATA, "s2", DATA), ("t", LEA, "s2", LEA))
    listo(s2)
    notas(s2)
    ayuda(s2, "e10_arbol", "mine", M)
    f2 = Flujo()
    f2.datos("heart_disease")
    f2.pon("nb", "NB")
    s = f2.pon("s", "Spl")
    f2.une(("d", DATA, "s", DATA), ("nb", LEA, "s", LEA))
    listo(s)
    notas(s)
    assert not s.found.look.split.split, "el ejercicio 10 dice que con heart_disease no se parte nada"
    s = f2.pon("s2", "Spl", mode="equal")
    f2.une(("d", DATA, "s2", DATA), ("nb", LEA, "s2", LEA))
    listo(s)
    notas(s)
    ayuda(s, "e10_reto", "mine", M)


def once():
    """El ejemplo de Python del apéndice, tal como sale en el manual."""
    r = subprocess.run([sys.executable, os.path.join(AQUI, "ejemplo_python.py")], text=True,
                       capture_output=True, check=False,
                       env=dict(os.environ, PYTHONPATH=RAIZ, QT_QPA_PLATFORM="offscreen"))
    assert not r.returncode and not r.stderr, r.stderr       # el manual no habla de avisos
    apunta(e11_salida=r.stdout.strip())
    from Orange.data import Table
    from Orange.modelling import TreeLearner
    from orangecontrib.orange_gualbe_xnn.core.compare import compare
    from orangecontrib.orange_gualbe_xnn.core.enhance import EnhancedLearner
    v = compare(Table("heart_disease"), [("solo", TreeLearner()), ("ayudado", EnhancedLearner(TreeLearner(), "weights"))], 10)
    d, margen = v.difference("ayudado", "solo", 1)
    assert abs(d) < margen, "el ejercicio 11 dice que la diferencia queda dentro del margen"
    apunta(e11_pesos=num(v.mean("ayudado", 1), 3), e11_pesos_margen=num(margen, 3))


TODOS = dict(zip("1 2 3 4 5 6 7 8 9 10 11".split(),
                 (uno, dos, tres, cuatro, cinco, seis, siete, ocho, nueve, diez, once)))


def orden(clave):
    return int(re.match(r"e(\d+)", clave).group(1)), clave


def main():
    antes = json.load(open(FICHERO, encoding="utf-8")) if os.path.exists(FICHERO) else {}
    for c in CUALES:
        print("\n===== Ejercicio", c, flush=True)
        TODOS[c]()
    distintas = {k: (antes.get(k), v) for k, v in cifras.items() if antes.get(k) != v}
    if FIJA:
        with open(FICHERO, "a+", encoding="utf-8") as g:    # se pueden pasar varios a la vez
            fcntl.flock(g, fcntl.LOCK_EX)
            g.seek(0)
            todas = {**json.loads(g.read() or "{}"), **cifras}
            g.truncate(0)
            json.dump(dict(sorted(todas.items(), key=lambda kv: orden(kv[0]))), g, indent=0,
                      ensure_ascii=False)
    print("\n%d cifras, %d distintas de las del manual" % (len(cifras), len(distintas)), distintas)
    sys.stdout.flush()
    os._exit(bool(errores) or bool(distintas and not FIJA))


if __name__ == "__main__":
    try:
        main()
    except BaseException:                  # os._exit: Qt a veces falla al cerrarse
        import traceback
        traceback.print_exc()
        os._exit(1)
