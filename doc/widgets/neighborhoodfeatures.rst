.. _neighborhood features:

Neighborhood Features
=====================

.. container:: lang-en

   **New variables with what the neighbors of each row say, for any model.**

   .. image:: ../images/neighborhoodfeatures_en.png
      :alt: Neighborhood Features: how much each column tells and how one is spread in each class

   **Inputs**: **Data** and, optionally, **Reference Data**, with a target: then the neighbors are looked for
   there, and Data may come without one.

   **Outputs**: **Data**, with the new columns, and **Preprocessor**, which computes them inside the training
   of a model.

   - **How its neighbors vote**: the share of the neighbors in each class (*XNN p(class)*). With a numeric
     target, their mean and their standard deviation.
   - **How near each class is**: from the distance to the nearest row of each one (*XNN near(class)*). Only
     with a categorical target.
   - **How far its neighborhood reaches**: 1 is the usual; more, a row in a sparse area (*XNN Reach*). It does
     not look at the class.
   - **As metas, what its own class says**: the share of its neighbors that are of its class, and its type.
     They are for looking at, not for a model: they give the class away.

   **On the left**, how much each column tells on its own: the area under the ROC curve with classes (0.5 is
   nothing) or the rank correlation with a numeric target. **On the right**, how the one you click is spread in
   each class.

   **How the class is kept out.** A row is never one of its neighbors. That is not enough when there are
   identical rows: each would leave itself out of the same group, and what is missing would tell its class.
   That is why identical rows are split into two halves with the same classes, and each half is measured with
   the other. New rows are measured against the training ones.

   .. warning::

      **Do not test a model with the Data output.** Its columns were computed with the classes of all the rows, also those of the test. Connect **Preprocessor** to the model and test it with the original data.

   **What to expect.** AUC, measured in 15 data sets with 10-fold cross-validation repeated 3 times, everything
   computed inside the training:

   ==================== ====== =================
   Model                Alone  With the columns
   ==================== ====== =================
   Tree                 0.832  0.829 (6–8)
   Logistic regression  0.909  0.916 (8–6)
   Random forest        0.902  0.900 (8–6)
   Naive Bayes          0.907  0.914 (8–5)
   kNN                  0.846  0.849 (9–4) ✓
   ==================== ====== =================

   In parentheses, in how many of the 15 data sets it does better and worse than the model alone. ✓ and ✗: the
   difference is unlikely to be luck (Wilcoxon test, p < 0.05); there are many comparisons, so one or two may
   still be. The probabilities of logistic regression do improve (Brier 0.170 → 0.153, better in 10 of 15). For
   a single tree, :ref:`enhanced learner` or :ref:`subproblem learner` give more.

.. container:: lang-es

   **Variables nuevas con lo que dicen los vecinos de cada fila, para cualquier modelo.**

   .. image:: ../images/neighborhoodfeatures_es.png
      :alt: Neighborhood Features: cuánto dice cada columna y cómo se reparte una en cada clase

   **Entradas**: **Data** y, si se quiere, **Reference Data**, con un objetivo: entonces los vecinos se buscan
   ahí y Data puede venir sin él.

   **Salidas**: **Data**, con las columnas nuevas, y **Preprocessor**, que las calcula dentro del entrenamiento
   de un modelo.

   - **Qué votan sus vecinos**: la parte de los vecinos que es de cada clase (*XNN p(clase)*). Con un objetivo
     numérico, su media y su desviación típica.
   - **Lo cerca que está cada clase**: sale de la distancia a la fila más próxima de cada una (*XNN
     near(clase)*). Solo con un objetivo de categorías.
   - **Hasta dónde llega su vecindario**: 1 es lo normal; más, una fila en una zona despoblada (*XNN Reach*).
     No mira la clase.
   - **En las metas, lo que dice su propia clase**: la parte de sus vecinos que es de su clase, y su tipo. Son
     para mirarlas, no para un modelo: delatan la clase.

   **A la izquierda**, cuánto dice cada columna ella sola: el área bajo la curva ROC si hay clases (0,5 es
   nada) o la correlación por rangos si el objetivo es numérico. **A la derecha**, cómo se reparte en cada
   clase la que pulses.

   **Cómo se evita que la clase se cuele.** Una fila nunca es una de sus vecinas. Con filas idénticas eso no
   basta: cada una se quitaría a sí misma del mismo grupo, y lo que falta diría su clase. Por eso las filas
   idénticas se reparten en dos mitades con las mismas clases, y cada mitad se mide con la otra. Las filas
   nuevas se miden contra las de entrenamiento.

   .. warning::

      **No pruebes un modelo con la salida Data.** Sus columnas se han calculado con las clases de todas las filas, también las del examen. Conecta **Preprocessor** al modelo y pruébalo con los datos originales.

   **Qué esperar.** AUC, medido en 15 conjuntos con validación cruzada de 10 repetida 3 veces, con todo
   calculado dentro del entrenamiento:

   ==================== ====== =================
   Modelo               Solo   Con las columnas
   ==================== ====== =================
   Árbol                0,832  0,829 (6–8)
   Regresión logística  0,909  0,916 (8–6)
   Bosque               0,902  0,900 (8–6)
   Naive Bayes          0,907  0,914 (8–5)
   kNN                  0,846  0,849 (9–4) ✓
   ==================== ====== =================

   Entre paréntesis, en cuántos de los 15 conjuntos va mejor y peor que el modelo solo. ✓ y ✗: es difícil que
   la diferencia sea suerte (prueba de Wilcoxon, p < 0,05); hay muchas comparaciones, así que alguna aún podría
   serlo. Las probabilidades de la regresión logística sí mejoran (Brier 0,170 → 0,153, mejor en 10 de 15). A
   un árbol solo le dan más :ref:`enhanced learner` o :ref:`subproblem learner`.
