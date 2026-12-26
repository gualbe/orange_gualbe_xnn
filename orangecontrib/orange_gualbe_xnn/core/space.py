# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""El espacio en el que se miden las distancias: escalado, huecos y nominales.

Todo se aprende de la tabla de entrenamiento y se aplica igual a las filas nuevas. Solo entran los
atributos: ni la clase ni las metas. Cada distancia se reduce a sumar algo por columna (diferencias
al cuadrado o en valor absoluto), así que también se sabe cuánto pone cada variable.

* Numéricas: se centran y se dividen por su desviación típica, su rango o su recorrido
  intercuartílico. Una columna que no cambia en el entrenamiento no cuenta.
* Nominales: dos valores distintos están a distancia 1, sean cuales sean.
* Huecos: toman el valor medio del entrenamiento (en las nominales, la frecuencia de cada valor).
  En la distancia de Gower no se rellenan: esa variable no cuenta para esa pareja de filas.

Gower, J. C. (1971). A general coefficient of similarity and some of its properties. Biometrics 27,
857-871.
"""
import numpy as np
import scipy.sparse as sp

from ..i18n import LocalizedError

EUCLIDEAN, MANHATTAN, COSINE, GOWER = METRICS = ("euclidean", "manhattan", "cosine", "gower")
STD, RANGE, ROBUST, NONE = SCALINGS = ("std", "range", "robust", "none")
#: Lo más que ocupa una tabla en memoria (valores), sobre todo si llega dispersa
MOST_CELLS = 400_000_000
#: Sustituye a los huecos en Gower para poder ordenar y comparar filas
GAP = -1e300


def dense(x):
    if sp.issparse(x):
        if x.shape[0] * x.shape[1] > MOST_CELLS:
            raise LocalizedError("The table is too large: {} rows by {} columns.", *x.shape)
        x = x.toarray()
    return np.asarray(x, float)


class Space:
    """``Space(tabla, metric, scaling)`` aprende; ``encode(x)`` aplica lo aprendido."""

    def __init__(self, table, metric=EUCLIDEAN, scaling=STD):
        if metric not in METRICS:
            raise ValueError(metric)
        if scaling not in SCALINGS:
            raise ValueError(scaling)
        self.metric = metric
        self.scaling = RANGE if metric == GOWER else scaling
        #: "l2": raíz de la suma de cuadrados; "l1": suma de valores absolutos
        self.kernel = "l2" if metric in (EUCLIDEAN, COSINE) else "l1"
        attributes = table.domain.attributes
        self.width = len(attributes)
        x = dense(table.X)
        self.blocks = []                    # (columna de la tabla, None o sus valores)
        shift, scale, fill = [], [], []
        weight = {EUCLIDEAN: np.sqrt(.5), COSINE: np.sqrt(.5)}.get(metric, .5)
        for j, var in enumerate(attributes):
            v = x[:, j]
            v = v[np.isfinite(v)]
            if not len(v):
                continue
            if var.is_discrete:
                values, n = np.unique(v, return_counts=True)
                if len(values) < 2:
                    continue
                self.blocks.append((j, values))
                k = len(values) + 1         # y una más para los que no salían al entrenar
                shift += [0.] * k
                scale += [1 / weight] * k
                fill += list(n / n.sum()) + [0.]
            else:
                low, high = v.min(), v.max()
                if low == high and self.scaling != NONE:
                    continue
                centre, unit = self._numeric(v, low, high)
                if not (np.isfinite(centre) and np.isfinite(unit) and unit > 0):
                    continue
                self.blocks.append((j, None))
                shift.append(centre)
                scale.append(unit)
                fill.append(np.nan if self.scaling == NONE else centre)
                if self.scaling == NONE:
                    fill[-1] = v.mean()
        self.names = [attributes[j].name for j, _ in self.blocks]
        self.shift, self.scale, self.fill = (np.array(a, float) for a in (shift, scale, fill))
        #: lo lejos que está del cero, en unidades de la escala: de ahí sale el error de redondeo
        self.offset = float(np.abs(self.shift / self.scale).max(initial=0))
        #: de qué variable (de ``names``) es cada columna
        self.owner = np.repeat(np.arange(len(self.blocks)),
                               [1 if v is None else len(v) + 1 for _, v in self.blocks])
        if not self.blocks:
            raise LocalizedError("No variable tells the rows apart: there is nothing to measure "
                                 "distances with.")

    def _numeric(self, v, low, high):
        if self.scaling == NONE:
            return 0., 1.
        if self.scaling == RANGE:
            return low, high - low
        if self.scaling == ROBUST:
            q1, centre, q3 = np.percentile(v, (25, 50, 75))
            # con más de la mitad de los valores iguales no hay recorrido: desviación típica
            return centre, q3 - q1 if q3 > q1 else v.std()
        big = max(abs(low), abs(high))
        if big > 1e100:                     # sin que se desborden los cuadrados
            return (v / big).mean() * big, (v / big).std() * big
        return v.mean(), v.std()

    def encode(self, x):
        """Filas (con las mismas columnas que la tabla de la que aprendió) a coordenadas."""
        x = dense(x)
        if x.shape[1] != self.width:
            raise ValueError("%d columnas en vez de %d" % (x.shape[1], self.width))
        out = np.empty((len(x), len(self.owner)))
        gower, at = self.metric == GOWER, 0
        for j, values in self.blocks:
            v = x[:, j]
            gap = ~np.isfinite(v)
            size = 1 if values is None else len(values) + 1
            part = out[:, at:at + size]
            if values is None:
                part[:, 0] = v
            else:
                part[:, :-1] = v[:, None] == values
                part[:, -1] = ~gap & ~part[:, :-1].any(axis=1)
            part[gap] = GAP if gower else self.fill[at:at + size]
            fine = ~gap if gower else slice(None)
            part[fine] = (part[fine] - self.shift[at:at + size]) / self.scale[at:at + size]
            at += size
        if self.metric == COSINE:
            # con las filas de longitud 1, el coseno es la distancia euclídea al cuadrado entre 2
            length = np.sqrt((out ** 2).sum(axis=1, keepdims=True))
            zero = length[:, 0] <= 1e-12
            out = np.hstack((out / np.where(length <= 1e-12, 1, length), zero[:, None]))
            out[zero, :-1] = 0              # dos filas nulas son iguales; con las demás, a 1
        return out + 0.                     # sin ceros negativos, que ordenarían distinto

    def finish(self, d):
        """De la distancia del cálculo a la que se enseña."""
        if self.metric == COSINE:
            return d ** 2 / 2
        if self.metric == GOWER:
            return d / len(self.blocks)
        return d

    def shares(self, a, b):
        """Cuánto pone cada variable en la distancia entre las filas codificadas ``a`` y ``b``:
        matriz (filas, ``names``) que suma 1 en cada fila, o 0 si son iguales."""
        a, b = np.atleast_2d(a), np.atleast_2d(b)
        d = np.abs(a - b)
        d[(a == GAP) | (b == GAP)] = 0
        if self.kernel == "l2":
            d = d ** 2
        if self.metric == COSINE:
            d = d[:, :-1]
        out = np.zeros((len(d), len(self.blocks)))
        np.add.at(out.T, self.owner, d.T)
        total = out.sum(axis=1, keepdims=True)
        return np.divide(out, total, out=np.zeros_like(out), where=total > 0)
