# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Cuándo ayuda, cómo leer los resultados, errores, mensajes y apéndices (capítulos 6 a 9 y A a C)."""
from ejercicios_texto import PROGRAMA

MODELOS = (("Árbol", "arbol"), ("Regresión logística", "lr"), ("Bosque", "bosque"), ("Naive Bayes", "nb"), ("kNN", "knn"))


def ayudas(m):
    m.h1("6. Cuándo ayuda y cuándo no")
    m.p("Lo que hacen estos widgets con un modelo se ha medido con 15 conjuntos de datos, por validación cruzada de 10 "
        "partes y con todos los cálculos dentro del entrenamiento. Este es el resumen, sin adornos.")
    m.h2("6.1. ¿Qué uso?")
    m.tabla(["Quiero…", "Usa", "No esperes"], [
        ["Saber si mis clases se distinguen", "Class Space", "Que diga cuánto acertará un modelo."],
        ["Entender un caso concreto", "Neighborhood Explorer", "Mucho de una fila apartada."],
        ["Encontrar etiquetas equivocadas", "Row Reliability", "Una prueba: es una lista de sospechosas."],
        ["Mejorar **un árbol**", "Enhanced Learner (etiquetas extendidas) o Subproblem Learner", "Que acierte más: mejora "
         "sobre todo el orden y las dudas."],
        ["Mejorar **un bosque**", "Subproblem Learner", "Un cambio grande: gana casi siempre, pero poco."],
        ["Mejorar **naive Bayes**", "Class Splitter", "Que sirva también a otros modelos."],
        ["Mejorar **una regresión logística**", "Subproblem Learner, o Enhanced Learner con «Ve lo que dice el vecindario»", "Mucho: ya suele ir bien "
         "sola."],
        ["Un kNN con pocos vecinos", "XNN", "Más aciertos: mejora las probabilidades."],
        ["Medir menos variables", "Neighborhood Subset", "Acertar más con ellas."],
        ["Que el modelo pueda callar", "Support & Confidence", "Nada de un árbol solo: no sabe cuándo falla."]],
            [5.0, 5.6, 6.0], 9)
    m.h2("6.2. Las cifras")
    m.p("AUC media de cada modelo, solo y con cada ayuda. En **cuántos conjuntos** mejora está en el capítulo 4, widget a "
        "widget. Con ✓, las ayudas que difícilmente son suerte; con ✗, las que empeoran de la misma manera.", junto=True)
    marca = lambda k, f: "[[m_%s_%s]][[m_%s_%s_s]]" % (k, f, k, f)
    m.tabla(["Modelo", "Solo", "Etiquetas", "Columnas", "Pesos", "Grupos", "Menos variables"], [
        [n, "[[m_%s_solo]]" % k] + [marca(k, f) for f in ("etiquetas", "columnas", "pesos", "grupos", "pocas")]
        for n, k in MODELOS], [3.8, 1.8, 2.2, 2.1, 2.1, 2.1, 2.5], 9)
    m.lista("**El modelo de partida importa más que la ayuda.** Una regresión logística sola va mejor que un árbol con "
            "cualquiera de ellas.",
            "**Ninguna ayuda sirve a todos.** Lo que mejora a un árbol le sobra a un bosque.",
            "**Los pesos no ayudaron a nadie.** Están porque son una idea conocida y para que puedas comprobarlo.",
            "Son medias. Con tus datos puede pasar otra cosa, y por eso los widgets lo miden allí.")
    m.h2("6.3. Cuándo no usar vecinos")
    m.lista("**Con muchas variables que no dicen nada.** La distancia las suma todas, y las filas acaban igual de lejos unas "
            "de otras. Prueba antes con Neighborhood Subset.",
            "**Con muy pocas filas por clase.** Con 5 filas de una clase no se llena un vecindario de 10.",
            "**Con medidas repetidas del mismo sujeto**, salvo que se prueben sujetos enteros (apartado 4.8).",
            "**Con textos o imágenes sin más.** Conviértelos antes en números, por ejemplo con Orange3-Text o Image "
            "Embedding, y usa «Coseno».",
            "**Con series temporales al azar.** Una fila de mañana no puede ser vecina de una de hoy si lo que quieres es "
            "predecir.")


