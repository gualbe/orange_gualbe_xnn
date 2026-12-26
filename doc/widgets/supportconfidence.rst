.. _support & confidence:

Support & Confidence
====================

.. container:: lang-en

   **How often a model is right if it only answers when it is sure.** For any model tested in Orange that gives
   probabilities.

   .. image:: ../images/supportconfidence_en.png
      :alt: Support & Confidence: accuracy of three models for each part of the rows they answer

   **Input**: **Evaluation Results**, from Test and Score or Predictions.

   **Outputs**: **Accepted Data**, the rows it answers, and **Doubtful Data**, those it leaves for someone
   else. Both carry the answer, its confidence and whether it was right in the metas.

   **Support** is the part of the rows that it answers; **confidence**, the part of those that it gets right.
   It is table 2 of [XNNc]_ turned into a curve, for every threshold at once and with any model. Not answering
   when the best probability is low is an old idea [Chow]_.

   **Answer when**

   - **It is at least this sure**: the probability of its answer reaches the bar.
   - **The surest rows, about**: a part of them. Rows that are equally sure go together, so there may be
     somewhat more or fewer.
   - **It gets right at least**: the bar that leaves the most rows with that accuracy, counting only those with
     10 rows or more. It is chosen with these same rows: with new ones, expect a little less.

   You can also click on the curve. The shaded area is the 95 % margin [Wil]_: on the left, with few rows, it
   says little. The dashed grey line is the accuracy answering them all.

   **Is it worth it?** The curve should go down from left to right. If it is flat or goes up, the model does
   not know when it fails. The widget puts a figure on it: how many times it is surer when it is right than
   when it is wrong; 50 % would be chance.

   **Class by class** shows who pays: check that it does not leave a whole class unanswered.

   **What to expect.** Accuracy, measured in 15 data sets with 10-fold cross-validation repeated 3 times:

   ==================== ============= ================ ================
   Model                All the rows  The surest 80 %  The surest 50 %
   ==================== ============= ================ ================
   Tree                 85.3 %        87.4 %           86.0 %
   Logistic regression  88.2 %        92.0 %           94.3 %
   Random forest        89.1 %        92.7 %           94.9 %
   Naive Bayes          83.4 %        87.7 %           91.4 %
   kNN                  84.0 %        87.7 %           90.8 %
   ==================== ============= ================ ================

   A single tree is hardly surer when it is right: almost all its leaves are pure. With :ref:`enhanced learner`
   or :ref:`subproblem learner` its probabilities say more.

   .. [XNNc] Asencio, G., Riquelme, J. C., Aguilar-Ruiz, J. S. and Ferrer, F. J. (2003). Extendiendo la semántica de los datos en aprendizaje supervisado.

   .. [Chow] Chow, C. K. (1970). On optimum recognition error and reject tradeoff. *IEEE Transactions on Information Theory* 16, 41-46.

   .. [Wil] Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association* 22, 209-212.

.. container:: lang-es

   **Cuánto acierta un modelo si solo contesta cuando está seguro.** Para cualquier modelo probado en Orange
   que dé probabilidades.

   .. image:: ../images/supportconfidence_es.png
      :alt: Support & Confidence: acierto de tres modelos según la parte de las filas a las que contestan

   **Entrada**: **Evaluation Results**, de Test and Score o de Predictions.

   **Salidas**: **Accepted Data**, las filas a las que contesta, y **Doubtful Data**, las que deja para otro.
   Las dos llevan en las metas la respuesta, su seguridad y si acertó.

   **Soporte** es la parte de las filas a las que contesta; **confianza**, la parte de esas en que acierta. Es
   la tabla 2 de [XNNd]_ hecha curva, con todos los umbrales a la vez y con cualquier modelo. No contestar
   cuando la mejor probabilidad es baja es una idea antigua [Chowb]_.

   **Contestar cuando**

   - **Está al menos así de seguro**: la probabilidad de su respuesta llega al listón.
   - **Las más seguras, más o menos**: una parte de las filas. Las que están igual de seguras van juntas, así
     que pueden ser algunas más o menos.
   - **Acierta al menos**: el listón que deja más filas con ese acierto, contando solo los que tienen 10 filas
     o más. Se elige con estas mismas filas: con otras nuevas, espera un poco menos.

   También puedes pulsar en la curva. La zona sombreada es el margen del 95 % [Wilb]_: a la izquierda, con
   pocas filas, dice poco. La línea gris a trazos es el acierto contestando a todas.

   **¿Merece la pena?** La curva debería bajar de izquierda a derecha. Si es plana o sube, el modelo no sabe
   cuándo falla. El widget le pone cifra: cuántas veces está más seguro cuando acierta que cuando falla; el
   azar sería el 50 %.

   **Clase por clase** enseña quién lo paga: comprueba que no deje una clase entera sin contestar.

   **Qué esperar.** Acierto, medido en 15 conjuntos con validación cruzada de 10 repetida 3 veces:

   ==================== ================ =================== ===================
   Modelo               Todas las filas  El 80 % más seguro  El 50 % más seguro
   ==================== ================ =================== ===================
   Árbol                85,3 %           87,4 %              86,0 %
   Regresión logística  88,2 %           92,0 %              94,3 %
   Bosque               89,1 %           92,7 %              94,9 %
   Naive Bayes          83,4 %           87,7 %              91,4 %
   kNN                  84,0 %           87,7 %              90,8 %
   ==================== ================ =================== ===================

   Un árbol solo apenas está más seguro cuando acierta: casi todas sus hojas son puras. Con :ref:`enhanced
   learner` o :ref:`subproblem learner` sus probabilidades dicen más.

   .. [XNNd] Asencio, G., Riquelme, J. C., Aguilar-Ruiz, J. S. y Ferrer, F. J. (2003). Extendiendo la semántica de los datos en aprendizaje supervisado.

   .. [Chowb] Chow, C. K. (1970). On optimum recognition error and reject tradeoff. *IEEE Transactions on Information Theory* 16, 41-46.

   .. [Wilb] Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association* 22, 209-212.
