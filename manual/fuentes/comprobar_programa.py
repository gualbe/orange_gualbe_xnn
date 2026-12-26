# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Saca del PDF el programa del apéndice A, como quien lo copia, y comprueba que funciona.

    python comprobar_programa.py manual.pdf <python de Orange> <raíz del repo>

LibreOffice parte las líneas que no caben: el trozo que cae suelto da un error al ejecutarlo.
"""
import os
import re
import subprocess
import sys
import tempfile

from pypdf import PdfReader

LARGO = 85      # caracteres que caben en una línea del PDF


def del_pdf(pdf, original):
    """Las líneas entre la primera y la última del programa, sin la cabecera ni el pie de cada página."""
    lineas = [x.strip() for pagina in PdfReader(pdf).pages for x in pagina.extract_text().split("\n")]
    fin = len(lineas) - 1 - lineas[::-1].index(original[-1])
    inicio = max(i for i in range(fin) if lineas[i] == original[0])
    return [x for x in lineas[inicio:fin + 1] if x and not re.fullmatch(r"\d+|.*· Manual de usuario", x)]


def ejecuta(python, raiz, texto):
    lanza = ("import orangecontrib, runpy, sys; orangecontrib.__path__ = [sys.argv[2], *orangecontrib.__path__]; "
             "runpy.run_path(sys.argv[1], run_name='__main__')")
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "vecinos.py"), "w", encoding="utf-8") as f:
            f.write(texto)
        r = subprocess.run([python, "-c", lanza, f.name, os.path.join(raiz, "orangecontrib")], text=True,
                           capture_output=True, cwd=d)
    return r.stdout if r.returncode == 0 else sys.exit("El programa copiado del PDF falla:\n" + r.stderr[-600:])


def main():
    pdf, python, raiz = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3])
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ejemplo_python.py"), encoding="utf-8") as f:
        original = f.read()
    largas = [x for x in original.split("\n") if len(x) > LARGO]
    if largas:
        sys.exit("Líneas de más de %d caracteres, que el PDF partiría:\n%s" % (LARGO, "\n".join(largas)))
    copiado = del_pdf(pdf, [x.strip() for x in original.split("\n") if x])
    dice, debe = ejecuta(python, raiz, "\n".join(copiado) + "\n"), ejecuta(python, raiz, original)
    if not dice or dice != debe:
        sys.exit("El programa copiado del PDF no dice lo mismo:\n%s\nDebería:\n%s" % (dice, debe))
    print("  %d líneas copiadas del PDF: funcionan y dicen lo mismo" % len(copiado))


if __name__ == "__main__":
    main()