def lectura(m):
    m.h1("7. Cómo leer los resultados")
    m.h2("7.1. Las medidas")
    m.tabla(["Medida", "Qué pregunta contesta", "Sin saber nada", "Perfecto", "Ojo"], [
        ["**Acierto** (CA)", "¿Cuántas acierta?", "La parte de la clase más común", "100 %", "Con clases muy desiguales, no "
         "contestar nunca la rara parece un éxito."],
        ["**AUC**", "¿Pone por delante a los que sí?", "0,5", "1", "Solo mira el orden, no si las probabilidades son "
         "exageradas."],
        ["**Brier**", "¿Cuánto se apartan las probabilidades de lo que pasó?", "0,5 con dos clases iguales", "0", "Cuanto más "
         "bajo, mejor. Aquí se suman todas las clases."],
        ["**RMSE**", "Con números, ¿cuánto se equivoca?", "La desviación típica", "0", "Está en las unidades del "
         "objetivo. Un error muy grande pesa mucho."],
        ["**Mérito**", "¿Los vecinos son de su clase?", "Depende: mira las clases barajadas", "1", "Es para comparar "
         "variables, no para decir cuánto acertará un modelo."]], [2.4, 4.3, 3.2, 1.8, 4.9], 8.5)
    m.recuadro("consejo", "El acierto puede no moverse y el AUC mejorar mucho: es lo que pasa al ayudar a un árbol. Si vas a "
               "ordenar casos o a dejar los dudosos para otro, mira el AUC o el Brier. Si solo vas a contestar sí o no, "
               "mira el acierto.")
    m.h2("7.2. «¿Ayuda a este modelo?»")
    m.figura("e5_arbol", "La comparación de Enhanced Learner.", recorte=("versus_box", "measure_combo"), ancho=13)
    m.lista("**Cada línea** es una forma de entrenar. Los puntos pequeños son las partes en que se han repartido los datos; el "
            "grande, su media. A la derecha es mejor, o a la izquierda si la medida es un error.",
            "**La línea azul a trazos** es el modelo solo. **La gris**, contestar siempre lo mismo.",
            "**El margen** dice cuánto puede bailar la diferencia por cómo se han repartido las filas. Tiene en cuenta que las "
            "partes comparten filas de entrenamiento, algo que una prueba corriente olvida.")
    m.tabla(["Dice", "Quiere decir", "Qué hacer"], [
        ["«Sí, ayuda.»", "La diferencia es mayor que el margen, y que un 0,5 % de la medida.", "Confírmalo en Test and Score "
         "o, mejor, con datos nuevos."],
        ["«No hay una diferencia clara.»", "Puede ser suerte. **No quiere decir que sean iguales.**", "Quédate con el modelo "
         "solo, que es más sencillo, o consigue más filas."],
        ["«No, lo empeora.»", "Está peor, y no parece suerte.", "Quita la ayuda."],
        ["«Pero no mejora a contestar siempre lo mismo.»", "El modelo no ha aprendido nada útil.", "Mira Class Space: "
         "quizá las variables no distinguen las clases."]], [5.0, 6.0, 5.6], 9)
    m.recuadro("atencion", "Si pruebas tres formas y te quedas con la mejor, su cifra está un poco inflada: entre tres, "
               "alguna tiene suerte. Pasa igual al probar varias semillas, varias k o varios números de grupos.")
    m.h2("7.3. Las clases barajadas")
    m.p("Es la pregunta más útil del manual: **¿qué saldría si no hubiera nada que encontrar?** Se reparten las clases al azar "
        "entre las filas, se repite el cálculo y se compara.")
    m.tabla(["Widget", "Dónde está", "Mala señal"], [
        ["Class Space", "Debajo del mapa", "Las dos cifras se parecen"],
        ["Row Reliability", "La barra fina", "Igual de larga que la gruesa, color a color"],
        ["Neighborhood Subset", "Las curvas grises", "La roja está entre ellas"],
        ["Cualquier modelo", "Randomize antes de Test and Score", "Que el AUC salga lejos de 0,5: hay una fuga"]],
            [4.6, 5.6, 6.4], 9)
    m.recuadro("atencion", "**Randomize no lo baraja todo si no se lo pides.** Al ponerlo trae el 80 % de las filas: el resto "
               "conserva su clase, queda señal de verdad y el AUC pasa de 0,5 sin que haya ninguna fuga. Lleva «Shuffled "
               "rows» hasta *All* (100 %) antes de sacar conclusiones. Y una sola vez puede salir algo alta o baja por suerte: "
               "sin «Replicable shuffling», baraja de nuevo y mira varias.")
    m.h2("7.4. La curva de soporte y confianza")
    m.figura("e7_curva", "Tres modelos: el árbol, por grupos y la regresión logística.", recorte=("curve",), ancho=12.5,
             margen=(12, 52))
    m.lista("**Baja de izquierda a derecha**: el modelo sabe cuándo está seguro. Es lo que se busca.",
            "**Plana**: su seguridad no dice nada.",
            "**Sube**: contesta peor justo donde más seguro está. Le pasa al árbol.",
            "**La sombra se ensancha a la izquierda**: quedan pocas filas, y la cifra puede ser casualidad.")


