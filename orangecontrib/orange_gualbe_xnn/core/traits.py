# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""En qué se distingue un grupo de filas de las demás, para contarlo con palabras."""
import numpy as np

from .space import dense


def traits(data, mask, most=3, least=.4):
    """Las variables que más separan las filas de ``mask``: lista de (variable, valor o None, signo).

    De una numérica, si es alta (1) o baja (−1) en desviaciones típicas; de una nominal, el valor que
    abunda (1) y en cuántos puntos de más."""
    x, found = dense(data.X), []
    if mask.all() or not mask.any():
        return []
    for j, var in enumerate(data.domain.attributes):
        v = x[:, j]
        ok = np.isfinite(v)
        a, b = v[ok & mask], v[ok & ~mask]
        if not len(a) or not len(b):
            continue
        if var.is_discrete:
            n = len(var.values)
            gain = np.bincount(a.astype(int), minlength=n) / len(a) - np.bincount(b.astype(int), minlength=n) / len(b)
            i = int(gain.argmax())
            # medido como las numéricas: medio punto de más son una desviación típica
            found.append((2 * gain[i], var, i, 1))
        else:
            big = np.abs(v[ok]).max() or 1
            spread = (v[ok] / big).std()
            if spread > 0:
                d = ((a / big).mean() - (b / big).mean()) / spread
                found.append((abs(d), var, None, 1 if d > 0 else -1))
    found.sort(key=lambda f: (-f[0], f[1].name))
    return [f[1:] for f in found[:most] if f[0] >= least]


def trait_text(found):
    """«age ↑, thal = normal»."""
    return ", ".join("%s = %s" % (var.name, var.values[i]) if i is not None else
                     "%s %s" % (var.name, "↑" if sign > 0 else "↓") for var, i, sign in found) or "–"


__all__ = ["trait_text", "traits"]
