.. _class space:

Class Space
===========

.. container:: lang-en

   **A map with a corner for each class, where every row sits where its neighborhood says.**

   .. image:: ../images/classspace_en.png
      :alt: Class Space with the iris data: a triangle with a class in each corner

   **Input**: **Data**, with a categorical target.

   **Outputs**: **Selected Data**, the rows chosen with the mouse, and **Data**, all of them with a column
   that says whether they are selected. Both carry the profile of each row in their metas: *XNN p(class)*,
   one per class; *XNN Row Type*; *XNN Margin*, the lead of its class over the best of the others, from −1 to
   1; *XNN Distance to Base*, how far it is from the corner of its class; and *XNN x* and *XNN y*, its place.

   **Each row sits according to**

   - **The classes of its neighbors**: the share of its *k* nearest rows that is of each class. If 6 of its
     10 neighbors are of A and 4 of B, it sits on the side between A and B, a bit closer to A. It does not
     look at the class of the row itself.
   - **Its own class and its neighbors**: a part of its label, which you choose, and the rest of its
     neighbors. All rows move towards their corner, so it looks tidier than it is: compare the figure below
     the map with that of the shuffled classes.
   - **How near each class is**: it looks for the nearest row of each class, at distance d, and gives each
     class a part proportional to 1/d. It is the idea of the original article [XNN]_: with two classes it
     is its same point, with the distances taken as proportions.

   **The nearer, the more it counts** weighs each neighbor by the inverse of its distance (with
   *Cosine*, 1 − cosine). Rows that are tied for the last place share it, so the result does not depend on the order
   of the table.

   **How to read it.** The color is the class of the row. The shape is its type [NS]_, by the share of its
   *k* neighbors that is of its class: safe (more than 70 %), borderline (more than 30 % and up to 70 %),
   rare (more than 10 % and up to 30 %) and outlier (up to 10 %). A red dot in the green corner is a row
   that lives among those of another class. Rows that fall on the same place are spread around it, and the
   area they take says how many there are. A square is a row without a class: its neighbors are looked for
   among those that have one.

   - **Two classes**: a line from one to the other. The rows of one pile up above it and those of the other
     below, so their number can be seen.
   - **Three**: a triangle. The dashed lines separate the zones where each class wins.
   - **Four or more**: they do not fit in a plane without losing something. **All of them, in a ring** puts
     each class in a corner, and next to each other those that mix more; the widget says how much of the
     differences between rows can be seen. To look at one closely, choose it in **More than three classes**:
     the triangle then has that class, its closest rival and all the others together, with exact shares.

   .. image:: ../images/classspace_two_en.png
      :alt: Class Space with two classes: the rows pile up on a line

   .. image:: ../images/classspace_many_en.png
      :alt: Class Space with seven classes in a ring

   **With the mouse.** Point at a row to see its profile and lines to its neighbors. Click or drag to select;
   Shift adds and Ctrl (Command on the Mac) adds or removes. The wheel zooms and a double click goes back.

   **The reference.** Below the map is the share that rows give on average to their own class, and what it
   would be with the classes shuffled. If both are alike, the variables do not tell the classes apart,
   however nice the map looks.

   **Distance.** *Euclidean* and *Manhattan* add up the differences between variables; *Cosine* compares
   directions; *Mixed (Gower)* is for tables with categories or gaps. **Scale by** puts all the variables on
   the same scale: without it, the one with the largest numbers rules. A gap is filled with the mean, or
   with the usual frequencies if it is a category; with Gower, it does not count. All of it is learned from
   the rows with a class.

   .. [XNN] Asencio, G., Riquelme, J. C., Aguilar-Ruiz, J. S. and Ferrer, F. J. (2003). Extendiendo la
      semántica de los datos en aprendizaje supervisado.
   .. [NS] Napierala, K. and Stefanowski, J. (2016). Types of minority class examples and their influence on
      learning classifiers from imbalanced data. *Journal of Intelligent Information Systems* 46, 563-597.

