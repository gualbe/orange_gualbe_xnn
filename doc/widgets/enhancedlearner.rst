.. _enhanced learner:

Enhanced Learner
================

.. container:: lang-en

   **Any Learner, helped by the neighborhood of each row, and whether it is worth it.**

   .. image:: ../images/enhancedlearner_en.png
      :alt: Enhanced Learner: the model alone and the three ways of helping it

   **Inputs**: **Learner**, the model to help, and **Data**, optional: with them, the widget compares.

   **Outputs**: **Learner**, for Test and Score, which is available without data too, and **Model**.

   **How the neighbors help**

   - **It learns what its neighborhood says** (extended labels): instead of “this row is a 1”, the model learns
     “it is a 1 with 80 % and a 0 with 20 %”. **Weight of its own class** is how much its label counts; the
     rest is said by its neighbors. If the model can learn numbers, there is one regression for each class,
     made to add up to 1; if not, each row goes in once per class, with that weight.
   - **It sees what its neighborhood says**: the variables of :ref:`neighborhood features` are added to its
     own.
   - **Reliable rows count more**: rows surrounded by another class weigh down to a tenth. Only with classes.

   Everything is computed with the training rows, inside the training. Learners that take no weights get
   repeated rows, up to 4 times; the widget says so.

   **Does it help this model?** With data, the widget compares it with the model alone in the same
   cross-validation (10 parts, 5 from 3,000 rows; a sample from 4,000). It says that there is a difference only
   if it is greater than the noise between parts [NBa]_ and than 0.5 % of the measure. With few rows, a real
   improvement may go unnoticed. The dashed grey line is always giving the same answer. Click on a line to
   choose that way. The model is not compared again: if you choose the best of the three with the same data,
   expect a little less.

   **What to expect.** AUC, measured in 15 data sets with 10-fold cross-validation repeated 3 times, everything
   computed inside the training:

   ==================== ====== ================ ============== ===============
   Model                Alone  Extended labels  More columns   Weights
   ==================== ====== ================ ============== ===============
   Tree                 0.832  0.888 (15–0) ✓   0.829 (6–8)    0.822 (6–8)
   Logistic regression  0.909  0.909 (6–8)      0.916 (8–6)    0.908 (5–7)
   Random forest        0.902  0.913 (9–5)      0.900 (8–6)    0.900 (7–7)
   Naive Bayes          0.907  0.906 (4–10) ✗   0.914 (8–5)    0.900 (4–10) ✗
   kNN                  0.846  0.861 (14–0) ✓   0.849 (9–4) ✓  0.829 (1–12) ✗
   ==================== ====== ================ ============== ===============

   In parentheses, in how many of the 15 data sets it does better and worse than the model alone. ✓ and ✗: the
   difference is unlikely to be luck (Wilcoxon test, p < 0.05); there are many comparisons, so one or two may
   still be. In short: **extended labels help a single tree a lot, and kNN a little; weights do not help**, and
   logistic regression does not need its neighbors. Measure it with your data.

   .. [NBa] Nadeau, C. and Bengio, Y. (2003). Inference for the generalization error. *Machine Learning* 52, 239-281.

.. container:: lang-es

   **Un Learner cualquiera, ayudado por el vecindario de cada fila, y si merece la pena.**

   .. image:: ../images/enhancedlearner_es.png
      :alt: Enhanced Learner: el modelo solo y las tres formas de ayudarlo

   **Entradas**: **Learner**, el modelo al que se ayuda, y **Data**, opcional: con ella el widget compara.

   **Salidas**: **Learner**, para Test and Score, que está disponible también sin datos, y **Model**.

   **Cómo ayudan los vecinos**

   - **Aprende lo que dice el vecindario** (etiquetas extendidas): en vez de «esta fila es un 1», el modelo
     aprende «es un 1 al 80 % y un 0 al 20 %». **Peso de su propia clase** es lo que cuenta su etiqueta; el
     resto lo dicen sus vecinos. Si el modelo puede aprender números, hay una regresión por clase, ajustadas
     para que sumen 1; si no, cada fila entra una vez por clase, con ese peso.
   - **Ve lo que dice el vecindario**: a sus variables se añaden las de :ref:`neighborhood features`.
   - **Las filas fiables cuentan más**: las rodeadas de otra clase pesan hasta diez veces menos. Solo con
     clases.

   Todo se calcula con las filas de entrenamiento, dentro del entrenamiento. Los Learner que no admiten pesos
   reciben filas repetidas, hasta 4 veces; el widget lo avisa.

   **¿Ayuda a este modelo?** Con datos, el widget lo compara con el modelo solo en la misma validación cruzada
   (10 partes, 5 desde 3.000 filas; una muestra desde 4.000). Dice que hay diferencia solo si es mayor que el
   ruido entre partes [NBb]_ y que un 0,5 % de la medida. Con pocas filas, una mejora real puede no notarse. La
   línea gris a trazos es contestar siempre lo mismo. Pulsa un renglón para elegir esa forma. No se vuelve a
   comparar: si eliges la mejor de las tres con los mismos datos, espera un poco menos.

   **Qué esperar.** AUC, medido en 15 conjuntos con validación cruzada de 10 repetida 3 veces, con todo
   calculado dentro del entrenamiento:

   ==================== ====== ===================== ============== ===============
   Modelo               Solo   Etiquetas extendidas  Más columnas   Pesos
   ==================== ====== ===================== ============== ===============
   Árbol                0,832  0,888 (15–0) ✓        0,829 (6–8)    0,822 (6–8)
   Regresión logística  0,909  0,909 (6–8)           0,916 (8–6)    0,908 (5–7)
   Bosque               0,902  0,913 (9–5)           0,900 (8–6)    0,900 (7–7)
   Naive Bayes          0,907  0,906 (4–10) ✗        0,914 (8–5)    0,900 (4–10) ✗
   kNN                  0,846  0,861 (14–0) ✓        0,849 (9–4) ✓  0,829 (1–12) ✗
   ==================== ====== ===================== ============== ===============

   Entre paréntesis, en cuántos de los 15 conjuntos va mejor y peor que el modelo solo. ✓ y ✗: es difícil que
   la diferencia sea suerte (prueba de Wilcoxon, p < 0,05); hay muchas comparaciones, así que alguna aún podría
   serlo. En resumen: **las etiquetas extendidas ayudan mucho a un árbol solo, y algo al kNN; los pesos no
   ayudan**, y la regresión logística no necesita a sus vecinos. Mídelo con tus datos.

   .. [NBb] Nadeau, C. y Bengio, Y. (2003). Inference for the generalization error. *Machine Learning* 52, 239-281.
