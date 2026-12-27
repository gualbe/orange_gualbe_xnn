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

   The other six use the neighborhood to improve **any other model**, or to know it better:

   5. :ref:`neighborhood features` turns what the neighbors say into new variables.
   6. :ref:`enhanced learner` helps a model in three ways and says whether they are worth it.
   7. :ref:`class splitter` splits classes that are several groups in one.
   8. :ref:`subproblem learner` trains a model for each group of rows and blends their answers.
   9. :ref:`neighborhood subset` looks for the variables that are enough for the neighbors.
   10. :ref:`support & confidence` shows how often a model is right if it only answers when it is sure.

   **What to expect.** Each result comes with its reference: ordinary kNN, always giving the same answer, or
   the same computation with the classes shuffled. If there is no improvement, the widget says so. XNN is
   not a kNN that always wins: in our tests it gives better probabilities when there are few neighbors, and
   does not get more rows right (the figures are in :ref:`xnn`). The help of the neighborhood depends on the
   model: a single tree gains a lot and logistic regression, little; each page says what we measured, also
   where it makes things worse.

   **How the class is kept out.** The class is never part of the distance, a row is never its own neighbor,
   and what depends on the class of the row itself goes to the metas of the table, never to its variables,
   where a model would find the answer. The columns of :ref:`neighborhood features` are measured with
   rows of other parts of the table, and those of new rows only look at the training ones.

   Every widget has a language selector (English / Español) in its status bar; this help follows it, and
   also has its own buttons at the top of each page.

   To start with a ready-made case, open **Help → Example Workflows** in the menu of Orange: those of this
   add-on start with “Extended Nearest Neighbors”.

   To learn step by step there is a `user manual <https://gualbe.github.io/orange_gualbe_xnn/>`__, in Spanish, with eleven
   exercises. It also opens from Orange, in **Help → Add-on User Manuals**.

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

   Los otros seis usan el vecindario para mejorar **cualquier otro modelo**, o para conocerlo mejor:

   5. :ref:`neighborhood features` convierte lo que dicen los vecinos en variables nuevas.
   6. :ref:`enhanced learner` ayuda a un modelo de tres maneras y dice si merecen la pena.
   7. :ref:`class splitter` parte las clases que son varios grupos en uno.
   8. :ref:`subproblem learner` entrena un modelo para cada grupo de filas y mezcla sus respuestas.
   9. :ref:`neighborhood subset` busca las variables que les bastan a los vecinos.
   10. :ref:`support & confidence` enseña cuánto acierta un modelo si solo contesta cuando está seguro.

   **Qué esperar.** Cada resultado va con su referencia: el kNN normal, dar siempre la misma respuesta o el
   mismo cálculo con las clases barajadas. Si no hay mejora, el widget lo dice. XNN no es un kNN que gane
   siempre: en nuestras pruebas da mejores probabilidades cuando hay pocos vecinos, y no acierta más filas
   (las cifras están en :ref:`xnn`). La ayuda del vecindario depende del modelo: un árbol solo gana mucho y
   la regresión logística, poco; cada página dice lo que hemos medido, también donde empeora.

   **Cómo se evita que la clase se cuele.** La clase nunca entra en la distancia, una fila nunca es su
   propia vecina y lo que depende de la clase de la propia fila va a las metas de la tabla, nunca a sus
   variables, donde un modelo encontraría la respuesta. Las columnas de :ref:`neighborhood features` se miden
   con filas de otras partes de la tabla, y las de filas nuevas solo miran las de entrenamiento.

   Cada widget tiene un selector de idioma (English / Español) en su barra de estado; esta ayuda lo sigue, y
   además tiene sus propios botones arriba de cada página.

   Para empezar con un caso resuelto, abre **Help → Example Workflows** en el menú de Orange: los de este
   add-on empiezan por «Extended Nearest Neighbors».

   Para aprender paso a paso hay un `manual de usuario <https://gualbe.github.io/orange_gualbe_xnn/>`__ con once
   ejercicios. También se abre desde Orange, en **Help → Add-on User Manuals**.

.. toctree::
   :maxdepth: 1
   :caption: Widgets

   widgets/classspace
   widgets/neighborhoodexplorer
   widgets/xnn
   widgets/rowreliability
   widgets/neighborhoodfeatures
   widgets/enhancedlearner
   widgets/classsplitter
   widgets/subproblemlearner
   widgets/neighborhoodsubset
   widgets/supportconfidence

.. toctree::
   :maxdepth: 1
   :caption: About / Acerca de

   licencia