.. container:: lang-es

   **Un mapa con un vértice por clase, en el que cada fila está donde dice su vecindario.**

   .. image:: ../images/classspace_es.png
      :alt: Class Space con los datos iris: un triángulo con una clase en cada vértice

   **Entrada**: **Data**, con un objetivo de categorías.

   **Salidas**: **Selected Data**, las filas elegidas con el ratón, y **Data**, todas, con una columna que
   dice si están elegidas. Las dos llevan el perfil de cada fila en las metas: *XNN p(clase)*, una por clase;
   *XNN Row Type*, el tipo; *XNN Margin*, la ventaja de su clase sobre la mejor de las otras, de −1 a 1;
   *XNN Distance to Base*, lo lejos que está del vértice de su clase; y *XNN x* y *XNN y*, su sitio.

   **Cada fila se coloca según**

   - **Las clases de sus vecinos**: la parte de sus *k* filas más cercanas que es de cada clase. Si 6 de sus
     10 vecinos son de A y 4 de B, está en el lado entre A y B, algo más cerca de A. No mira la clase de la
     propia fila.
   - **Su clase y sus vecinos**: una parte de su etiqueta, que eliges tú, y el resto de sus vecinos. Todas se
     acercan a su vértice, así que parece más ordenado de lo que es: compara la cifra de debajo del mapa con
     la de las clases barajadas.
   - **Lo cerca que está cada clase**: busca la fila más próxima de cada clase, a distancia d, y da a cada
     clase una parte proporcional a 1/d. Es la idea del artículo original [XNNe]_: con dos clases es su mismo
     punto, con las distancias tomadas en proporción.

   **Cuanto más cerca, más cuenta** pesa cada vecino por el inverso de su distancia (con *Coseno*,
   1 − coseno). Las filas que empatan en el último sitio se lo reparten, así que el resultado no depende del orden de
   la tabla.

   **Cómo se lee.** El color es la clase de la fila. La forma es su tipo [NSe]_, según la parte de sus *k*
   vecinos que es de su clase: segura (más del 70 %), de frontera (más del 30 % y hasta el 70 %), rara (más
   del 10 % y hasta el 30 %) y aislada (hasta el 10 %). Un punto rojo en el vértice verde es una fila que vive
   entre las de otra clase. Las que caen en el mismo sitio se reparten a su alrededor, y lo que ocupan dice
   cuántas son. Un cuadrado es una fila sin clase: sus vecinos se buscan entre las que la tienen.

   - **Dos clases**: una línea de una a otra. Las filas de una se apilan por encima y las de la otra por
     debajo, para que se vea cuántas hay.
   - **Tres**: un triángulo. Las líneas discontinuas separan las zonas en las que gana cada clase.
   - **Cuatro o más**: no caben en un plano sin perder algo. **Todas, en corro** pone una clase en cada
     vértice, y juntas las que más se mezclan; el widget dice qué parte de las diferencias entre filas se ve.
     Para mirar una de cerca, elígela en **Más de tres clases**: el triángulo tiene entonces esa clase, su
     mayor rival y todas las demás juntas, con las partes exactas.

   .. image:: ../images/classspace_two_es.png
      :alt: Class Space con dos clases: las filas se apilan sobre una línea

   .. image:: ../images/classspace_many_es.png
      :alt: Class Space con siete clases en corro

   **Con el ratón.** Señala una fila para ver su perfil y líneas a sus vecinos. Haz clic o arrastra para
   elegir; Mayúsculas añade y Ctrl (Comando en el Mac) pone o quita. La rueda amplía y el doble clic vuelve.

   **La referencia.** Debajo del mapa está la parte que las filas dan de media a su propia clase, y la que
   darían con las clases barajadas. Si se parecen, las variables no distinguen las clases, por bonito que sea
   el mapa.

   **Distancia.** *Euclídea* y *Manhattan* suman las diferencias entre variables; *Coseno* compara
   direcciones; *Mixta (Gower)* es para tablas con categorías o huecos. **Escalar por** pone todas las
   variables en la misma escala: sin ello manda la que tenga los números más grandes. Un hueco se rellena con
   la media, o con las frecuencias habituales si es una categoría; con Gower, no cuenta. Todo se aprende de
   las filas con clase.

   .. [XNNe] Asencio, G., Riquelme, J. C., Aguilar-Ruiz, J. S. y Ferrer, F. J. (2003). Extendiendo la
      semántica de los datos en aprendizaje supervisado.
   .. [NSe] Napierala, K. y Stefanowski, J. (2016). Types of minority class examples and their influence on
      learning classifiers from imbalanced data. *Journal of Intelligent Information Systems* 46, 563-597.
