.. _row reliability:

Row Reliability
===============

.. container:: lang-en

   **Which rows can be trusted according to their neighbors, and which deserve a second look.** It sets
   nothing aside on its own: you decide.

   .. image:: ../images/rowreliability_en.png
      :alt: Row Reliability: types of rows in each class and a table of labels that look wrong

   **Input**: **Data**, with a categorical target.

   **Outputs**: **Reliable Data**, the rows that stay; **Doubtful Data**, those set aside; and
   **Preprocessor**, which applies the same rules to the training rows of a model. The two tables carry in
   their metas the type, the difficulty, the lead of the other class and the class its neighbors suggest.

   **The bars** show how many rows of each class are safe, borderline, rare or outlying [NSa]_ (the limits are
   in :ref:`class space`). The thin bar below is what would come out with the classes shuffled: if they are
   alike, the neighbors say nothing about the class. On the right, how many rows of each class are set aside:
   check that a small class is not the one that pays.

   **The table** shows the rows to review, the most suspicious first. **Lead** is the advantage of the best of
   the other classes over its own among its neighbors: 100 % if they are all of that other class. **Difficulty**
   is the share of neighbors of other classes [SMG]_. Tick a row to set it aside, or untick it to keep it, or
   choose several and press the button. What you mark by hand is saved with the workflow.

   **Set aside** has four rules, all off to begin with. A rule never leaves a class without rows: if it would,
   it does not touch that class, and the widget says so.

   **How much to trust it.** With a lead of 60 % and 10 neighbors, in our tests with data in which we had
   changed 5 % of the labels it found 72 % of the changed ones, and 57 % of those it pointed at were changed.
   With nothing changed it points at 4.5 % of the rows: they are rare cases, not mistakes. Look at them
   before deciding.

   **Is cleaning worth it?** It depends on whether there are mistakes. Accuracy in 14 data sets, cleaning only
   the training rows (**Labels that look wrong**, 60 %):

   ======================== ============ ============ ============ ============
   Labels changed           kNN          Tree         Forest       Logistic
   ======================== ============ ============ ============ ============
   None                     83.0 → 83.1  84.9 → 86.6  89.6 → 89.5  87.5 → 87.4
   10 % of them             81.9 → 82.8  78.0 → 84.2  88.0 → 89.3  86.5 → 86.9
   20 % of them             78.3 → 80.4  71.0 → 78.9  84.0 → 86.3  84.2 → 85.8
   ======================== ============ ============ ============ ============

   With mistakes in the labels it helps, above all trees. Without them it hardly changes anything, except in
   trees. Setting aside everything but the safe rows made most models worse.

   .. warning::

      **Do not test a model with Reliable Data.** The difficult rows would be missing from the test, and any
      model looks better without them. Connect **Preprocessor** to the model and test with all the data: Orange
      only cleans the training rows. What you mark by hand does not go in the Preprocessor. The third example
      workflow shows the difference.

      In Orange, Logistic Regression
      and Naive Bayes stop preparing the data by themselves when they get a Preprocessor. The first then fails with
      categories or missing values, and the second, with numbers. Use Continuize and Impute first, or
      Discretize for Naive Bayes.

   .. [NSa] Napierala, K. and Stefanowski, J. (2016). Types of minority class examples and their influence on
      learning classifiers from imbalanced data. *Journal of Intelligent Information Systems* 46, 563-597.
   .. [SMG] Smith, M. R., Martinez, T. and Giraud-Carrier, C. (2014). An instance level analysis of data
      complexity. *Machine Learning* 95, 225-256.

