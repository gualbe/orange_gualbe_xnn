# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Las tablas que envían los widgets: las filas de siempre, con lo calculado en las metas.

Lo que sale del vecindario de una fila va siempre a metas: parte mira su propia clase, y como variable
de un modelo la delataría.
"""
import numpy as np

from Orange.data import ContinuousVariable, DiscreteVariable, Domain
from Orange.data.util import get_unique_names

from .profile import TYPES, base_distances


def add_metas(table, columns):
    """``table`` con más metas. ``columns``: pares (variable, valores). Los nombres que ya estén
    cogidos llevan un número detrás."""
    if not columns:
        return table
    d = table.domain
    taken = [v.name for v in d.variables + d.metas]
    names = get_unique_names(taken, [v.name for v, _ in columns], equal_numbers=False)
    names = [names] if isinstance(names, str) else names
    new = [v if v.name == n else v.copy(name=n, compute_value=None)
           for (v, _), n in zip(columns, names)]
    out = table.transform(Domain(d.attributes, d.class_vars, d.metas + tuple(new)))
    with out.unlocked(out.metas):
        for var, (_, values) in zip(new, columns):
            out[:, var] = np.asarray(values, dtype=float if var.is_primitive() else object)[:, None]
    out.name = table.name
    return out


def number(name, digits=3):
    return ContinuousVariable(name, number_of_decimals=digits)


def profile_columns(var, p, y, kind, margin, xy=None):
    """Las metas del perfil: probabilidades, tipo, margen, distancia a la base y sitio en el mapa."""
    out = [(number("XNN p(%s)" % v), p[:, i]) for i, v in enumerate(var.values)]
    out += [(DiscreteVariable("XNN Row Type", values=TYPES), kind),
            (number("XNN Margin"), margin)]
    base = base_distances(p)
    own = np.where(np.isfinite(y), y, p.argmax(axis=1)).astype(int)
    out.append((number("XNN Distance to Base"), base[np.arange(len(p)), own]))
    if xy is not None:
        out += [(number("XNN x"), xy[:, 0]), (number("XNN y"), xy[:, 1])]
    return out
