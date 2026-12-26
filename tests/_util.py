# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Utilidades comunes de los tests (scripts sin pytest)."""
import atexit
import json
import os
import shutil
import sys
import tempfile
import warnings

warnings.filterwarnings("ignore")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def carpeta():
    """Carpeta temporal que se borra al terminar el test."""
    path = tempfile.mkdtemp(prefix="xnn-test-")
    atexit.register(shutil.rmtree, path, True)
    return path


def _aislar():
    """Ajustes de los widgets e idioma en carpetas temporales (trampa 38 del hub)."""
    try:
        from orangewidget.settings import set_widget_settings_dir_components
        set_widget_settings_dir_components(carpeta(), "tests")
    except ImportError:
        pass
    base = carpeta()
    os.environ["XDG_CONFIG_HOME"] = base
    os.makedirs(os.path.join(base, "orange_gualbe_xnn"))
    with open(os.path.join(base, "orange_gualbe_xnn", "settings.json"), "w",
              encoding="utf-8") as f:
        json.dump({"language": "en"}, f)
    from orangecontrib.orange_gualbe_xnn import i18n
    i18n.write_help_pref = lambda lang: None


def _bloquear():
    """Las tablas, protegidas como en las pruebas de Orange: escribir en una sin ``unlocked`` falla. En la
    Orange instalada no lo están; ``XNN_LOCKING=0`` prueba así."""
    from Orange.data import Table
    Table.LOCKING = os.environ.get("XNN_LOCKING", "1") != "0"


_aislar()
_bloquear()
_state = {"fallos": 0, "ok": 0}


def check(ok, msg):
    print(("OK   " if ok else "FAIL ") + msg)
    _state["ok" if ok else "fallos"] += 1


def lanza(error, hacer, msg, texto=None):
    """Comprueba que ``hacer()`` lanza ``error`` (y que su mensaje contiene ``texto``)."""
    try:
        hacer()
    except error as e:
        check(texto is None or texto in str(e), msg + " [%s]" % str(e)[:90])
    except Exception as e:  # pylint: disable=broad-except
        check(False, "%s: lanzó %s: %s" % (msg, type(e).__name__, e))
    else:
        check(False, msg + ": no lanzó nada")


def fin():
    print("%d comprobaciones, %d fallos" % (_state["ok"] + _state["fallos"], _state["fallos"]))
    sys.exit(1 if _state["fallos"] else 0)


def parecido(a, b, msg, tol=1e-9):
    """``a`` y ``b`` iguales salvo ``tol``; los que faltan, en los mismos sitios."""
    import numpy as np
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = a.shape == b.shape and np.allclose(a, b, rtol=0, atol=tol, equal_nan=True)
    check(ok, msg if ok else "%s: %s frente a %s" % (msg, a.ravel()[:6], b.ravel()[:6]))


def tabla(x, y=None, clases=None, nominales=(), nombre="datos"):
    """Tabla de Orange. ``clases``: nombres de los valores; sin ellos, la clase es numérica.
    ``nominales``: columnas de ``x`` con códigos 0, 1, 2…"""
    import numpy as np
    from Orange.data import ContinuousVariable, DiscreteVariable, Domain, Table
    x = np.array(x, float)
    attrs = [DiscreteVariable("n%d" % j, values=["v%d" % v for v in range(
        int(np.nanmax(x[:, j])) + 1)]) if j in nominales else ContinuousVariable("x%d" % j)
        for j in range(x.shape[1])]
    var = None if y is None else ContinuousVariable("y") if clases is None \
        else DiscreteVariable("clase", values=clases)
    t = Table.from_numpy(Domain(attrs, var), x, None if y is None else np.array(y, float))
    t.name = nombre
    return t


def grupos(n=120, p=4, clases=3, lejos=1.5, semilla=0):
    """Grupos de puntos que se solapan: ``(x, y)``."""
    import numpy as np
    rng = np.random.default_rng(semilla)
    y = np.arange(n) % clases
    centros = rng.normal(size=(clases, p)) * lejos
    return centros[y] + rng.normal(size=(n, p)), y