.. container:: lang-es

   **Qué filas son de fiar según sus vecinos, y cuáles merecen otra mirada.** No aparta nada por su cuenta:
   decides tú.

   .. image:: ../images/rowreliability_es.png
      :alt: Row Reliability: tipos de filas de cada clase y una tabla de etiquetas que parecen erróneas

   **Entrada**: **Data**, con un objetivo de categorías.

   **Salidas**: **Reliable Data**, las filas que quedan; **Doubtful Data**, las apartadas; y **Preprocessor**,
   que aplica las mismas reglas a las filas de entrenamiento de un modelo. Las dos tablas llevan en las metas el
   tipo, la dificultad, la ventaja de la otra clase y la clase que sugieren sus vecinos.

   **Las barras** enseñan cuántas filas de cada clase son seguras, de frontera, raras o aisladas [NSb]_ (los
   límites están en :ref:`class space`). La barra fina de debajo es lo que saldría con las clases barajadas: si
   se parecen, los vecinos no dicen nada de la clase. A la derecha, cuántas filas de cada clase se apartan:
   comprueba que no lo pague una clase pequeña.

   **La tabla** enseña las filas por revisar, las más sospechosas primero. **Ventaja** es lo que saca, entre sus
   vecinos, la mejor de las otras clases a la suya: 100 % si todos son de esa otra. **Dificultad** es la parte de
   vecinos de otras clases [SMGb]_. Marca una fila para apartarla, desmárcala para quedártela, o elige varias y
   pulsa el botón. Lo que marcas a mano se guarda con el flujo de trabajo.

   **Apartar** tiene cuatro reglas, todas quitadas al empezar. Una regla nunca deja una clase sin filas: si fuera
   a hacerlo no toca esa clase, y el widget lo dice.

   **Cuánto fiarse.** Con una ventaja del 60 % y 10 vecinos, en nuestras pruebas con datos en los que habíamos
   cambiado el 5 % de las etiquetas encontró el 72 % de las cambiadas, y el 57 % de las que señaló lo estaban.
   Sin nada cambiado señala el 4,5 % de las filas: son casos raros, no errores. Míralas antes de
   decidir.

   **¿Merece la pena limpiar?** Depende de si hay errores. Acierto en 14 conjuntos de datos, limpiando solo las
   filas de entrenamiento (**Etiquetas que parecen erróneas**, 60 %):

   ======================== ============ ============ ============ ============
   Etiquetas cambiadas      kNN          Árbol        Bosque       Logística
   ======================== ============ ============ ============ ============
   Ninguna                  83,0 → 83,1  84,9 → 86,6  89,6 → 89,5  87,5 → 87,4
   El 10 %                  81,9 → 82,8  78,0 → 84,2  88,0 → 89,3  86,5 → 86,9
   El 20 %                  78,3 → 80,4  71,0 → 78,9  84,0 → 86,3  84,2 → 85,8
   ======================== ============ ============ ============ ============

   Con errores en las etiquetas ayuda, sobre todo a los árboles. Sin ellos apenas cambia nada, salvo en los
   árboles. Apartar todo menos las filas seguras empeoró la mayoría de los modelos.

   .. warning::

      **No pruebes un modelo con Reliable Data.** Al examen le faltarían las filas difíciles, y cualquier modelo
      parece mejor sin ellas. Conecta **Preprocessor** al modelo y prueba con todos los datos: Orange solo limpia
      las filas de entrenamiento. Lo marcado a mano no va en el Preprocessor. El tercer flujo de ejemplo enseña
      la diferencia.

      En Orange, Logistic
      Regression y Naive Bayes dejan de preparar los datos por su cuenta cuando reciben un Preprocessor. La primera
      falla entonces con categorías o huecos, y el segundo, con números. Usa antes Continuize e Impute, o
      Discretize para Naive Bayes.

   .. [NSb] Napierala, K. y Stefanowski, J. (2016). Types of minority class examples and their influence on
      learning classifiers from imbalanced data. *Journal of Intelligent Information Systems* 46, 563-597.
   .. [SMGb] Smith, M. R., Martinez, T. y Giraud-Carrier, C. (2014). An instance level analysis of data
      complexity. *Machine Learning* 95, 225-256.
