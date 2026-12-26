orange_gualbe_xnn
=================

.. container:: lang-en

   **Extended Nearest Neighbors** add-on for Orange Data Mining: what the neighborhood of each row says
   about its class.

   The class label says which class a row belongs to, but not whether it is in the middle of its class, on
   the border or surrounded by another one. Its neighbors do say it. These widgets show it, use it to
   predict and use it to find rows worth a second look.

   1. :ref:`class space` draws a map with a corner for each class and puts every row where its neighborhood
      says.
   2. :ref:`neighborhood explorer` looks at one row: who its neighbors are, how they vote and which
      variables bring them together or keep them apart.
   3. :ref:`xnn` predicts with neighbors that also tell what surrounds them, next to ordinary kNN.
   4. :ref:`row reliability` finds safe, borderline, rare and outlying rows, and labels that look wrong. You
      decide what to do with them.

   **What to expect.** Each result comes with its reference: ordinary kNN, always giving the same answer, or
   the same computation with the classes shuffled. If there is no improvement, the widget says so. XNN is
   not a kNN that always wins: in our tests it gives better probabilities when there are few neighbors, and
   does not get more rows right (the figures are in :ref:`xnn`).

   **How the class is kept out.** The class is never part of the distance, a row is never its own neighbor,
   and what is computed from the neighborhood goes to the metas of the table, never to its variables, where
   a model would find the answer.

   Every widget has a language selector (English / Español) in its status bar; this help follows it, and
   also has its own buttons at the top of each page.

   To start with a ready-made case, open **Help → Example Workflows** in the menu of Orange: those of this
   add-on start with “Extended Nearest Neighbors”.

.. container:: lang-es

   Add-on **Extended Nearest Neighbors** para Orange Data Mining: lo que el vecindario de cada fila dice de
   su clase.

   La etiqueta dice de qué clase es una fila, pero no si está en el centro de su clase, en la frontera o
   rodeada de otra. Sus vecinos sí lo dicen. Estos widgets lo enseñan, lo usan para predecir y lo usan para
   encontrar filas que conviene mirar otra vez.

   1. :ref:`class space` dibuja un mapa con un vértice por clase y pone cada fila donde dice su vecindario.
   2. :ref:`neighborhood explorer` mira una fila: quiénes son sus vecinos, qué vota cada uno y qué variables
      los acercan o los separan.
   3. :ref:`xnn` predice con vecinos que cuentan también lo que tienen alrededor, junto al kNN normal.
   4. :ref:`row reliability` encuentra filas seguras, de frontera, raras y aisladas, y etiquetas que parecen
      erróneas. Tú decides qué hacer con ellas.

   **Qué esperar.** Cada resultado va con su referencia: el kNN normal, dar siempre la misma respuesta o el
   mismo cálculo con las clases barajadas. Si no hay mejora, el widget lo dice. XNN no es un kNN que gane
   siempre: en nuestras pruebas da mejores probabilidades cuando hay pocos vecinos, y no acierta más filas
   (las cifras están en :ref:`xnn`).

   **Cómo se evita que la clase se cuele.** La clase nunca entra en la distancia, una fila nunca es su
   propia vecina y lo que se calcula con el vecindario va a las metas de la tabla, nunca a sus variables,
   donde un modelo encontraría la respuesta.

   Cada widget tiene un selector de idioma (English / Español) en su barra de estado; esta ayuda lo sigue, y
   además tiene sus propios botones arriba de cada página.

   Para empezar con un caso resuelto, abre **Help → Example Workflows** en el menú de Orange: los de este
   add-on empiezan por «Extended Nearest Neighbors».

.. toctree::
   :maxdepth: 1
   :caption: Widgets

   widgets/classspace
   widgets/neighborhoodexplorer
   widgets/xnn
   widgets/rowreliability

.. toctree::
   :maxdepth: 1
   :caption: About / Acerca de

   licencia
