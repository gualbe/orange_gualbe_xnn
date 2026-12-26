# orange_gualbe_xnn

**[English](#english)** · **[Español](#español)**

![Class Space](https://raw.githubusercontent.com/gualbe/orange_gualbe_xnn/main/doc/images/classspace_en.png)

## English

Add-on for [Orange Data Mining](https://orangedatamining.com/): **what the neighborhood of each row says about its
class**. The label says which class a row belongs to, but not whether it is in the middle of its class, on the
border or surrounded by another one. Its neighbors do. Four widgets, in the **Extended Nearest Neighbors**
category, with their interface and help in English and Spanish.

| Widget | What it does |
|---|---|
| **Class Space** | A map with a corner for each class, where every row sits where its neighborhood says: a line with two classes, a triangle with three, and with more a readable projection that says how much is lost. Linked selection; point at a row to see its neighbors and its profile. |
| **Neighborhood Explorer** | One row: its neighbors and what each votes, the nearest row of each class, and which variables bring them together or keep them apart. Also without a class, or with rows from another table. |
| **XNN** | Learner and model. Neighbors vote with their label, with their own neighborhood too, or with how near each class is. Fixed k, chosen by leave-one-out or one per row, with the curve of ordinary kNN in the same chart. Categorical and numeric targets. |
| **Row Reliability** | Safe, borderline, rare and outlying rows, and labels that look wrong, in a table to review them. You decide what to set aside; its Preprocessor only cleans the training rows. |

**What to expect.** Compared with ordinary kNN in 15 data sets, XNN orders the rows better when there are few
neighbors (with 3, AUC 0.892 against 0.877, better in 13 of 15), but it does not get more rows right, and with many
neighbors it gets fewer. Every widget shows its reference and says so when there is no improvement.

It needs nothing but Orange. Tested on macOS with Orange 3.40 and 3.41; not yet on Windows or Linux. To start, open
**Help → Example Workflows** and look for “Extended Nearest Neighbors”. To install it, in Orange: **Options →
Add-ons… → Add more…**, type `orange_gualbe_xnn`, and restart Orange.

The method and its references are explained in the help of each widget.

## Español

Add-on para [Orange Data Mining](https://orangedatamining.com/): **lo que el vecindario de cada fila dice de su
clase**. La etiqueta dice de qué clase es una fila, pero no si está en el centro de su clase, en la frontera o rodeada
de otra. Sus vecinos sí lo dicen. Cuatro widgets, en la categoría **Extended Nearest Neighbors**, con la interfaz y la
ayuda en inglés y en español.

### Instalación

Desde Orange: menú **Options → Add-ons…**, botón **Add more…**, escribe
`orange_gualbe_xnn` y reinicia Orange.

O con `pip`, en el mismo entorno de Python que Orange:

```bash
pip install orange_gualbe_xnn
```

No necesita nada más que Orange. Se ha probado en macOS con Orange 3.40 y 3.41; en Windows y Linux, todavía no.

### Widgets

| Widget | Qué hace |
|---|---|
| **Class Space** | Un mapa con un vértice por clase, en el que cada fila está donde dice su vecindario: una línea con dos clases, un triángulo con tres y, con más, una proyección legible que dice lo que se pierde. Selección enlazada; al señalar una fila se ven sus vecinos y su perfil. |
| **Neighborhood Explorer** | Una fila: sus vecinos y qué vota cada uno, la más cercana de cada clase y qué variables los acercan o los separan. También sin clase, o con filas de otra tabla. |
| **XNN** | Learner y modelo. Los vecinos votan con su etiqueta, también con su propio vecindario, o con lo cerca que está cada clase. k fijo, elegido dejando una fuera o uno por fila, con la curva del kNN normal en el mismo gráfico. Objetivo de categorías o numérico. |
| **Row Reliability** | Filas seguras, de frontera, raras y aisladas, y etiquetas que parecen erróneas, en una tabla para revisarlas. Tú decides qué apartar; su Preprocessor solo limpia las filas de entrenamiento. |

### Qué esperar

Comparado con el kNN normal en 15 conjuntos de datos, XNN ordena mejor las filas cuando hay pocos vecinos (con 3, AUC
0,892 frente a 0,877, mejor en 13 de 15), pero no acierta más, y con muchos vecinos acierta menos. Cada widget enseña su
referencia y dice cuándo no hay mejora.

### El método

Se explica en la ayuda de cada widget, con sus referencias bibliográficas.

### Workflows de ejemplo

En Orange, menú **Help → Example Workflows**: el título de los ejemplos de este
add-on empieza por «Extended Nearest Neighbors».

1. **Lo que dice el vecindario**: los cuatro widgets con los datos iris.
2. **XNN frente al kNN normal**: los mismos vecinos, con validación cruzada.
3. **Limpiar sin hacer trampa**: por qué no se prueba un modelo sin las filas difíciles.

Se describen en `assets/generar_ejemplos.py`, que los monta con los widgets reales
y los guarda en `orangecontrib/orange_gualbe_xnn/tutorials/`:

```bash
python assets/generar_ejemplos.py
```

### Ayuda de los widgets

La ayuda (F1 / icono "?") se genera con Sphinx dentro del propio paquete y debe
reconstruirse antes de empaquetar:

```bash
pip install sphinx
python -m sphinx -b html doc orangecontrib/orange_gualbe_xnn/_help/html
```

Las capturas las hace `assets/capturas_ayuda.py`, y las cifras, `assets/medir_xnn.py` y `assets/medir_limpieza.py`.

### Mantenimiento y publicación en PyPI

Este repositorio es la **fuente de verdad** del add-on. La publicación en
[PyPI](https://pypi.org/project/orange-gualbe-xnn/) es automática mediante
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/): al publicar una
release `vX.Y.Z` en GitHub, el workflow `.github/workflows/publish.yml` genera la
ayuda, construye el paquete, lo sube a PyPI y adjunta los ficheros a la release.
El workflow rechaza la publicación si la etiqueta no coincide con la versión de
`pyproject.toml`.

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

**Cómo citar.** Si usas el add-on en un trabajo académico, cítalo con los
metadatos de [`CITATION.cff`](https://github.com/gualbe/orange_gualbe_xnn/blob/main/CITATION.cff)
(GitHub ofrece «Cite this repository» con el formato APA o BibTeX), por ejemplo:

> Asencio Cortés, G. (2026). *orange_gualbe_xnn* (versión X.Y.Z)
> [Software]. https://github.com/gualbe/orange_gualbe_xnn

**Componentes de terceros.** El add-on depende de Orange Data Mining (GPL-3.0 o
posterior, Bioinformatics Laboratory, Universidad de Liubliana), que se instala
aparte. No se ha copiado código de Orange ni de otros proyectos.