def errores(m):
    m.h1("8. Errores habituales")
    m.p("Casi todos dan resultados *mejores* de lo que son. Por eso son difíciles de ver: nadie busca el fallo cuando todo va "
        "bien.")
    for titulo, mal, bien in (
        ("Probar con la tabla ya limpia", "Se quitan las filas difíciles y después se prueba el modelo. Al examen le faltan las "
         "preguntas difíciles (ejercicio 4).", "Conecta el *Preprocessor* de Row Reliability al modelo, y prueba con todos los "
         "datos."),
        ("Usar la salida Data para probar un modelo", "Las columnas nuevas, o las variables elegidas, se han calculado con las "
         "clases de todas las filas, también las del examen.", "Usa el *Preprocessor* de Neighborhood Features y de "
         "Neighborhood Subset."),
        ("Repartir a un mismo sujeto", "Si un paciente está en el entrenamiento y en la prueba, el modelo lo reconoce, no lo "
         "diagnostica.", "Una fila por sujeto, o «Cross validation by feature» en Test and Score, con una variable de categorías "
         "que diga de qué grupo de sujetos es cada fila."),
        ("No escalar", "Con «Nada, como vienen», una variable en euros manda sobre una en años.", "Deja «Desviación típica», "
         "salvo que todas las variables estén en las mismas unidades."),
        ("Dejar un identificador entre las variables", "Un número de cliente o de fila entra en la distancia como una "
         "variable más, y puede estropear todos los vecindarios.", "Pásalo a las metas con **Select Columns**."),
        ("Tomar por error lo que es raro", "Una fila rodeada de otra clase puede estar bien etiquetada. Si la quitas, "
         "quitas lo más interesante.", "Mírala en Neighborhood Explorer y vuelve a la fuente del dato."),
        ("Probar muchas opciones y contar la mejor", "Con veinte pruebas, alguna sale bien por suerte.", "Decide antes qué "
         "vas a probar, cuéntalas todas y confirma la elegida con datos que no hayas tocado."),
        ("Mirar solo el acierto", "Con un 95 % de una clase, contestar siempre esa acierta el 95 %.", "Mira también el "
         "AUC, y cómo le va a cada clase."),
        ("Ayudar a un mal modelo", "Se dedica una tarde a mejorar un árbol, y una regresión logística sola ya era mejor.",
         "Compara primero varios modelos sin ayuda."),
        ("Creer que «no hay diferencia clara» es «son iguales»", "Con pocas filas, una mejora de verdad puede no notarse.",
         "Di lo que sabes: que con estos datos no se puede asegurar.")):
        m.h2(titulo, indice=False)
        m.p(mal)
        m.p("**Qué hacer.** " + bien)


