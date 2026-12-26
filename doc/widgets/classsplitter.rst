.. _class splitter:

Class Splitter
==============

.. container:: lang-en

   **Splits classes into zones, so that a model can learn each one apart.** The model always answers with the
   original classes.

   .. image:: ../images/classsplitter_en.png
      :alt: Class Splitter: a class split into three zones, their table and the comparison

   **Inputs**: **Data**, with a categorical target, and **Learner**, optional.

   **Outputs**: **Learner** and **Model**, which split, learn and put the pieces together again; and **Data**,
   with the zones as target.

   A class can be several groups in one. A simple model, which learns a single description of each class,
   cannot see it. Which classes to split:

   - **Where separate zones are seen**: only if the zones are clearly apart, more than in a single cloud of the
     same shape. Nothing may be split: the widget says so.
   - **The large ones, to match the smallest**: each class, in as many pieces as times it holds the smallest
     one.
   - **All of them, into as many**: the same number of zones in each.

   **Zones, at most** is the limit. No zone has fewer than 10 rows: a smaller one is joined to the nearest, so
   a class may end up with fewer zones than you ask for. The zones are found with k-means, always the same with
   the same **Seed**. When predicting, the probability of a class is the sum of those of its zones.

   **The map** shows the rows from where they differ the most, each class in its color and each zone in its
   shade and shape. Click on a zone, in the map or in the table, to highlight it. **What sets it apart**: the
   variables that are higher (↑) or lower (↓) in it than in the rest, or the value that abounds.

   **Does it help this model?** With data, the widget compares it with the model alone in the same
   cross-validation (10 parts, 5 from 3,000 rows; a sample from 4,000). It says that there is a difference only
   if it is greater than the noise between parts [NBc]_ and than 0.5 % of the measure. With few rows, a real
   improvement may go unnoticed. The dashed grey line is always giving the same answer.

   **What to expect.** Accuracy, measured in 15 data sets with 10-fold cross-validation repeated 3 times,
   everything computed inside the training:

   ==================== ======= ==================== ====================== ===============
   Model                Alone   Zones that are seen  To match the smallest  All into three
   ==================== ======= ==================== ====================== ===============
   Tree                 85.3 %  85.1 % (2–4)         84.7 % (1–7)           84.6 % (4–9)
   Logistic regression  88.2 %  87.9 % (1–5)         87.6 % (3–6)           86.2 % (5–9)
   Random forest        89.1 %  89.1 % (3–3)         88.8 % (5–5)           88.8 % (4–10)
   Naive Bayes          83.4 %  84.5 % (7–0) ✓       86.0 % (9–2) ✓         85.9 % (10–5)
   kNN                  84.0 %  84.0 % (0–0)         84.0 % (0–0)           84.0 % (0–0)
   ==================== ======= ==================== ====================== ===============

   In parentheses, in how many of the 15 data sets it does better and worse than the model alone. ✓ and ✗: the
   difference is unlikely to be luck (Wilcoxon test, p < 0.05); there are many comparisons, so one or two may
   still be. In short: **it helps naive Bayes, and hardly anything else.** Trees, forests and kNN already see
   the zones on their own, and splitting where there is nothing to split makes things worse.

   .. [NBc] Nadeau, C. and Bengio, Y. (2003). Inference for the generalization error. *Machine Learning* 52, 239-281.

.. container:: lang-es

   **Parte las clases en zonas, para que un modelo aprenda cada una por separado.** El modelo contesta siempre
   con las clases originales.

   .. image:: ../images/classsplitter_es.png
      :alt: Class Splitter: una clase partida en tres zonas, su tabla y la comparación

   **Entradas**: **Data**, con un objetivo de categorías, y **Learner**, opcional.

   **Salidas**: **Learner** y **Model**, que parten, aprenden y vuelven a juntar los trozos; y **Data**, con
   las zonas como objetivo.

   Una clase puede ser varios grupos en uno. Un modelo sencillo, que aprende una sola descripción de cada
   clase, no lo ve. Qué clases se parten:

   - **Donde se ven zonas separadas**: solo si las zonas están claramente aparte, más que en una sola nube con
     la misma forma. Puede que no se parta nada: el widget lo dice.
   - **Las grandes, para igualar a la menor**: cada clase, en tantos trozos como veces contiene a la menor.
   - **Todas, en las mismas zonas**: el mismo número de zonas en cada una.

   **Zonas, como mucho** es el límite. Ninguna zona tiene menos de 10 filas: la que se quede en menos se junta
   con la más cercana, así que una clase puede acabar en menos zonas de las que pides. Las zonas se buscan con
   k-medias, siempre las mismas con la misma **Semilla**. Al predecir, la probabilidad de una clase es la suma
   de las de sus zonas.

   **El mapa** enseña las filas desde donde más se diferencian, cada clase con su color y cada zona con su tono
   y su forma. Pulsa una zona, en el mapa o en la tabla, para destacarla. **En qué se distingue**: las
   variables que son más altas (↑) o más bajas (↓) en ella que en el resto, o el valor que abunda.

   **¿Ayuda a este modelo?** Con datos, el widget lo compara con el modelo solo en la misma validación cruzada
   (10 partes, 5 desde 3.000 filas; una muestra desde 4.000). Dice que hay diferencia solo si es mayor que el
   ruido entre partes [NBd]_ y que un 0,5 % de la medida. Con pocas filas, una mejora real puede no notarse. La
   línea gris a trazos es contestar siempre lo mismo.

   **Qué esperar.** Acierto, medido en 15 conjuntos con validación cruzada de 10 repetida 3 veces, con todo
   calculado dentro del entrenamiento:

   ==================== ======= ================= ======================== ==============
   Modelo               Solo    Zonas que se ven  Para igualar a la menor  Todas en tres
   ==================== ======= ================= ======================== ==============
   Árbol                85,3 %  85,1 % (2–4)      84,7 % (1–7)             84,6 % (4–9)
   Regresión logística  88,2 %  87,9 % (1–5)      87,6 % (3–6)             86,2 % (5–9)
   Bosque               89,1 %  89,1 % (3–3)      88,8 % (5–5)             88,8 % (4–10)
   Naive Bayes          83,4 %  84,5 % (7–0) ✓    86,0 % (9–2) ✓           85,9 % (10–5)
   kNN                  84,0 %  84,0 % (0–0)      84,0 % (0–0)             84,0 % (0–0)
   ==================== ======= ================= ======================== ==============

   Entre paréntesis, en cuántos de los 15 conjuntos va mejor y peor que el modelo solo. ✓ y ✗: es difícil que
   la diferencia sea suerte (prueba de Wilcoxon, p < 0,05); hay muchas comparaciones, así que alguna aún podría
   serlo. En resumen: **ayuda a naive Bayes, y a casi nadie más.** Los árboles, los bosques y el kNN ya ven las
   zonas ellos solos, y partir donde no hay nada que partir empeora las cosas.

   .. [NBd] Nadeau, C. y Bengio, Y. (2003). Inference for the generalization error. *Machine Learning* 52, 239-281.
