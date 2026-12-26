.. _neighborhood explorer:

Neighborhood Explorer
=====================

.. container:: lang-en

   **One row and its neighbors: who they are, how they vote and what keeps them apart.**

   .. image:: ../images/neighborhoodexplorer_en.png
      :alt: Neighborhood Explorer: a row in the center, its neighbors around it and their tables

   **Inputs**: **Data**, where the neighbors are looked for, and **New Data**, optional, the rows to look at.
   If they come from Data (for example, from the **Selected Data** of :ref:`class space`) they are recognized,
   and none is its own neighbor. The target may be categorical, numeric or missing.

   **Outputs**: **Neighbors**, with their rank, distance and vote in the metas, and **Selected Row**.

   **The drawing.** The row is the star in the center. The distance from it to each neighbor is the real one;
   the angle only puts together those that are alike. The dashed circle is the distance of the last neighbor,
   and the thickness of each line, its vote. If a class has no neighbors inside, its nearest row is shown
   hollow, as long as it is not more than two and a half times as far.

   **The tables**

   - **Its neighbors**: from the nearest to the farthest. If the last ones are tied, all of them come out
     and share the vote, so that the result does not depend on the order of the table.
   - **The nearest row of each class**: how far one would have to go to find each of them. If the first one is
     of another class, the row is on the border or its label deserves a look.
   - **What separates it from…**: click on a row of the drawing or of the tables and see both side by side,
     and which part of their distance each variable gives. It starts with the nearest row of another class.

   **In short** says what the neighbors vote and how far the neighborhood reaches compared with that of the
   other rows. If it is farther than 95 %, it is an isolated row and its neighbors say little about it. This
   is useful without a target too.

   Move between rows with the arrows or type a number. The distance options are explained in
   :ref:`class space`.

.. container:: lang-es

   **Una fila y sus vecinos: quiénes son, qué votan y qué los separa.**

   .. image:: ../images/neighborhoodexplorer_es.png
      :alt: Neighborhood Explorer: una fila en el centro, sus vecinos alrededor y sus tablas

   **Entradas**: **Data**, donde se buscan los vecinos, y **New Data**, opcional, las filas que se quieren
   mirar. Si vienen de Data (por ejemplo, de **Selected Data** de :ref:`class space`) se reconocen, y ninguna
   es vecina de sí misma. El objetivo puede ser de categorías, numérico o faltar.

   **Salidas**: **Neighbors**, con su orden, su distancia y su voto en las metas, y **Selected Row**.

   **El dibujo.** La fila es la estrella del centro. La distancia de ella a cada vecino es la real; el ángulo
   solo junta los que se parecen. El círculo discontinuo es la distancia del último vecino, y el grosor de
   cada línea, su voto. Si una clase no tiene vecinos dentro, su fila más cercana sale hueca, siempre que no
   esté más de dos veces y media más lejos.

   **Las tablas**

   - **Sus vecinos**: del más cercano al más lejano. Si los últimos empatan, salen todos y se reparten el
     voto, para que el resultado no dependa del orden de la tabla.
   - **La fila más cercana de cada clase**: lo lejos que habría que ir para encontrar cada una. Si la primera
     es de otra clase, la fila está en la frontera o su etiqueta merece una mirada.
   - **Qué la separa de…**: pulsa una fila del dibujo o de las tablas y verás las dos juntas, y qué parte de su
     distancia pone cada variable. Empieza con la más cercana de otra clase.

   **En pocas palabras** dice qué votan los vecinos y hasta dónde llega el vecindario comparado con el de las
   demás filas. Si llega más lejos que el 95 %, es una fila apartada y sus vecinos dicen poco de ella. Esto
   sirve también sin objetivo.

   Pasa de una fila a otra con las flechas o escribe un número. Las opciones de la distancia se explican en
   :ref:`class space`.
