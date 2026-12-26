.. _subproblem learner:

Subproblem Learner
==================

.. container:: lang-en

   **A model for each group of rows, and a shared answer for those in between.** It tells whether that beats a
   single model.

   .. image:: ../images/subproblemlearner_en.png
      :alt: Subproblem Learner: the groups in a map, their table and the comparison with a single model

   **Inputs**: **Data**, with a categorical or numeric target, and **Learner**, optional.

   **Outputs**: **Learner** and **Model**; and **Data**, with the group of each row and how much it belongs to
   each one, in the metas.

   **Groups**

   - **Rows with similar values**: groups of the variables, with k-means.
   - **Rows with similar neighborhoods**: groups by what their neighbors say, such as those in the middle of a
     class or those on a border. The class of the row itself is never looked at.

   **Rows in between belong to several**: they train several models, with more weight in the nearest, and
   several models answer them [JJ]_. The share is that of fuzzy k-means [Bez]_. Without it, each row has a
   single model. A group with fewer than 10 rows uses the model of all of them; the widget says so.

   **The table** says what sets each group apart and how both models do in its rows, always predicted without
   them. **The map** highlights the group you click.

   **Does it help this model?** With data, the widget compares it with the model alone in the same
   cross-validation (10 parts, 5 from 3,000 rows; a sample from 4,000). It says that there is a difference only
   if it is greater than the noise between parts [NBe]_ and than 0.5 % of the measure. With few rows, a real
   improvement may go unnoticed. The dashed grey line is always giving the same answer.

   **What to expect.** AUC, measured in 15 data sets with 10-fold cross-validation repeated 3 times, everything
   computed inside the training:

   ==================== ====== =============== ================= ======================
   Model                Alone  By values       By neighborhoods  By values, not shared
   ==================== ====== =============== ================= ======================
   Tree                 0.832  0.867 (14–1) ✓  0.857 (13–2) ✓    0.843 (8–7)
   Logistic regression  0.909  0.916 (10–3) ✓  0.898 (6–8)       0.910 (5–9)
   Random forest        0.902  0.911 (14–0) ✓  0.901 (9–5)       0.898 (7–7)
   Naive Bayes          0.907  0.876 (6–8)     0.825 (2–13) ✗    0.839 (4–10) ✗
   kNN                  0.846  0.857 (10–4)    0.869 (9–5)       0.856 (4–10)
   ==================== ====== =============== ================= ======================

   In parentheses, in how many of the 15 data sets it does better and worse than the model alone. ✓ and ✗: the
   difference is unlikely to be luck (Wilcoxon test, p < 0.05); there are many comparisons, so one or two may
   still be. In short: **with groups by values, trees, forests and logistic regression improve; naive Bayes
   gets worse.** It is the help that improves a random forest most often. Sharing the rows in between matters:
   without it, there is no clear gain. The price is time: a model for each group, plus that of all the rows.

   With a numeric target, groups by values and three data sets (error as a part of the standard deviation; the
   third is invented):

   ================== ============ ============ ============
   Error              housing      diabetes     friedman
   ================== ============ ============ ============
   Tree               0.49 → 0.45  1.03 → 0.95  0.66 → 0.55
   Linear regression  0.53 → 0.44  0.72 → 0.70  0.54 → 0.54
   Random forest      0.39 → 0.37  0.79 → 0.77  0.48 → 0.45
   kNN                0.68 → 0.68  0.78 → 0.82  0.61 → 0.62
   ================== ============ ============ ============

   .. [JJ] Jacobs, R. A., Jordan, M. I., Nowlan, S. J. and Hinton, G. E. (1991). Adaptive mixtures of local experts. *Neural Computation* 3, 79-87.

   .. [Bez] Bezdek, J. C. (1981). *Pattern Recognition with Fuzzy Objective Function Algorithms*. Plenum Press.

   .. [NBe] Nadeau, C. and Bengio, Y. (2003). Inference for the generalization error. *Machine Learning* 52, 239-281.

