# orange_gualbe_xnn

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_xnn/main/assets/banner.svg" alt="orange_gualbe_xnn" width="860">
</p>

<p align="center">
  <a href="https://pypi.org/project/orange-gualbe-xnn/"><img src="https://img.shields.io/pypi/v/orange-gualbe-xnn?label=PyPI&color=blue" alt="PyPI"></a>
  <a href="https://github.com/gualbe/orange_gualbe_xnn/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue" alt="License: GPL-3.0-or-later"></a>
  <a href="https://orangedatamining.com/"><img src="https://img.shields.io/badge/Orange3-add--on-F7941D" alt="Orange3 add-on"></a>
  <a href="https://doi.org/10.5281/zenodo.25682370"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25682370.svg" alt="DOI"></a>
</p>

**[English](#english)** · **[Español](#español)**

## English

Add-on for [Orange Data Mining](https://orangedatamining.com/): **what the neighborhood of each row says about its
class**. The label says which class a row belongs to, but not whether it is in the middle of its class, on the
border or surrounded by another one. Its neighbors do. Ten widgets, in the **Extended Nearest Neighbors**
category, with their interface and help in English and Spanish.

![Class Space with the iris dataset: a triangle with a corner for each class](https://raw.githubusercontent.com/gualbe/orange_gualbe_xnn/main/doc/images/classspace_en.png)

### Widgets

| Widget | What it does |
|---|---|
| **Class Space** | A map with a corner for each class, where every row sits where its neighborhood says: a line with two classes, a triangle with three, and with more a readable projection that says how much is lost. Linked selection; point at a row to see its neighbors and its profile. |
| **Neighborhood Explorer** | One row: its neighbors and what each votes, the nearest row of each class, and which variables bring them together or keep them apart. Also without a class, or with rows from another table. |
| **XNN** | Learner and model. Neighbors vote with their label, with their own neighborhood too, or with how near each class is. Fixed k, chosen by leave-one-out or one per row, with the curve of ordinary kNN in the same chart. Categorical and numeric targets. |
| **Row Reliability** | Safe, borderline, rare and outlying rows, and labels that look wrong, in a table to review them. You decide what to set aside; its Preprocessor only cleans the training rows. |
| **Neighborhood Features** | New variables with what the neighbors say (votes, how near each class is, how far they reach), for any model. The class of the row itself is left out. |
| **Enhanced Learner** | Any Learner, helped by extended labels, new columns or weights, and compared with the model alone. |
| **Class Splitter** | Splits classes that are several groups in one, so that a simple model can learn them. It always answers with the original classes. |
| **Subproblem Learner** | A model for each group of rows and a shared answer for those in between. It tells whether that beats a single model. |
| **Neighborhood Subset** | The variables that are enough for the neighbors, next to what would be found with the classes shuffled. |
| **Support & Confidence** | How often a model is right if it only answers when it is sure, for any model tested in Orange. |

### Installation

In Orange: **Options → Add-ons… → Add more…**, type `orange_gualbe_xnn`, and restart Orange. Or with `pip`, in the same
Python environment as Orange:

```bash
pip install orange_gualbe_xnn
```

It needs nothing but Orange 3.32 or later. Tested on macOS with Orange 3.40 and 3.41; not yet on Windows or Linux.

### Example workflows

In Orange, **Help → Example Workflows**: the titles of the six in this add-on start with “Extended Nearest Neighbors”.
Their notes are in English and Spanish, and their data come with Orange.

1. **What the neighborhood says**: the four basic widgets with the iris data.
2. **XNN against ordinary kNN**: the same neighbors, with cross-validation.
3. **Cleaning rows without cheating**: why a model is not tested without the difficult rows.
4. **Helping a tree**: extended labels, a tree for each group, and answering only when it is sure.
5. **Fewer variables, or new ones**: Neighborhood Subset and Neighborhood Features, tested without cheating.
6. **Classes in pieces**: naive Bayes with the Titanic classes split into zones.

### User manual

In Orange, **Help → Add-on User Manuals → Extended Nearest Neighbors**. What can and cannot be done, the ideas you need,
the ten widgets control by control, when each one helps and when it does not, and eleven step-by-step exercises with
their screenshots and solutions. **The manual is in Spanish**; the help of each widget (F1), which explains the method
and gives its references, is in English and Spanish.

- [Manual on the web (Spanish)](https://gualbe.github.io/orange_gualbe_xnn/), with a search box
- [Manual in PDF (Spanish)](https://github.com/gualbe/orange_gualbe_xnn/blob/main/manual/Manual_usuario_orange_gualbe_xnn.pdf)

### What to expect

Compared with ordinary kNN in 15 data sets, XNN orders the rows better when there are few neighbors (with 3, AUC 0.892
against 0.877, better in 13 of 15), but it does not get more rows right, and with many neighbors it gets fewer.

The help of the neighborhood depends on the model: in the same data sets, extended labels take a single tree from an AUC
of 0.832 to 0.888 (better in 15 of 15) and a model for each group improves random forests in 14 of 15, but weights help
no model and splitting classes helps only naive Bayes. Every widget shows its reference and says so when there is no
improvement.

### Development

How to build, test and publish it: [`DESARROLLO.md`](https://github.com/gualbe/orange_gualbe_xnn/blob/main/DESARROLLO.md) (in
Spanish). What changed in each version: [`CHANGELOG.md`](https://github.com/gualbe/orange_gualbe_xnn/blob/main/CHANGELOG.md)
(in Spanish).

### License and authorship

**Author:** Gualberto Asencio Cortés · Copyright © 2026.

Free software under the [GPL-3.0-or-later](https://github.com/gualbe/orange_gualbe_xnn/blob/main/LICENSE), with the
additional terms in [`NOTICE`](https://github.com/gualbe/orange_gualbe_xnn/blob/main/NOTICE): keep the attribution to the
author, mark modified versions as such, and publish them under another name.

It depends on Orange Data Mining (GPL-3.0 or later, Bioinformatics Laboratory, University of Ljubljana), which is
installed separately. No code has been copied from Orange or from other projects.

### Citing

With its general Zenodo DOI, [10.5281/zenodo.25682370](https://doi.org/10.5281/zenodo.25682370), which always leads to the
latest version:

> Asencio Cortés, G. (2026). *orange_gualbe_xnn* [Software]. Zenodo.
> https://doi.org/10.5281/zenodo.25682370

The metadata are in [`CITATION.cff`](https://github.com/gualbe/orange_gualbe_xnn/blob/main/CITATION.cff); GitHub gives
them in APA or BibTeX format with “Cite this repository”. Each version also has its own DOI on Zenodo.

## Español

Add-on para [Orange Data Mining](https://orangedatamining.com/): **lo que el vecindario de cada fila dice de su
clase**. La etiqueta dice de qué clase es una fila, pero no si está en el centro de su clase, en la frontera o rodeada
de otra. Sus vecinos sí lo dicen. Diez widgets, en la categoría **Extended Nearest Neighbors**, con la interfaz y la
ayuda en inglés y en español.

![Class Space con los datos iris: un triángulo con un vértice por clase](https://raw.githubusercontent.com/gualbe/orange_gualbe_xnn/main/doc/images/classspace_es.png)

### Widgets

| Widget | Qué hace |
|---|---|
| **Class Space** | Un mapa con un vértice por clase, en el que cada fila está donde dice su vecindario: una línea con dos clases, un triángulo con tres y, con más, una proyección legible que dice lo que se pierde. Selección enlazada; al señalar una fila se ven sus vecinos y su perfil. |
| **Neighborhood Explorer** | Una fila: sus vecinos y qué vota cada uno, la más cercana de cada clase y qué variables los acercan o los separan. También sin clase, o con filas de otra tabla. |
| **XNN** | Learner y modelo. Los vecinos votan con su etiqueta, también con su propio vecindario, o con lo cerca que está cada clase. k fijo, elegido dejando una fuera o uno por fila, con la curva del kNN normal en el mismo gráfico. Objetivo de categorías o numérico. |
| **Row Reliability** | Filas seguras, de frontera, raras y aisladas, y etiquetas que parecen erróneas, en una tabla para revisarlas. Tú decides qué apartar; su Preprocessor solo limpia las filas de entrenamiento. |
| **Neighborhood Features** | Variables nuevas con lo que dicen los vecinos (votos, lo cerca que está cada clase, hasta dónde llegan), para cualquier modelo. La clase de la propia fila no cuenta. |
| **Enhanced Learner** | Un Learner cualquiera, ayudado con etiquetas extendidas, columnas nuevas o pesos, y comparado con el modelo solo. |
| **Class Splitter** | Parte las clases que son varios grupos en uno, para que un modelo sencillo las aprenda. Contesta siempre con las clases originales. |
| **Subproblem Learner** | Un modelo para cada grupo de filas y una respuesta compartida para las de en medio. Dice si eso gana a un solo modelo. |
| **Neighborhood Subset** | Las variables que les bastan a los vecinos, junto a lo que se encontraría con las clases barajadas. |
| **Support & Confidence** | Cuánto acierta un modelo si solo contesta cuando está seguro, con cualquier modelo probado en Orange. |

### Instalación

En Orange: **Options → Add-ons… → Add more…**, escribe `orange_gualbe_xnn` y reinicia Orange. O con `pip`, en el mismo
entorno de Python que Orange:

```bash
pip install orange_gualbe_xnn
```

No necesita nada más que Orange 3.32 o posterior. Probado en macOS con Orange 3.40 y 3.41; en Windows y Linux, todavía
no.

### Workflows de ejemplo

En Orange, **Help → Example Workflows**: el título de los seis de este add-on empieza por «Extended Nearest Neighbors».
Sus notas están en inglés y en español, y sus datos vienen con Orange.

1. **Lo que dice el vecindario**: los cuatro widgets básicos con los datos iris.
2. **XNN frente al kNN normal**: los mismos vecinos, con validación cruzada.
3. **Limpiar sin hacer trampa**: por qué no se prueba un modelo sin las filas difíciles.
4. **Ayudar a un árbol**: etiquetas extendidas, un árbol por grupo y contestar solo cuando está seguro.
5. **Menos variables, o variables nuevas**: Neighborhood Subset y Neighborhood Features, probados sin hacer trampa.
6. **Clases en trozos**: naive Bayes con las clases del Titanic partidas en zonas.

### Manual de usuario

En Orange, **Help → Add-on User Manuals → Extended Nearest Neighbors**. Qué se puede hacer y qué no, las ideas
necesarias, los diez widgets control a control, cuándo ayuda cada uno y cuándo no, y once ejercicios paso a paso, con sus
capturas y sus soluciones. La ayuda de cada widget (F1) explica el método, con sus referencias bibliográficas.

- [Manual en la web](https://gualbe.github.io/orange_gualbe_xnn/), con buscador
- [Manual en PDF](https://github.com/gualbe/orange_gualbe_xnn/blob/main/manual/Manual_usuario_orange_gualbe_xnn.pdf)

### Qué esperar

Comparado con el kNN normal en 15 conjuntos de datos, XNN ordena mejor las filas cuando hay pocos vecinos (con 3, AUC
0,892 frente a 0,877, mejor en 13 de 15), pero no acierta más, y con muchos vecinos acierta menos.

La ayuda del vecindario depende del modelo: en los mismos conjuntos, las etiquetas extendidas llevan un árbol solo de un
AUC de 0,832 a 0,888 (mejor en 15 de 15) y un modelo por grupo mejora al bosque en 14 de 15, pero los pesos no ayudan a
ningún modelo y partir las clases solo ayuda a naive Bayes. Cada widget enseña su referencia y dice cuándo no hay mejora.

### Desarrollo

Cómo se construye, se prueba y se publica: [`DESARROLLO.md`](https://github.com/gualbe/orange_gualbe_xnn/blob/main/DESARROLLO.md).
Qué cambió en cada versión: [`CHANGELOG.md`](https://github.com/gualbe/orange_gualbe_xnn/blob/main/CHANGELOG.md).

### Licencia y autoría

**Autor:** Gualberto Asencio Cortés · Copyright © 2026.

`orange_gualbe_xnn` es software libre bajo la licencia
[GPL-3.0-or-later](https://github.com/gualbe/orange_gualbe_xnn/blob/main/LICENSE)
(GNU GPL versión 3 o posterior), la misma familia de licencia que Orange, del que
el add-on importa y hereda clases.

Además, al amparo del artículo 7 de la GPL-3, el fichero
[`NOTICE`](https://github.com/gualbe/orange_gualbe_xnn/blob/main/NOTICE) añade
unos términos adicionales que se aplican al material del autor:

- **Atribución (7 b):** toda copia o versión modificada, completa o parcial, debe
  conservar el aviso de copyright y la atribución de autoría a Gualberto Asencio
  Cortés en los ficheros fuente, en la documentación y en `NOTICE`.
- **Origen y versiones modificadas (7 c):** no se puede falsear el origen del
  material; las versiones modificadas deben marcarse como distintas del original
  y no pueden presentarse como el add-on original ni como publicadas o
  respaldadas por su autor.
- **Nombres (7 e):** no se concede ningún derecho sobre los nombres
  «orange_gualbe», «Orange Gualbe» ni «Gualbe».

**Forks y versiones derivadas.** Puedes estudiar, modificar y redistribuir el
código en los términos de la GPL-3, pero si distribuyes una versión modificada
debes publicarla con otro nombre de paquete y de proyecto (que no contenga esos
nombres), indicar que es una versión modificada de `orange_gualbe_xnn` y no
presentarla como oficial ni como obra del autor.

**Componentes de terceros.** El add-on depende de Orange Data Mining (GPL-3.0 o
posterior, Bioinformatics Laboratory, Universidad de Liubliana), que se instala
aparte. No se ha copiado código de Orange ni de otros proyectos.

### Cómo citar

Cita el add-on con su DOI general de Zenodo,
[10.5281/zenodo.25682370](https://doi.org/10.5281/zenodo.25682370), que remite siempre a la
última versión (cada una tiene además el suyo). También puedes tomar los metadatos de
[`CITATION.cff`](https://github.com/gualbe/orange_gualbe_xnn/blob/main/CITATION.cff)
(GitHub ofrece «Cite this repository» con el formato APA o BibTeX), por ejemplo:

> Asencio Cortés, G. (2026). *orange_gualbe_xnn* (versión X.Y.Z)
> [Software]. Zenodo. https://doi.org/10.5281/zenodo.25682370