def mensajes(m):
    m.h1("9. Mensajes y problemas frecuentes")
    c, a = ["Mensaje", "Causa y solución"], [7.0, 9.6]
    m.h2("9.1. Al conectar los datos")
    m.tabla(c, [
        ["«Los datos necesitan una variable objetivo.»", "La tabla no tiene, o tiene más de una. Elígela en File o en Select "
         "Columns. Neighborhood Explorer es el único que no la necesita siempre."],
        ["«Hace falta un objetivo con categorías. Si es numérico, usa antes Discretize.»", "Class Splitter, Class Space y Row "
         "Reliability trabajan con clases."],
        ["«Ninguna variable distingue unas filas de otras: no hay con qué medir distancias.»", "Todas las variables son "
         "constantes o están vacías. Mira si se han quedado en las metas."],
        ["«Solo hay … filas: todas son vecinas.»", "Baja el número de vecinos: con todas, el vecindario es la tabla entera."],
        ["«Tienen muy pocas filas para llenar un vecindario de … y ninguna puede ser segura»", "Clases con menos filas que "
         "vecinos. Baja los vecinos, o recuérdalo al leer sus tipos."],
        ["«Se dejan fuera … filas sin clase.»", "No pueden enseñar nada. Se siguen prediciendo."]], a, 9)
    m.h2("9.2. Al ayudar a un modelo")
    m.tabla(c, [
        ["«Conecta un Learner, como Tree o Logistic Regression.»", "Falta la entrada *Learner*. Se conecta el modelo sin "
         "entrenar, no su *Model*."],
        ["«Este Learner no puede con estos datos»", "Por ejemplo, Linear Regression con un objetivo de categorías."],
        ["«Los pesos necesitan un objetivo de categorías. Elige otra forma de ayudar.»", "«Las filas fiables cuentan más» "
         "mira si los vecinos son de la misma clase. Con un número no la hay."],
        ["«Este Learner no admite pesos: se repiten filas, hasta … veces.»", "Es normal. Repetir una fila equivale a que pese "
         "más."],
        ["«Los modelos se comparan con una muestra de … filas.»", "Para no hacerte esperar. El modelo que sale sí usa "
         "todas."],
        ["«No se parte ninguna clase»", "Dentro de cada clase no hay zonas separadas. Es una respuesta, no un fallo."],
        ["«No todas llegan a … zonas»", "Una zona tendría menos de 10 filas y se junta con la más cercana."],
        ["«En … grupos se usa el modelo de todas las filas»", "Son grupos muy pequeños. Pide menos."]], a, 9)
    m.h2("9.3. Con columnas, variables y respuestas")
    m.tabla(c, [
        ["«Lo cerca que está cada clase solo se puede medir con un objetivo de categorías.»", "Con un objetivo numérico, marca "
         "otra opción en «Columnas nuevas»."],
        ["«Solo hay … filas, así que los vecinos se bajan a …»", "Con más de la mitad de la tabla como vecindario, que falte una "
         "fila delataría su clase."],
        ["«Puede ser azar»", "La búsqueda no encuentra más de lo que saldría barajando. Consigue más filas, o acepta que esas "
         "variables no dicen nada."],
        ["«Parecen ir mejor que todas, pero solo por elegir entre muchas ya sale una ventaja así.»", "Quédate con el grupo "
         "si quieres medir menos, no porque acierte más."],
        ["«Hay … filas: la búsqueda usa una muestra de …»", "Con más de 1.500 filas, para no tardar. La "
         "muestra es siempre la misma."],
        ["«Ninguna fila llega a eso: no contestaría a ninguna.»", "Ese acierto no se alcanza con ningún listón de 10 filas o "
         "más. Baja lo que pides."],
        ["«Los resultados vienen sin sus filas»", "Los resultados se han guardado sin datos. Conéctalos "
         "directamente desde Test and Score."]], a, 9)
    m.h2("9.4. Preguntas frecuentes")
    for q, r in (
        ("Logistic Regression o Naive Bayes fallan al darles un Preprocessor. ¿Por qué?", "Es cosa de Orange. Esos dos modelos "
         "preparan los datos por su cuenta, pero dejan de hacerlo en cuanto reciben un Preprocessor de fuera. Logistic "
         "Regression falla entonces con categorías o huecos: prepara antes la tabla con **Continuize** e **Impute**. Naive "
         "Bayes falla con números: usa antes **Discretize**. Para darles las columnas de Neighborhood Features, que son "
         "números, usa Enhanced Learner, que no tiene ese problema. A los árboles, los bosques, el kNN, las redes y las SVM "
         "no les pasa."),
        ("¿Por qué Enhanced Learner y Test and Score dan cifras distintas?", "Reparten las filas de otra manera, y el widget "
         "da la media de las partes. Fíjate en la diferencia entre los modelos, no en el tercer decimal."),
        ("¿Cuántos vecinos pongo?", "Empieza con 10. Con menos de 5, cada fila decide mucho; con muchos, se borran las "
         "clases pequeñas. Si el resultado cambia del todo al pasar de 10 a 15, no te fíes de ninguno."),
        ("¿Cuál es la mejor distancia?", "Para números, «Euclídea» con «Desviación típica». Con categorías o muchos huecos, «Mixta "
         "(Gower)». Con recuentos de palabras, «Coseno». Con valores extremos, escala por «Robusto (cuartiles)»."),
        ("¿Aguanta tablas grandes?", "Con 20.000 filas, los vecinos salen en un segundo, más o menos. Lo lento es "
         "comparar modelos, y se hace con una muestra. Con cientos de miles de filas, usa antes **Data Sampler**."),
        ("¿Envía mis datos a algún sitio?", "No. El add-on no usa la red.")):
        m.h3(q)
        m.p(r)


