# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Las cifras de los textos salen de cifras.json, que escribe ejercicios.py: ninguna se teclea.

En los textos, ``[[e3_auc]]`` es la cifra ``e3_auc``. Si falta, el manual no se genera. Las que empiezan
por ``m_`` son las medidas de tests/datos, las mismas que las de la ayuda.
"""
import json
import os
import re

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cifras.json"),
          encoding="utf-8") as _f:
    CIFRAS = json.load(_f)
usadas = set()


def _medidas():
    """Las medidas de assets/medir_*.py, con nombres cortos."""
    lee = lambda n: json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tests",
                                                "datos", "medidas_%s.json" % n), encoding="utf-8"))
    pon2 = lambda v: ("%.2f" % v).replace(".", ",")  # noqa: E731
    pon3, tanto = (lambda v: ("%.3f" % v).replace(".", ",")), (lambda v, d=1: ("%.*f %%" % (d, 100 * v)).replace(".", ","))
    out, m = {}, lee("mejoras")
    formas = {"solo": "solo", "etiquetas": "etiquetas", "columnas": "columnas", "pesos": "pesos",
              "trozos que se ven": "zonas", "trozos para igualar": "igualar", "grupos por variables": "grupos",
              "grupos por perfil": "perfiles", "subconjunto": "pocas"}
    for modelo, corto in (("árbol", "arbol"), ("logística", "lr"), ("bosque", "bosque"), ("bayes", "nb"), ("kNN", "knn")):
        for forma, clave in formas.items():
            c = m["casos"]["%s|%s" % (modelo, forma)]
            k = "m_%s_%s" % (corto, clave)
            out[k + "_ca"], out[k], out[k + "_brier"] = tanto(c["media"][0]), pon3(c["media"][1]), pon3(c["media"][2])
            if clave != "solo":
                for j, que in ((0, "_ca"), (1, ""), (2, "_brier")):
                    clara = c["p"][j] < .05
                    out[k + que + "_v"] = "%d–%d%s" % (c["gana"][j], c["pierde"][j], "" if not clara else
                                                       " ✓" if c["gana"][j] > c["pierde"][j] else " ✗")
                out[k + "_s"] = out[k + "_v"][-2:] if out[k + "_v"][-1] in "✓✗" else ""
        for parte, v in zip(("todas", "80", "50"), m["soporte"][modelo]):
            out["m_%s_sop_%s" % (corto, parte)] = tanto(v)
    out["m_variables"] = tanto(m["variables"], 0)
    x = lee("xnn")["casos"]
    for k in (3, 5, 10, 20):
        a, b = x["plain k=%d uniform" % k], x["extended k=%d uniform" % k]
        out.update({"m_k%d_knn_ca" % k: tanto(a["media"][0]), "m_k%d_ca" % k: tanto(b["media"][0]),
                    "m_k%d_knn" % k: pon3(a["media"][1]), "m_k%d" % k: pon3(b["media"][1]),
                    "m_k%d_gana" % k: "%d de 15" % b["gana"][1]})
    r = list(lee("limpieza")["conjuntos"].values())
    media = lambda v: sum(v) / len(v)
    for ruido, clave in (("0", "0"), ("0.1", "10"), ("0.2", "20")):
        for modelo, corto in (("kNN", "knn"), ("árbol", "arbol"), ("bosque", "bosque"), ("logística", "lr")):
            out["m_ruido%s_%s" % (clave, corto)] = " → ".join(
                ("%.1f" % (100 * media([c["%s|%s|%s" % (ruido, regla, modelo)] for c in r]))).replace(".", ",")
                for regla in ("nada", "erróneas"))
    out["m_busca_encuentra"], out["m_busca_acierta"] = (tanto(media([c["busca|0.05"][i] for c in r]), 0) for i in (0, 1))
    out["m_busca_nada"] = tanto(media([c["busca|0"][2] for c in r]))
    a = lee("azar")
    out["m_azar_falsas"] = tanto(max(c["azar"] for c in a["subconjunto"].values()), 0)
    out["m_azar_60"] = tanto(a["subconjunto"]["60x12"]["senal"], 0)
    out["m_azar_30"] = tanto(a["subconjunto"]["30x5"]["senal"], 0)
    fuga = {int(k): c["fuga"] for k, c in a["sujetos"].items()}
    out["m_fuga2"] = pon2(fuga.pop(2))
    out["m_fuga_mas"] = "%s a %s" % (pon2(min(fuga.values())), pon2(max(fuga.values())))
    for n in (2, 3, 5, 8, 14):
        out["m_sujetos%d" % n] = " → ".join(pon3(a["sujetos"][str(n)][k]) for k in ("solo", "columnas"))
    return out


CIFRAS.update(_medidas())


def _una(m):
    usadas.add(m.group(1))
    return CIFRAS[m.group(1)]


def pon(x):
    if isinstance(x, str):
        # el número y su % no se separan al final de una línea
        return re.sub(r"(?<=\d) %", "\u00a0%", re.sub(r"\[\[(\w+)\]\]", _una, x))
    return type(x)(pon(y) for y in x) if type(x) in (list, tuple) else x


class ConCifras:
    """Un Manual (o ManualWeb) al que se le escribe con [[cifras]]."""

    def __init__(self, m):
        self._m = m

    def __getattr__(self, nombre):
        f = getattr(self._m, nombre)
        return (lambda *a, **k: f(*pon(a), **{n: pon(v) for n, v in k.items()})) if callable(f) else f
