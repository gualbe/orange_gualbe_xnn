.. _neighborhood subset:

Neighborhood Subset
===================

.. container:: lang-en

   **The variables that are enough for the neighbors of a row to tell its class**, next to what would be found
   by chance.

   .. image:: ../images/neighborhoodsubset_en.png
      :alt: Neighborhood Subset: merit for each number of variables, with that of all of them and with shuffled classes

   **Input**: **Data**, with a categorical or numeric target.

   **Outputs**: **Data**, with the variables kept; **Ranking**, a table with all of them; and **Preprocessor**,
   which repeats the search with the training rows of a model.

   **The merit** of a set of variables goes up to 1: the neighbors of every row, looked for with those
   variables only, are all of its class. It is 1 minus half the Brier error of their votes, so being sure and
   wrong costs more than doubting. With a numeric target, it is the part of the variance that they explain.

   **The search** goes one by one: first the variable with the most merit, then the one that helps it the most,
   and so on [KJ]_. It stops when three in a row do not improve. **Those that are needed** is the smallest set
   that hardly loses anything against the best. **As many as I say** lets you choose, also by clicking on the
   curve or on a variable in the table.

   **The chart** compares three things: in red, the best set of each size; in blue, all the variables; in grey,
   the same search with the classes shuffled. With a few variables to choose from, some always seem to say
   something. That is why the search is repeated with the classes shuffled, from 3 to 30 times (more with fewer
   rows), and the widget says that **this could be chance** if the red curve does not clear what another
   shuffle would hardly ever reach. With random data it was wrong less than 1 time in 10, and with 60 rows it
   recognized one variable that did count (its mean 1.5 deviations apart) more than 9 times in 10.

   With more than 1,500 rows, the search uses a sample of that size. The cosine distance is not offered: it
   cannot be added up variable by variable.

   **What to expect.** It keeps 32 % of the variables on average. AUC, measured in 15 data sets with 10-fold
   cross-validation repeated 3 times, everything computed inside the training:

   ==================== ====== ==================
   Model                Alone  With those chosen
   ==================== ====== ==================
   Tree                 0.832  0.845 (10–4)
   Logistic regression  0.909  0.876 (2–13) ✗
   Random forest        0.902  0.892 (4–11)
   Naive Bayes          0.907  0.887 (4–11) ✗
   kNN                  0.846  0.864 (7–8)
   ==================== ====== ==================

   In parentheses, in how many of the 15 data sets it does better and worse than the model alone. ✓ and ✗: the
   difference is unlikely to be luck (Wilcoxon test, p < 0.05); there are many comparisons, so one or two may
   still be. In short: **it is for understanding and for measuring less, not for being right more often.** With
   a third of the variables, a tree and kNN do about the same, and logistic regression and naive Bayes lose
   something: they make use of variables that say little to the neighbors.

   .. warning::

      Choosing variables with all the rows and then testing a model is cheating: the test rows helped to
      choose. Connect **Preprocessor** to the model.

      In Orange, Logistic Regression
      and Naive Bayes stop preparing the data by themselves when they get a Preprocessor. The first then fails with
      categories or missing values, and the second, with numbers. Use Continuize and Impute first, or
      Discretize for Naive Bayes.

   .. [KJ] Kohavi, R. and John, G. H. (1997). Wrappers for feature subset selection. *Artificial Intelligence* 97, 273-324.

.. container:: lang-es

   **Las variables que bastan para que los vecinos de una fila digan su clase**, junto a lo que se encontraría
   por azar.

   .. image:: ../images/neighborhoodsubset_es.png
      :alt: Neighborhood Subset: mérito con cada número de variables, con el de todas y con las clases barajadas

   **Entrada**: **Data**, con un objetivo de categorías o numérico.

   **Salidas**: **Data**, con las variables que se quedan; **Ranking**, una tabla con todas; y
   **Preprocessor**, que repite la búsqueda con las filas de entrenamiento de un modelo.

   **El mérito** de un grupo de variables llega como mucho a 1: los vecinos de cada fila, buscados solo con
   esas variables, son todos de su clase. Es 1 menos la mitad del error de Brier de sus votos, así que estar
   seguro y fallar cuesta más que dudar. Con un objetivo numérico es la parte de la varianza que explican.

   **La búsqueda** va de una en una: primero la variable con más mérito, luego la que más la ayuda, y así
   [KJb]_. Para cuando tres seguidas no mejoran. **Las que hagan falta** es el grupo más pequeño que apenas
   pierde frente al mejor. **Las que yo diga** te deja elegir, también pulsando en la curva o en una variable
   de la tabla.

   **El gráfico** compara tres cosas: en rojo, el mejor grupo de cada tamaño; en azul, todas las variables; en
   gris, la misma búsqueda con las clases barajadas. Entre varias variables, alguna siempre parece decir algo.
   Por eso la búsqueda se repite con las clases barajadas, de 3 a 30 veces (más cuantas menos filas), y el
   widget dice que **esto podría ser azar** si la curva roja no pasa de lo que otra barajada casi nunca
   alcanzaría. Con datos al azar se equivocó menos de 1 vez de cada 10, y con 60 filas reconoció más de 9 veces
   de cada 10 una variable que sí contaba (con las medias a 1,5 desviaciones).

   Con más de 1.500 filas, la búsqueda usa una muestra de ese tamaño. La distancia del coseno no se ofrece: no
   se puede sumar variable a variable.

   **Qué esperar.** Se queda con el 32 % de las variables, de media. AUC, medido en 15 conjuntos con validación
   cruzada de 10 repetida 3 veces, con todo calculado dentro del entrenamiento:

   ==================== ====== =================
   Modelo               Solo   Con las elegidas
   ==================== ====== =================
   Árbol                0,832  0,845 (10–4)
   Regresión logística  0,909  0,876 (2–13) ✗
   Bosque               0,902  0,892 (4–11)
   Naive Bayes          0,907  0,887 (4–11) ✗
   kNN                  0,846  0,864 (7–8)
   ==================== ====== =================

   Entre paréntesis, en cuántos de los 15 conjuntos va mejor y peor que el modelo solo. ✓ y ✗: es difícil que
   la diferencia sea suerte (prueba de Wilcoxon, p < 0,05); hay muchas comparaciones, así que alguna aún podría
   serlo. En resumen: **sirve para entender y para medir menos cosas, no para acertar más.** Con un tercio de
   las variables, un árbol y el kNN hacen más o menos lo mismo, y la regresión logística y naive Bayes pierden
   algo: aprovechan variables que a los vecinos les dicen poco.

   .. warning::

      Elegir variables con todas las filas y después probar un modelo es hacer trampa: las filas del examen han
      ayudado a elegir. Conecta **Preprocessor** al modelo.

      En Orange, Logistic
      Regression y Naive Bayes dejan de preparar los datos por su cuenta cuando reciben un Preprocessor. La primera
      falla entonces con categorías o huecos, y el segundo, con números. Usa antes Continuize e Impute, o
      Discretize para Naive Bayes.

   .. [KJb] Kohavi, R. y John, G. H. (1997). Wrappers for feature subset selection. *Artificial Intelligence* 97, 273-324.