def apendices(m):
    m.h1("Apéndice A. Uso desde Python")
    m.p("El motor no necesita ventanas. Los Learner y los Preprocessor son de Orange: valen con `CrossValidation` y con todo lo "
        "demás.")
    m.codigo(PROGRAMA)
    m.p("Escribe esto:", junto=True)
    m.codigo("[[e11_salida]]")
    m.p("El árbol ayudado tiene un AUC mayor, pero por menos del margen: con este reparto de las filas, el resultado "
        "no es concluyente. El widget, con el árbol de Orange y sus ajustes, sí ve una diferencia clara. **Cuando un resultado "
        "cambia al cambiar un detalle, conviene decirlo.**")
    m.tabla(["Módulo", "Qué tiene"], [
        ["`core.profile`", "`Study`: los vecinos y el perfil de cada fila. Es la base de todo."],
        ["`core.xnn`", "`XNNLearner`: el modelo. `XNNLearner('plain')` es el kNN normal."],
        ["`core.reliability`", "`RemoveDoubtful`: limpia el entrenamiento."],
        ["`core.features`", "`AddNeighborhood`: las columnas nuevas."],
        ["`core.subset`", "`SelectNeighborhoodSubset`: las variables que bastan."],
        ["`core.enhance`, `core.split`, `core.subproblems`", "`EnhancedLearner`, `SplitLearner` y `SubproblemLearner`."],
        ["`core.compare`", "`compare`: la comparación, con su margen."],
        ["`core.support`", "La curva de soporte y confianza."]], [6.0, 10.6], 9)
    m.recuadro("nota", "El motor es del propio add-on y puede cambiar de una versión a otra. Si tu trabajo depende de él, anota "
               "la versión que usaste.")

    m.h1("Apéndice B. Glosario")
    m.tabla(["Término", "Significado"], [
        ["Aislada, rara, de frontera, segura", "Los cuatro tipos de fila, según cuántos de sus vecinos son de su clase."],
        ["AUC", "Cuántas veces un modelo da más probabilidad a uno que sí que a uno que no. 0,5 es el azar."],
        ["Brier", "Error cuadrático de unas probabilidades. Cuanto menor, mejor."],
        ["Clase", "La categoría que se quiere predecir. En Orange, el objetivo o *target*."],
        ["Clases barajadas", "Repartidas al azar entre las filas, para ver qué saldría si no hubiera nada que encontrar."],
        ["Confianza", "De las filas a las que un modelo contesta, cuántas acierta."],
        ["Distancia", "Cuánto se diferencian dos filas, sumando todas sus variables."],
        ["Escalar", "Poner las variables en la misma escala, para que ninguna mande por sus unidades."],
        ["Etiqueta extendida", "En vez de una sola clase, la parte que le toca a cada una según los vecinos."],
        ["Fuga", "Cuando la respuesta se cuela entre los datos con los que se predice."],
        ["Fila", "Cada caso de la tabla: un paciente, una flor, una casa."],
        ["k", "Cuántos vecinos se miran."],
        ["kNN", "*k-nearest neighbors*: contestar lo que digan los k vecinos más cercanos."],
        ["Learner y Model", "En Orange, un algoritmo sin entrenar y uno ya entrenado."],
        ["Margen", "Cuánto puede variar una diferencia por suerte."],
        ["Mérito", "Lo bien que los vecinos, buscados con unas variables, dicen la clase. Como mucho, 1."],
        ["Metas", "Columnas que acompañan a las filas sin que ningún modelo las use."],
        ["Perfil", "Qué parte de los vecinos de una fila es de cada clase."],
        ["Preprocessor", "Una preparación que el modelo aplica solo a lo que aprende, y repite al predecir."],
        ["Soporte", "La parte de las filas a las que un modelo contesta."],
        ["Validación cruzada", "Repartir las filas en partes y predecir cada una con un modelo entrenado con las demás."],
        ["Vecindario", "Las k filas más parecidas a una."],
        ["XNN", "*Extended nearest neighbors*: vecinos que votan también con lo que dicen los suyos."]], [4.8, 11.8], 9)

    m.h1("Apéndice C. Créditos, licencias y referencias")
    m.h2("Autoría y licencia", indice=False)
    m.p("orange_gualbe_xnn es obra de **Gualberto Asencio Cortés**. Es software libre con licencia GPL-3.0-or-later, con los "
        "términos adicionales que recoge el archivo `NOTICE`. Se distribuye sin ninguna garantía.")
    m.p("**Orange Data Mining** y sus iconos, que salen en las capturas, son del Laboratorio de Bioinformática de la "
        "Universidad de Liubliana. GPL-3.0 o posterior. https://orangedatamining.com")
    m.h2("Para saber más", indice=False)
    m.lista("Código, versiones e incidencias: https://github.com/gualbe/orange_gualbe_xnn",
            "Paquete: https://pypi.org/project/orange-gualbe-xnn/")
    m.h2("Referencias", indice=False)
    m.lista(*REFERENCIAS)


