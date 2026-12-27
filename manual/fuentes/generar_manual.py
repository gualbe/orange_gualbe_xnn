# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Manual de usuario de orange_gualbe_xnn, en Word (y en PDF con LibreOffice).

    generar_manual.py CARPETA_DE_CAPTURAS CARPETA_DE_SALIDA

Las capturas salen de ejercicios.py y flujos.py, y las cifras, de cifras.json; generar.sh lo
encadena todo, con la versión web. Se genera dos veces: la segunda, con los números de página del
índice, que se buscan en el PDF de la primera. Necesita python-docx, pypdf y Pillow.
"""
import json
import os
import subprocess
import sys
import tempfile
import tomllib

import ejercicios_texto
import lectura_texto
import widgets_texto
from cifras import ConCifras
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from maquetacion import GRIS, SUAVE, TONO_HEX, Manual

NOMBRE = "Manual_usuario_orange_gualbe_xnn"
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pyproject.toml"),
          "rb") as _f:
    VERSION = tomllib.load(_f)["project"]["version"]
SOFFICE = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
WIDGETS = widgets_texto.WIDGETS


def portada(m):
    for _ in range(2):
        m.doc.add_paragraph()
    for i, (icono, nombre, _) in enumerate(WIDGETS):
        if i % 5 == 0:                          # en dos filas de cinco
            p = m.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        else:
            p.add_run("  ")
        m.dibujo(p, m._png("icono_" + icono), 1.4, "Icono de " + nombre)
    m.doc.add_paragraph()
    p = m.doc.add_paragraph(style="Title")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("Extended Nearest Neighbors para Orange")
    m.p("Manual de usuario del add-on **orange_gualbe_xnn**", True, 15, GRIS, 4)
    m.p("Lo que los vecinos de cada fila dicen de su clase", True, 12.5, GRIS, 22)
    t = m._tabla(1, [13], (160, 240))
    c = t.rows[0].cells[0]
    m._celda(c, SUAVE, SUAVE, TONO_HEX)
    m.rico(c.paragraphs[0], "**Qué encontrarás en este manual**")
    for tx in ("Qué se puede hacer con el vecindario de una fila, y qué no.",
               "Las ideas que hacen falta, desde cero y con dibujos.",
               "Los diez widgets, con cada control señalado y explicado.",
               "Once ejercicios guiados, con sus pantallas, sus cifras y sus soluciones.",
               "Cuándo ayuda cada widget y cuándo no, medido con 15 conjuntos de datos.",
               "Cómo leer los resultados, los errores habituales, un glosario y el uso desde Python."):
        m.rico(c.add_paragraph(style="List Bullet"), tx).paragraph_format.space_after = Pt(2)
    m._cierra(t, [13])
    for _ in range(4):
        m.doc.add_paragraph()
    m.p("Versión %s del add-on · Diciembre de 2026" % VERSION, True, 10.5, GRIS, 2)
    m.p("Gualberto Asencio Cortés", True, 10.5, GRIS, 2)
    m.p("Licencia GPL-3.0-or-later", True, 9, GRIS)


def introduccion(m):
    m.h1("1. Qué se puede hacer y qué no")
    m.p("Dime con quién andas y te diré quién eres. **orange_gualbe_xnn** aplica esa idea a una tabla: busca las filas más "
        "parecidas a cada una, su *vecindario*, y mira de qué clases son. Con eso, diez widgets de Orange dibujan las clases, "
        "señalan las filas dudosas y ayudan a otros modelos a predecir.")
    m.h2("1.1. La idea en una imagen")
    m.figura("idea", "De una tabla a un modelo. Todo sale del vecindario de cada fila.", borde=False)
    m.h2("1.2. Lo que sí")
    m.tabla(["Pregunta", "Dónde"], [
        ["¿Mis variables distinguen las clases? ¿Cuáles se confunden?", "Class Space"],
        ["¿Por qué esta fila es dudosa?", "Neighborhood Explorer"],
        ["¿Hay etiquetas equivocadas?", "Row Reliability"],
        ["¿Le vendría bien a mi modelo escuchar a los vecinos?", "Enhanced Learner, Subproblem Learner y Class Splitter"],
        ["¿Con qué variables me puedo quedar?", "Neighborhood Subset"],
        ["¿Cuándo puedo fiarme de la respuesta?", "Support & Confidence"]], [9.4, 7.2])
    m.h2("1.3. Lo que no")
    m.lista("**No hay un modelo mágico.** XNN no acierta más que el kNN normal, y una regresión logística sola suele ganar a "
            "los dos. Lo hemos medido, y las cifras están en el capítulo 6.",
            "**Ninguna ayuda sirve siempre.** Un árbol mejora mucho con sus vecinos; un bosque, poco; y algunos modelos "
            "empeoran.",
            "**No corrige tus datos.** Señala filas raras, y muchas serán correctas. Decidir es cosa tuya.",
            "**No dice por qué.** Que dos filas se parezcan no explica qué causa su clase.")
    m.recuadro("consejo", "Por eso cada resultado lleva al lado su referencia: el modelo sin ayuda, el kNN normal o lo que "
               "saldría con las clases barajadas. **Si no la mejora, el widget lo dice.** Créetelo: es la parte más útil.")
    m.p("Basta con saber usar Orange. Las ideas que hacen falta están en el capítulo 3.")


def primeros_pasos(m):
    m.h1("2. Instalación y primeros pasos")
    m.h2("2.1. Instalar el add-on")
    m.p("Necesitas **Orange 3.32 o posterior** y nada más: el resto ya viene con Orange. Lo hemos probado en macOS con Orange "
        "3.40 y 3.41; en Windows, en Linux y con versiones anteriores, no.")
    m.pasos("En Orange, abre el menú **Options → Add-ons…**",
            "Pulsa **Add more…**, escribe `orange_gualbe_xnn` y acepta.",
            "Marca su casilla en la lista, pulsa **OK** y espera a que termine.",
            "Reinicia Orange. En el panel de widgets aparece la categoría **Extended Nearest Neighbors**, de color rojo.")
    m.recuadro("consejo", "Si prefieres el terminal, usa el Python de Orange, no el del sistema. En macOS: "
               "`/Applications/Orange.app/Contents/MacOS/python -m pip install orange_gualbe_xnn`. Para actualizar, añade "
               "`--upgrade`.")
    m.h2("2.2. Los diez widgets")
    m.con_icono([(m._png("icono_" + i), n, d) for i, n, d in WIDGETS])
    m.p("No hay que usarlos todos ni en orden. Se conectan así:", junto=True)
    m.figura("wf_mapa", "Mapa de widgets. Arriba, los que sirven para mirar una tabla. Abajo, los que ayudan a un modelo. "
             "Test and Score dice si lo consiguen.")
    m.h2("2.3. Un primer vistazo")
    m.p("Dos minutos y dos widgets, para ver si todo funciona:", junto=True)
    m.pasos("Añade **File** al lienzo. Ya trae los datos `iris.tab`.",
            "Conecta **Class Space** y ábrelo. Aparece un triángulo con una esquina para cada clase.",
            "Señala una fila de en medio: verás a sus vecinos y qué parte es de cada clase.",
            "Conecta también **Row Reliability** y mira qué filas están rodeadas de otra clase.")
    m.h2("2.4. Idioma, ayuda y convenciones")
    m.lista("Los **nombres de los widgets y de las conexiones** están siempre en inglés, como en el resto de Orange, para que "
            "los workflows se puedan compartir. Todo lo demás, en español o en inglés.",
            "El **idioma** se cambia con el selector que hay abajo a la derecha en cualquiera de los diez widgets, y vale "
            "para todos.",
            "**F1**, o el botón **?** de abajo a la izquierda, abre la ayuda del widget.",
            "**Este manual** se abre desde el menú **Help → Add-on User Manuals → Extended Nearest Neighbors**. Es la "
            "versión web, así que hace falta conexión.",
            "Todo lo que lleva azar **usa siempre la misma semilla**: si repites, sale lo mismo.")
    m.recuadro("nota", "En este manual, los textos entre comillas y en rojo, como «Vecinos», son etiquetas de la pantalla. Los "
               "nombres de widgets y conexiones se escriben como aparecen en Orange. Los widgets propios de Orange se ven en "
               "inglés.")
    m.h2("2.5. Workflows de ejemplo")
    m.p("El add-on trae seis workflows montados, con datos de Orange y notas en inglés y en español que dicen qué mirar.")
    m.pasos("Abre el menú **Help → Example Workflows**.",
            "Busca los que empiezan por **Extended Nearest Neighbors**: los demás son de Orange o de otros add-ons.",
            "Elige uno y pulsa **Open**.")
    m.figura("ejemplos", "Los ejemplos en el cuadro Example Workflows.", 10.5)
    m.tabla(["Ejemplo", "Qué enseña", "Para seguir"], [
        ["**1.** What the neighborhood says", "Los cuatro widgets básicos, con iris.", "Ejercicios 1 y 2"],
        ["**2.** XNN against ordinary kNN", "Los mismos vecinos, votando de dos maneras.", "Ejercicio 3"],
        ["**3.** Cleaning rows without cheating", "Limpiar antes de probar y limpiar al entrenar.", "Ejercicio 4"],
        ["**4.** Helping a tree, and answering only when sure", "Un árbol solo y ayudado de dos formas, y a qué filas "
         "contestar.", "Ejercicios 5, 6 y 7"],
        ["**5.** Fewer variables, or new ones", "Las variables que bastan, y columnas nuevas.", "Ejercicios 8 y 9"],
        ["**6.** Classes in pieces", "Una clase puede ser varios grupos en uno.", "Ejercicio 10"]], [6.0, 7.2, 3.4], 9)
    m.recuadro("nota", "Orange abre una copia sin nombre: cámbiala sin miedo y, si quieres conservarla, guárdala con "
               "**File → Save As…**")


def ideas(m):
    m.h1("3. Las ideas que necesitas")
    m.p("Siete ideas, en el orden en que aparecen al trabajar. Si ya conoces el kNN, lee al menos los apartados 3.4 a 3.7.")
    m.h2("3.1. El vecindario y su perfil")
    m.p("El **vecindario** de una fila son las k filas más parecidas a ella. Su **perfil** es qué parte de ellas es de cada "
        "clase.", junto=True)
    m.figura("perfil", "Del vecindario al perfil. La fila del centro es de la clase azul.", borde=False)
    m.p("Una etiqueta dice “es azul” y nada más. El perfil dice “es azul, y a su alrededor hay un 30 % de rojo”. Todos los "
        "widgets parten de ese matiz.")
    m.h2("3.2. La distancia y las unidades")
    m.p("“Parecidas” quiere decir cerca, y la distancia suma las diferencias de todas las variables. Si una está en euros y "
        "otra en años, los euros mandan, porque sus números son mayores. **Escalar** lo arregla.", junto=True)
    m.figura("escala", "Las mismas dos filas. Sin escalar, la edad no cuenta.", borde=False)
    m.lista("Con categorías, dos filas iguales están a distancia 0, y dos distintas, a la máxima.",
            "Un hueco se cuenta como una diferencia normal, ni pequeña ni grande.",
            "El escalado se aprende de las filas de entrenamiento y se aplica igual a las nuevas.")
    m.h2("3.3. Cuántos vecinos")
    m.p("Con **pocos** vecinos se ven los detalles, y también el ruido: una sola fila rara cambia la respuesta. Con **muchos**, todo "
        "es más estable, pero las clases pequeñas se borran. Diez es un buen punto de partida. Lo que aparece con 10 y "
        "desaparece con 15 probablemente no estaba ahí.")
    m.h2("3.4. Los cuatro tipos de fila")
    m.figura("tipos", "El tipo depende de cuántos vecinos son de su clase.", borde=False)
    m.tabla(["Tipo", "Vecinos de su clase", "Qué suele ser"], [
        ["**Segura**", "Más del 70 %", "Un caso típico."],
        ["**De frontera**", "Más del 30 % y hasta el 70 %", "Un caso entre dos clases. Son los que más enseñan a un modelo."],
        ["**Rara**", "Más del 10 % y hasta el 30 %", "Un caso poco común de su clase, o un grupo pequeño."],
        ["**Aislada**", "El 10 % o menos", "Una excepción o una etiqueta equivocada."]], [3.2, 5.0, 8.4])
    m.recuadro("atencion", "**Rara no quiere decir errónea.** En medicina o en fraude, las filas raras pueden ser justo las que "
               "importan.")
    m.h2("3.5. Que la clase no se cuele")
    m.p("Los vecinos se buscan sin mirar la clase, y ninguna fila se cuenta a sí misma. Parece suficiente y no lo es: la clase "
        "puede colarse por caminos más largos, a través de los vecinos. Este add-on cierra los que conocemos, y tiene una prueba "
        "que lo vigila: **con las clases barajadas, ningún modelo debe parecer bueno**. El apartado 4.8 cuenta el caso más "
        "difícil, varias filas casi iguales, donde todavía se nota un poco.")
    m.h2("3.6. Probar sin hacer trampa")
    m.p("Para saber cuánto acierta un modelo hay que preguntarle por filas que no ha visto. Y eso vale también para lo que se "
        "hace *antes* del modelo: limpiar, elegir variables o crear columnas. Si se hace con todas las filas, el examen ya "
        "está contaminado.", junto=True)
    m.figura("trampa", "Limpiar antes de repartir las filas, y limpiar solo lo que sirve para aprender.", borde=False)
    m.p("Para hacerlo bien sirve la conexión **Preprocessor**, que repite el trabajo dentro de cada entrenamiento.")
    m.recuadro("consejo", "La regla cabe en una línea: **las salidas de datos son para mirar; los Preprocessor y los Learner, "
               "para probar.**")
    m.h2("3.7. Qué es “mejor”")
    m.lista("**Acierto**: cuántas filas acierta. Se entiende bien, pero engaña si una clase es mucho mayor que las demás.",
            "**AUC**: si se elige al azar un caso que sí y otro que no, cuántas veces da más probabilidad al que sí. 0,5 es "
            "tirar una moneda; 1, la perfección.",
            "**Brier**: cuánto se apartan las probabilidades de lo que pasó. Cuanto más bajo, mejor.")
    m.p("Una diferencia entre dos modelos puede ser suerte del reparto. Los widgets calculan un **margen** y solo dicen «Sí, "
        "ayuda» si la diferencia lo supera. Si no, dicen «No hay una diferencia clara», que es la respuesta más frecuente. El "
        "apartado 7.2 lo explica con un ejemplo.")


def contenido(m):
    """Todo el manual, menos la portada y el índice. Lo usan el Word y la web (manual_web.py)."""
    m = ConCifras(m)
    introduccion(m)
    primeros_pasos(m)
    ideas(m)
    widgets_texto.widgets(m)
    ejercicios_texto.escribe(m)
    lectura_texto.ayudas(m)
    lectura_texto.lectura(m)
    lectura_texto.errores(m)
    lectura_texto.mensajes(m)
    lectura_texto.apendices(m)


def escribe(capturas, salida, trabajo, paginas):
    m = Manual(capturas, trabajo, paginas)
    portada(m)
    m.titulo(1, "Índice", indice=False)
    hueco = m.doc.add_paragraph()._p
    contenido(m)
    m.pon_indice(hueco)
    m.cabecera_y_pie("Extended Nearest Neighbors para Orange · Manual de usuario")
    c = m.doc.core_properties
    c.title = "Extended Nearest Neighbors para Orange: manual de usuario"
    c.author, c.subject, c.language = "Gualberto Asencio Cortés", "orange_gualbe_xnn " + VERSION, "es-ES"
    c.comments = c.keywords = ""
    m.doc.save(salida)
    return m.indice


def a_pdf(docx, carpeta):
    with tempfile.TemporaryDirectory() as perfil:
        subprocess.run([SOFFICE, "-env:UserInstallation=file://" + perfil, "--headless",
                        "--convert-to", "pdf", "--outdir", carpeta, docx], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return os.path.join(carpeta, os.path.splitext(os.path.basename(docx))[0] + ".pdf")


def busca_paginas(pdf, indice):
    """En qué página está cada título: las que tienen puntos de relleno son del índice."""
    from pypdf import PdfReader
    textos = ["".join(p.extract_text().split()) for p in PdfReader(pdf).pages]
    i = next(n for n, t in enumerate(textos) if "Índice" in t)
    while textos[i].count("....") > 3 or "Índice" in textos[i][:80]:
        i += 1
    out = {}
    for _, text, _ in indice:
        clave = "".join(text.split())
        i = next(n for n in range(i, len(textos)) if clave in textos[n])
        out[text] = i + 1
    return out, len(textos)


def main():
    capturas, salida = (os.path.abspath(a) for a in sys.argv[1:3])
    docx = os.path.join(salida, NOMBRE + ".docx")
    with tempfile.TemporaryDirectory() as t:
        borrador = os.path.join(t, NOMBRE + ".docx")
        indice = escribe(capturas, borrador, t, {})
        paginas, n = busca_paginas(a_pdf(borrador, t), indice)
        escribe(capturas, docx, t, paginas)
    pdf = a_pdf(docx, salida)
    otra, total = busca_paginas(pdf, indice)
    assert otra == paginas and total == n, "el índice ha movido las páginas"
    print(json.dumps(paginas, ensure_ascii=False, indent=1))
    print("%d páginas, %.1f y %.1f MB" % (total, os.path.getsize(docx) / 1e6,
                                        os.path.getsize(pdf) / 1e6))


if __name__ == "__main__":
    main()
