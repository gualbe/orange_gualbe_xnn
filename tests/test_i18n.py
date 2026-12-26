# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Todos los textos están en inglés y en español."""
from _util import check, fin

import re

from _claves_i18n import claves
from orangecontrib.orange_gualbe_xnn import i18n

usadas = claves()
check(len(usadas) > 120, "%d textos" % len(usadas))
for k, f in usadas.items():
    es = i18n.ES.get(k)
    huecos = [len(re.findall("{}", x or "")) for x in (k, es)]
    if es is None or huecos[0] != huecos[1]:
        check(False, "%s: %r" % (f, k))
sobran = set(i18n.ES) - set(usadas)
check(not sobran, "sin traducciones de más %s" % sorted(sobran))
raras = [k for k, v in i18n.ES.items() if k.count("<b>") != v.count("<b>")
         or k.count("</b>") != v.count("</b>") or k.endswith(".") != v.endswith(".")
         or k.endswith("…") != v.endswith("…") or k.endswith(":") != v.endswith(":")]
check(not raras, "mismas marcas y puntuación %s" % raras)
check(set(i18n.ONE) <= set(usadas), "los singulares son de textos que se usan")
i18n.set_language("es", persist=False)
e = i18n.LocalizedError("The table is too large: {} rows by {} columns.", 9, 8)
check(str(e) == "The table is too large: 9 rows by 8 columns."
      and e.text() == "La tabla es demasiado grande: 9 filas por 8 columnas.", "el mismo error en los dos idiomas")
check(i18n.say("{} rows marked by hand.", 1) == "1 fila marcada a mano.", "singular")
fin()