.. container:: lang-es

   **Un modelo para cada grupo de filas, y una respuesta compartida para las de en medio.** Dice si eso gana a
   un solo modelo.

   .. image:: ../images/subproblemlearner_es.png
      :alt: Subproblem Learner: los grupos en un mapa, su tabla y la comparación con un solo modelo

   **Entradas**: **Data**, con un objetivo de categorías o numérico, y **Learner**, opcional.

   **Salidas**: **Learner** y **Model**; y **Data**, con el grupo de cada fila y cuánto pertenece a cada uno,
   en las metas.

   **Grupos**

   - **Filas con valores parecidos**: grupos de las variables, con k-medias.
   - **Filas con vecindarios parecidos**: grupos según lo que dicen sus vecinos, como las del centro de una
     clase o las de una frontera. Nunca se mira la clase de la propia fila.

   **Las de en medio son de varios**: entrenan a varios modelos, con más peso en el más cercano, y las
   contestan varios [JJb]_. El reparto es el de k-medias borroso [Bezb]_. Sin él, cada fila tiene un solo
   modelo. Un grupo con menos de 10 filas usa el modelo de todas; el widget lo dice.

   **La tabla** dice en qué se distingue cada grupo y cómo les va en sus filas a los dos modelos, siempre
   predichas sin ellas. **El mapa** destaca el grupo que pulses.

   **¿Ayuda a este modelo?** Con datos, el widget lo compara con el modelo solo en la misma validación cruzada
   (10 partes, 5 desde 3.000 filas; una muestra desde 4.000). Dice que hay diferencia solo si es mayor que el
   ruido entre partes [NBf]_ y que un 0,5 % de la medida. Con pocas filas, una mejora real puede no notarse. La
   línea gris a trazos es contestar siempre lo mismo.

   **Qué esperar.** AUC, medido en 15 conjuntos con validación cruzada de 10 repetida 3 veces, con todo
   calculado dentro del entrenamiento:

   ==================== ====== =============== ================ =========================
   Modelo               Solo   Por valores     Por vecindarios  Por valores, sin reparto
   ==================== ====== =============== ================ =========================
   Árbol                0,832  0,867 (14–1) ✓  0,857 (13–2) ✓   0,843 (8–7)
   Regresión logística  0,909  0,916 (10–3) ✓  0,898 (6–8)      0,910 (5–9)
   Bosque               0,902  0,911 (14–0) ✓  0,901 (9–5)      0,898 (7–7)
   Naive Bayes          0,907  0,876 (6–8)     0,825 (2–13) ✗   0,839 (4–10) ✗
   kNN                  0,846  0,857 (10–4)    0,869 (9–5)      0,856 (4–10)
   ==================== ====== =============== ================ =========================

   Entre paréntesis, en cuántos de los 15 conjuntos va mejor y peor que el modelo solo. ✓ y ✗: es difícil que
   la diferencia sea suerte (prueba de Wilcoxon, p < 0,05); hay muchas comparaciones, así que alguna aún podría
   serlo. En resumen: **con grupos por valores mejoran los árboles, los bosques y la regresión logística; naive
   Bayes empeora.** Es la ayuda que más veces mejora a un bosque. Repartir las filas de en medio importa: sin
   eso no hay una ganancia clara. El precio es el tiempo: un modelo por grupo, más el de todas las filas.

   Con un objetivo numérico, grupos por valores y tres conjuntos (error como parte de la desviación típica; el
   tercero es inventado):

   ================= ============ ============ ============
   Error             housing      diabetes     friedman
   ================= ============ ============ ============
   Árbol             0,49 → 0,45  1,03 → 0,95  0,66 → 0,55
   Regresión lineal  0,53 → 0,44  0,72 → 0,70  0,54 → 0,54
   Bosque            0,39 → 0,37  0,79 → 0,77  0,48 → 0,45
   kNN               0,68 → 0,68  0,78 → 0,82  0,61 → 0,62
   ================= ============ ============ ============

   .. [JJb] Jacobs, R. A., Jordan, M. I., Nowlan, S. J. y Hinton, G. E. (1991). Adaptive mixtures of local experts. *Neural Computation* 3, 79-87.

   .. [Bezb] Bezdek, J. C. (1981). *Pattern Recognition with Fuzzy Objective Function Algorithms*. Plenum Press.

   .. [NBf] Nadeau, C. y Bengio, Y. (2003). Inference for the generalization error. *Machine Learning* 52, 239-281.