REFERENCIAS = (
    "Asencio, G., Riquelme, J. C., Aguilar-Ruiz, J. S. y Ferrer, F. J. (2003). Extendiendo la semántica de los datos en "
    "aprendizaje supervisado.",
    "Bezdek, J. C. (1981). *Pattern Recognition with Fuzzy Objective Function Algorithms*. Plenum Press.",
    "Breiman, L. (1996). Stacked regressions. *Machine Learning* 24, 49-64.",
    "Chow, C. K. (1970). On optimum recognition error and reject tradeoff. *IEEE Transactions on Information Theory* 16, "
    "41-46.",
    "Jacobs, R. A., Jordan, M. I., Nowlan, S. J. y Hinton, G. E. (1991). Adaptive mixtures of local experts. *Neural "
    "Computation* 3, 79-87.",
    "Kohavi, R. y John, G. H. (1997). Wrappers for feature subset selection. *Artificial Intelligence* 97, 273-324.",
    "Nadeau, C. y Bengio, Y. (2003). Inference for the generalization error. *Machine Learning* 52, 239-281.",
    "Napierala, K. y Stefanowski, J. (2016). Types of minority class examples and their influence on learning classifiers "
    "from imbalanced data. *Journal of Intelligent Information Systems* 46, 563-597.",
    "Smith, M. R., Martinez, T. y Giraud-Carrier, C. (2014). An instance level analysis of data complexity. *Machine "
    "Learning* 95, 225-256.",
    "Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American "
    "Statistical Association* 22, 209-212.",
    "Las demás, en la ayuda de cada widget (**F1**).")
