.. _xnn:

XNN
===

.. container:: lang-en

   **Nearest neighbors that vote with their label and with what their own neighborhood says.**

   .. image:: ../images/xnn_en.png
      :alt: XNN: error for each number of neighbors, with ordinary kNN in the same chart

   **Inputs**: **Data**, with a categorical or numeric target, and **Preprocessor**, optional, for example the
   one of :ref:`row reliability`.

   **Outputs**: **Learner**, for Test and Score or Stacking, which is available without data too, and
   **Model**, for Predictions or Save Model.

   **Each neighbor votes with**

   - **Its label**: ordinary kNN. With 3 neighbors it can only give four probabilities: 0, 1/3, 2/3 and 1.
   - **Its label and its neighborhood**: a neighbor in the middle of its class gives it its whole vote; one on
     the border shares it among the classes around it. **Weight of the label** is the part it keeps for its
     own class and **Its neighborhood: rows**, how many of its neighbors are asked. With a numeric target it
     votes with a mix of its value and the mean of its neighbors.
   - **Its label and how near each class is**: the share of each class comes from the distance to its nearest
     row, as in the original article [XNNa]_.

   **Number of neighbors (k)**: **always the same**; **the best for all rows**, trying from 1 to the limit; or
   **one for each row**, the one that worked best for the training rows around it. To try each k, every row is
   predicted without it (leave-one-out), and also without its trace in the labels of its neighbors.

   **The chart** shows the error for each k with the training rows, that of ordinary kNN with the same
   neighbors and, dashed, that of always giving the same answer. **Compare by** chooses between the quality of
   the probabilities (Brier: 0 is perfect) and the accuracy; it is also what k is chosen by. If k was chosen,
   the comparison is with the best k of ordinary kNN.

   **What to expect.** Compared with ordinary kNN in 15 data sets, with 10-fold cross-validation repeated 3
   times (p: Wilcoxon test):

   ==== ============== ============== ============== ============== ================
   k    Accuracy kNN   Accuracy XNN   AUC kNN        AUC XNN        XNN has more AUC
   ==== ============== ============== ============== ============== ================
   3    87.7 %         87.7 %         0.877          0.892          13 of 15 (p=0.001)
   5    87.8 %         87.3 %         0.889          0.894          12 of 15 (p=0.009)
   10   87.7 %         86.7 %         0.893          0.898          7 of 15 (p=0.43)
   20   86.2 %         84.8 %         0.893          0.897          5 of 15 (p=0.47)
   ==== ============== ============== ============== ============== ================

   That is: **with few neighbors its probabilities order the rows better; it does not get more rows right, and
   with many neighbors it gets fewer.** Letting it choose k does not change this (87.8 % against 88.2 % of
   ordinary kNN), nor did one k per row improve on one for all. The third option gives the best AUC with few
   neighbors (0.904 with k = 3) but worse probabilities: they are too cautious. Use Test and Score to see what
   happens with your data.

   Distances, scales and gaps are learned from the training rows and applied to the new ones in the same way.
   The new data may have their columns in another order; those that are missing count as gaps. A table of
   20,000 rows and 30 variables is trained in about a second. The distance options are explained in
   :ref:`class space`.

   .. [XNNa] Asencio, G., Riquelme, J. C., Aguilar-Ruiz, J. S. and Ferrer, F. J. (2003). Extendiendo la
      semántica de los datos en aprendizaje supervisado.

.. container:: lang-es

   **Vecinos más próximos que votan con su etiqueta y con lo que dice su propio vecindario.**

   .. image:: ../images/xnn_es.png
      :alt: XNN: error con cada número de vecinos, con el kNN normal en el mismo gráfico

   **Entradas**: **Data**, con un objetivo de categorías o numérico, y **Preprocessor**, opcional, por ejemplo
   el de :ref:`row reliability`.

   **Salidas**: **Learner**, para Test and Score o Stacking, que está disponible también sin datos, y
   **Model**, para Predictions o Save Model.

   **Cada vecino vota con**

   - **Su etiqueta**: el kNN normal. Con 3 vecinos solo puede dar cuatro probabilidades: 0, 1/3, 2/3 y 1.
   - **Su etiqueta y su vecindario**: un vecino en el centro de su clase le da todo su voto; uno de la frontera
     lo reparte entre las clases que tiene alrededor. **Peso de la etiqueta** es la parte que guarda para su
     propia clase y **Su vecindario: filas**, a cuántos vecinos suyos se pregunta. Con un objetivo numérico
     vota con una mezcla de su valor y la media de sus vecinos.
   - **Su etiqueta y lo cerca que está cada clase**: la parte de cada clase sale de la distancia a su fila más
     próxima, como en el artículo original [XNNb]_.

   **Número de vecinos (k)**: **siempre el mismo**; **el mejor para todas las filas**, probando desde 1 hasta el
   límite; o **uno para cada fila**, el que mejor ha ido a las filas de entrenamiento de su alrededor. Para
   probar cada k se predice cada fila sin ella (dejando una fuera), y también sin su rastro en las etiquetas
   de sus vecinos.

   **El gráfico** enseña el error con cada k en las filas de entrenamiento, el del kNN normal con los mismos
   vecinos y, discontinuo, el de dar siempre la misma respuesta. **Comparar por** elige entre la calidad de las
   probabilidades (Brier: 0 es perfecto) y el acierto; es también con lo que se elige k. Si k se ha elegido, se
   compara con el mejor k del kNN normal.

   **Qué esperar.** Comparado con el kNN normal en 15 conjuntos de datos, con validación cruzada de 10 repetida
   3 veces (p: prueba de Wilcoxon):

   ==== ============== ============== ============== ============== ================
   k    Acierto kNN    Acierto XNN    AUC kNN        AUC XNN        XNN tiene más AUC
   ==== ============== ============== ============== ============== ================
   3    87,7 %         87,7 %         0,877          0,892          13 de 15 (p=0,001)
   5    87,8 %         87,3 %         0,889          0,894          12 de 15 (p=0,009)
   10   87,7 %         86,7 %         0,893          0,898          7 de 15 (p=0,43)
   20   86,2 %         84,8 %         0,893          0,897          5 de 15 (p=0,47)
   ==== ============== ============== ============== ============== ================

   Es decir: **con pocos vecinos, sus probabilidades ordenan mejor las filas; no acierta más, y con muchos
   vecinos acierta menos.** Dejarle elegir k no cambia esto (87,8 % frente al 88,2 % del kNN normal), y un k por
   fila tampoco mejoró a uno para todas. La tercera opción da el mejor AUC con pocos vecinos (0,904 con k = 3)
   pero peores probabilidades: se queda corta de seguridad. Usa Test and Score para ver qué pasa con tus datos.

   La distancia, las escalas y los huecos se aprenden de las filas de entrenamiento y se aplican igual a las
   nuevas. Los datos nuevos pueden traer las columnas en otro orden; las que falten cuentan como huecos. Una
   tabla de 20.000 filas y 30 variables se entrena en un segundo, más o menos. Las opciones de la distancia se
   explican en :ref:`class space`.

   .. [XNNb] Asencio, G., Riquelme, J. C., Aguilar-Ruiz, J. S. y Ferrer, F. J. (2003). Extendiendo la
      semántica de los datos en aprendizaje supervisado.
