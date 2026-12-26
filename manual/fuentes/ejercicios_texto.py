# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Capítulo 5: los ejercicios. Las cifras, entre dobles corchetes, son las que calcula ejercicios.py."""
import os

from cifras import CIFRAS


def escribe(m):
    claras = {k: CIFRAS[k] for k in ("e5_etiquetas_auc_v", "e6_auc_v", "e10_auc_v")}
    assert set(claras.values()) == {"Sí, ayuda"}, claras
    dudas = {k: CIFRAS[k] for k in ("e5_etiquetas_ca_v", "e5_columnas_auc_v", "e5_pesos_auc_v", "e5_lr_auc_v", "e6_ca_v",
                                    "e6_casas_rmse_v", "e10_arbol_auc_v")}
    assert set(dudas.values()) == {"No hay una diferencia clara"}, dudas
    m.h1("5. Ejercicios paso a paso")
    m.p("Once ejercicios con datos que ya vienen con Orange. Los dos primeros enseñan a mirar un vecindario; del tercero al "
        "séptimo, a usarlo con un modelo sin engañarse; los últimos, a elegir variables, crear columnas, partir clases y "
        "hacerlo todo desde Python.")
    m.tabla(["N.º", "Ejercicio", "Aprenderás a…"], [
        ["1", "El mapa de los lirios", "Leer Class Space y compararlo con el azar"],
        ["2", "La flor número 71", "Entender por qué una fila es dudosa"],
        ["3", "XNN frente al kNN normal", "Ver cuándo gana, y cuándo no"],
        ["4", "Limpiar sin hacer trampa", "Revisar etiquetas y probar como es debido"],
        ["5", "Un árbol que escucha a sus vecinos", "Leer un veredicto, también cuando dice que no"],
        ["6", "Un modelo para cada grupo", "Encontrar grupos y ver si valen la pena"],
        ["7", "Saber callar a tiempo", "Contestar solo cuando el modelo está seguro"],
        ["8", "¿Cuántas variables hacen falta?", "Elegir variables y reconocer el azar"],
        ["9", "Columnas nuevas", "Dárselas a un modelo por la conexión correcta"],
        ["10", "Clases que son varias", "Partir clases, y saber cuándo no sirve"],
        ["11", "Lo mismo, desde Python", "Usar el motor en un programa"]], [1.1, 7.0, 8.5])
    m.h2("5.1. Los datos")
    m.p("No hay que descargar nada. Añade un widget **File**, marca *File* y elige el nombre en su lista:", junto=True)
    m.tabla(["Fichero", "Qué contiene", "Filas", "Ejercicios"], [
        ["`iris.tab`", "Medidas de tres especies de lirio", "150", "1 y 2"],
        ["`zoo.tab`", "Animales, con siete clases", "101", "1"],
        ["`heart_disease.tab`", "Pacientes: ¿tienen estrechada alguna arteria del corazón?", "303", "1 y del 3 al 11"],
        ["`housing.tab`", "Precio medio de la vivienda en barrios de Boston, en miles de dólares", "506", "6"],
        ["`titanic.tab`", "Pasajeros y tripulación: ¿sobrevivieron?", "2.201", "10"]], [4.2, 7.9, 1.6, 2.9], 9)
    m.recuadro("nota", "Las cifras deberían salirte iguales con Orange 3.40, que es la que usamos. Con otra versión pueden "
               "cambiar un poco. En heart_disease, la clase se llama *diameter narrowing*: 1 es que hay "
               "estrechamiento. **Son datos para aprender, no para diagnosticar a nadie.**")
    m.recuadro("atencion", [
        "**Test and Score** trae 5 partes. En todos los ejercicios, elige **10** en «Number of folds», debajo de «Cross "
        "validation».",
        "**Randomize** baraja el 80 % de las filas, y distintas cada vez. Lleva «Shuffled rows» hasta *All* (100 %) y marca "
        "«Replicable shuffling». Con menos queda señal de verdad.",
        "Si no los cambias, saldrán otras cifras."], titulo="Dos widgets de Orange que hay que ajustar")
    for f in (uno, dos, tres, cuatro, cinco, seis, siete, ocho, nueve, diez, once):
        f(m)


def uno(m):
    m.ficha(1, "El mapa de los lirios", "Inicial", "10 min", "iris, heart_disease y zoo")
    m.recuadro("objetivo", "Ver de un vistazo si unas clases se distinguen, cuáles se confunden, y no fiarse de un mapa "
               "bonito sin mirar su referencia.")
    m.figura("wf1", "Workflow del ejercicio 1.", 7, borde=False)
    m.pasos("Añade **File** y elige `iris.tab`.",
            "Conecta **Class Space** y ábrelo.",
            "Busca en qué lado del triángulo hay filas a medio camino.",
            "Señala alguna de esas filas y mira a quién van sus líneas.",
            "Cambia File a `heart_disease.tab` y, después, a `zoo.tab`.")
    m.figura("e1_mapa", "Las 150 flores, según las clases de sus 10 vecinas.", 13)
    m.recuadro("observa", [
        "**Setosa está sola** en su esquina: sus filas dan de media un [[e1_setosa]] a su propia clase.",
        "**Versicolor y virginica se mezclan**: [[e1_versi]] y [[e1_virgi]]. Casi todo lo dudoso está en el lado que las "
        "une.",
        "Hay [[e1_seguras]] filas seguras, [[e1_frontera]] de frontera y [[e1_raras]] raras: las filas [[e1_filas]]. "
        "Son virginicas que viven entre versicolores.",
        "De media, el [[e1_media]] de los vecinos es de la misma clase. **Con las clases barajadas sería el "
        "[[e1_azar]]**: el mapa dice algo de verdad."])
    m.p("Con dos clases, el triángulo pasa a ser una línea:", junto=True)
    m.figura("e1_dos", "heart_disease. Las filas de cada clase se apilan a un lado de la línea.", 12.5)
    m.p("Aquí el [[e1_heart_seguras]] de las filas son seguras y el [[e1_heart_frontera]], de frontera. La media es el "
        "[[e1_heart_media]], frente al [[e1_heart_azar]] de las clases barajadas: las variables dicen algo, pero mucho "
        "menos que en iris. Ningún modelo acertará siempre.")
    m.recuadro("reto", "En zoo, ¿qué clases no tienen ninguna fila segura? ¿Es porque se confunden con las demás?")
    m.recuadro("solucion", "Los anfibios, los reptiles y los insectos. En los dos primeros la media es muy baja, pero hay "
               "otra razón, y el aviso de abajo la dice: son 4, 5 y 8. Con un vecindario de 10, **no hay bastantes "
               "compañeros de clase para llenarlo**. Baja «Vecinos» a 3 y vuelve a mirar.")


def dos(m):
    m.ficha(2, "La flor número 71", "Inicial", "10 min", "iris")
    m.recuadro("objetivo", "Averiguar por qué una fila es dudosa: quién la rodea y qué variable la separa de la otra clase.")
    m.figura("wf2", "Workflow del ejercicio 2.", 11, borde=False)
    m.pasos("Con `iris.tab` en **File**, conecta **Neighborhood Explorer** y escribe 71 en «Fila».",
            "Lee «En pocas palabras» y la tabla «La fila más cercana de cada clase».",
            "Mira «Qué la separa de…»: la variable de arriba es la que más distancia pone.",
            "Para mirar varias, elígelas con el ratón en **Class Space** y conecta *Selected Data* con *New Data*.")
    m.figura("e2_fila", "La fila 71: una versicolor con una virginica al lado.", 14.5)
    m.recuadro("observa", [
        "Sus vecinos votan versicolor, su clase, con el [[e2_votos_versicolor]]; virginica se lleva el "
        "[[e2_votos_virginica]]. Es de frontera.",
        "**La más parecida es de la otra clase**: la fila [[e2_cerca]], virginica. La versicolor más cercana está "
        "[[e2_veces]] veces más lejos.",
        "Las separa casi solo [[e2_variable]]: el [[e2_parte]] de su distancia. Los pétalos, que son los que distinguen las "
        "especies, son iguales."])
    m.p("No parece un error de etiqueta, sino una flor en la frontera: ningún modelo que mire estas cuatro medidas la "
        "clasificará con seguridad.")
    m.recuadro("reto", "La fila 42 también tiene vecinos de otra clase. ¿Es el mismo caso?")
    m.recuadro("solucion", "No. Es una setosa con un pétalo normal y un sépalo muy raro, y está **apartada**: su vecindario "
               "llega más lejos que el del [[e2_apartada]] de las filas. Sus vecinos son los menos lejanos, no los parecidos. Lo que "
               "voten dice poco de ella.")


def tres(m):
    m.ficha(3, "XNN frente al kNN normal", "Inicial", "15 min", "heart_disease")
    m.recuadro("objetivo", "Comparar los dos modelos con los mismos vecinos, y ver cómo cambia todo con k.")
    m.figura("wf3", "Workflow del ejercicio 3.", 10, borde=False)
    m.pasos("Con `heart_disease.tab`, añade dos **XNN**. En los dos, «Siempre el mismo» y k = 3.",
            "En uno, elige «Su etiqueta (kNN normal)» y llámalo kNN normal.",
            "Añade **Constant**, que contesta siempre lo mismo, y lleva los tres *Learner* a **Test and Score**, con los "
            "datos. En Test and Score, elige 10 en «Number of folds».",
            "Apunta las cifras, pon k = 20 en los dos y vuelve a mirar.")
    m.tabla(["", "AUC, k = 3", "Acierto, k = 3", "AUC, k = 20", "Acierto, k = 20"], [
        ["**XNN**", "[[e3_auc]]", "[[e3_ca]]", "[[e3_auc20]]", "[[e3_ca20]]"],
        ["**kNN normal**", "[[e3_auc_knn]]", "[[e3_ca_knn]]", "[[e3_auc20_knn]]", "[[e3_ca20_knn]]"]],
            [3.8, 3.2, 3.2, 3.2, 3.2])
    m.recuadro("observa", [
        "**Con 3 vecinos, XNN ordena mejor las filas.** El kNN normal solo puede decir 0, 1/3, 2/3 o 1; XNN tiene muchas "
        "respuestas intermedias, porque pregunta también a los vecinos de sus vecinos.",
        "**Con 20 vecinos, la ventaja desaparece**, y acierta algo menos. Ya no hacía falta más información.",
        "Los dos superan a contestar siempre lo mismo, que acierta el [[e3_ca_nada]]."])
    m.figura("e3_curva", "La misma historia, para todos los k. La ventaja está a la izquierda.", 13)
    m.recuadro("reto", "En XNN, elige «El mejor para todas las filas». ¿Mejora al kNN normal con su mejor k?")
    m.recuadro("solucion", "No: el veredicto dice que son “más o menos igual de buenas”. Si te sobra tiempo para buscar k, el "
               "kNN normal llega al mismo sitio. XNN gana cuando k es pequeño, y con él importa menos elegirlo mal.")


def cuatro(m):
    m.ficha(4, "Limpiar sin hacer trampa", "Intermedio", "20 min", "heart_disease")
    m.recuadro("objetivo", "Encontrar filas que parecen mal etiquetadas y comprobar, sin engañarse, si quitarlas ayuda a un "
               "árbol.")
    m.figura("wf4", "Workflow del ejercicio 4.", 14, borde=False)
    m.pasos("Conecta `heart_disease.tab` con **Row Reliability** y marca «Etiquetas que parecen erróneas».",
            "Recorre la tabla. Las de arriba tienen a todos sus vecinos en contra.",
            "**La forma mala.** Lleva *Reliable Data* y un **Tree** a un Test and Score.",
            "**La forma buena.** Lleva la salida *Preprocessor* a otro **Tree**, llámalo Clean tree, y ponlo junto al "
            "primero en otro Test and Score, con los datos de File.",
            "En los dos Test and Score, elige 10 en «Number of folds».",
            "Compara el acierto del árbol en los dos sitios.")
    m.figura("e4_filas", "Las [[e4_apartadas]] filas que parecen mal etiquetadas.", 13)
    m.tabla(["Cómo se prueba", "Acierto del árbol", "Qué se ha medido"], [
        ["Con todas las filas, sin limpiar", "[[e4_solo]]", "Lo que acierta de verdad."],
        ["**Bien**: limpia solo el entrenamiento", "[[e4_limpio]]", "Lo que acierta de verdad el árbol limpio."],
        ["**Mal**: con la tabla ya limpia", "[[e4_trampa]]", "Lo que acierta un árbol cuando del examen se han quitado las "
         "preguntas difíciles."]], [6.0, 3.2, 7.4])
    m.recuadro("observa", [
        "La forma mala promete un [[e4_trampa]]. **Es el mismo árbol**: lo que ha cambiado es el examen.",
        "La buena da un [[e4_limpio]], frente al [[e4_solo]] de no limpiar. El AUC, de [[e4_solo_auc]] a "
        "[[e4_limpio_auc]]. Puede que ayude un poco, pero con 303 filas no se puede asegurar.",
        "Que una fila lleve la contraria a sus vecinos **no la hace un error**. Hay enfermos que no lo parecen."])
    m.recuadro("reto", "Marca también «Las aisladas», «Las raras» y «Las de frontera». ¿Qué acierto sale por la forma mala? ¿Y por la "
               "buena?")
    m.recuadro("solucion", "Quedan [[e4_reto_quedan]] filas. Por la forma mala, un magnífico [[e4_reto_trampa]]: solo quedan "
               "preguntas fáciles. Por la buena, [[e4_reto_limpio]], lo mismo que apartando solo las sospechosas. En "
               "los 14 conjuntos que medimos, quedarse solo con las seguras empeoró los cuatro modelos que probamos: ya no "
               "ven cómo es la frontera.")


def cinco(m):
    m.ficha(5, "Un árbol que escucha a sus vecinos", "Intermedio", "15 min", "heart_disease")
    m.recuadro("objetivo", "Ayudar a un modelo de tres formas distintas y saber leer la respuesta, sobre todo cuando es que "
               "no.")
    m.figura("wf5", "Workflow del ejercicio 5.", 9.5, borde=False)
    m.pasos("Conecta `heart_disease.tab` y un **Tree** a **Enhanced Learner**.",
            "Espera a la comparación. Pulsa cada línea y lee el veredicto.",
            "Cambia la medida de «AUC» a «Acierto» y vuelve a leerlo.",
            "Lleva el árbol y Enhanced Learner a **Test and Score**, con los datos, y elige 10 en «Number of folds».",
            "Cambia el árbol por **Logistic Regression**.")
    m.figura("e5_arbol", "Un árbol, solo y ayudado de tres formas.", 14)
    m.tabla(["Forma", "AUC solo", "AUC ayudado", "Diferencia", "Margen", "Veredicto"], [
        ["Etiquetas extendidas"] + ["[[e5_etiquetas_auc%s]]" % k for k in ("_solo", "", "_dif", "_margen", "_v")],
        ["Más columnas"] + ["[[e5_columnas_auc%s]]" % k for k in ("_solo", "", "_dif", "_margen", "_v")],
        ["Pesos"] + ["[[e5_pesos_auc%s]]" % k for k in ("_solo", "", "_dif", "_margen", "_v")]],
            [3.9, 2.1, 2.5, 2.3, 1.9, 3.9], 9)
    m.recuadro("observa", [
        "**Las etiquetas extendidas ayudan**: la diferencia es mayor que el margen.",
        "**Pero no acierta más.** El acierto no se mueve: [[e5_etiquetas_ca_solo]] solo y [[e5_etiquetas_ca]] ayudado. Lo que mejora es el "
        "orden: el árbol deja de decir 100 % a todo, y sus dudas empiezan a significar algo.",
        "Las otras dos formas salen incluso algo peor, sin una diferencia clara.",
        "En Test and Score pasa algo parecido: el AUC sube de [[e5_ts_solo]] a [[e5_ts]], y el acierto no, del [[e5_ts_solo_ca]] al "
        "[[e5_ts_ca]]. No son las mismas cifras porque las filas se reparten de otra manera."])
    m.p("Con la regresión logística la respuesta es otra: AUC de [[e5_lr_auc_solo]] sola y [[e5_lr_auc]] ayudada. No hay una "
        "diferencia clara, ni la necesita. **Sin ayuda ya es mejor que el árbol ayudado.** Conviene probar un modelo mejor "
        "antes de ayudar a uno peor.")
    m.recuadro("reto", "Pon «Peso de su propia clase» en 100 %. ¿Qué queda de la mejora?")
    m.recuadro("solucion", "Baja de [[e5_etiquetas_auc]] a [[e5_reto]]: la parte de los vecinos se pierde. Pero sigue por "
               "encima del [[e5_etiquetas_auc_solo]] del árbol solo. No es magia: con etiquetas extendidas, el widget "
               "entrena un árbol que aprende números, uno por clase, y se comporta de otra manera. Media mejora venía "
               "de ahí.")


def seis(m):
    m.ficha(6, "Un modelo para cada grupo", "Intermedio", "15 min", "heart_disease y housing")
    m.recuadro("objetivo", "Ver de qué grupos se compone una tabla, y si un modelo para cada uno gana a uno para todos.")
    m.figura("wf6", "Workflow del ejercicio 6.", 7, borde=False)
    m.pasos("Conecta `heart_disease.tab` y un **Tree** a **Subproblem Learner**.",
            "Pulsa cada grupo en la tabla y mira dónde está en el mapa.",
            "Lee en qué se distingue cada uno y qué clase abunda en él.",
            "Lee el veredicto, con AUC y con acierto.")
    m.figura("e6_grupos", "Tres grupos de pacientes, encontrados sin mirar el diagnóstico.", 14)
    m.tabla(["Grupo", "Pacientes", "En qué se distingue"], [
        [str(i), "[[e6_g%d_n]]" % i, "[[e6_g%d]]" % i] for i in (1, 2, 3)], [2.0, 2.6, 12.0])
    m.recuadro("observa", [
        "**Los grupos se entienden.** En el primero, los más jóvenes y con el pulso máximo más alto, el [[e6_g1_sanos]] está "
        "sano. En el tercero, el [[e6_g3_enfermos]] tiene estrechamiento.",
        "Y salen sin mirar la clase: solo de las variables.",
        "**Ayuda al árbol**: el AUC pasa de [[e6_auc_solo]] a [[e6_auc]]. El acierto no se mueve: [[e6_ca_solo]] con uno solo y [[e6_ca]] por grupos."])
    m.p("Con un número en vez de una clase funciona igual. En `housing.tab`, el error al predecir el precio pasa de "
        "[[e6_casas_rmse_solo]] a [[e6_casas_rmse]] mil dólares, pero el margen es de [[e6_casas_rmse_margen]]: **no hay "
        "una diferencia clara**.", junto=True)
    m.figura("e6_casas", "Precios de la vivienda. Hay mejora, pero menor que el ruido.", 13)
    m.recuadro("reto", "Quita «Las de en medio son de varios». ¿Qué pasa con el AUC?")
    m.recuadro("solucion", "Baja de [[e6_auc]] a [[e6_reto_auc]], y deja de haber una diferencia clara con un solo modelo. "
               "Sin reparto, las filas que están cerca de la frontera entre dos grupos cambian de respuesta de golpe.")


def siete(m):
    m.ficha(7, "Saber callar a tiempo", "Intermedio", "15 min", "heart_disease")
    m.recuadro("objetivo", "Elegir a cuántos casos contesta un modelo, y reconocer uno que no sabe cuándo falla.")
    m.figura("wf7", "Workflow del ejercicio 7.", 13, borde=False)
    m.pasos("Lleva a **Test and Score** un **Tree**, el Subproblem Learner del ejercicio 6, con el nombre By groups, y una "
            "**Logistic Regression**, con los datos. Elige 10 en «Number of folds».",
            "Conecta **Support & Confidence** a Test and Score.",
            "Con «Está al menos así de seguro» en 80 %, mira los tres modelos, uno a uno.",
            "Elige «Acierta al menos», 90 %.")
    m.figura("e7_curva", "Acierto de los tres modelos según a cuántas filas contestan.", 13.5)
    m.tabla(["Modelo", "Contestando a todas", "Contesta a…", "Y acierta", "Más seguro cuando acierta"], [
        [n] + ["[[e7_%s_%s]]" % (k, c) for c in ("todas", "contesta", "acierta", "orden")]
        for n, k in (("Árbol", "arbol"), ("Por grupos", "grupos"), ("Regresión logística", "lr"))],
            [3.8, 3.4, 2.8, 2.6, 4.0], 9)
    m.recuadro("observa", [
        "**El árbol no sabe cuándo falla.** Contesta a casi todo con la misma seguridad y acierta lo mismo que antes. Está "
        "más seguro al acertar que al fallar el [[e7_arbol_orden]] de las veces: peor que tirar una moneda.",
        "El árbol por grupos acierta casi igual contestando a todas, pero sus dudas sí valen: al callar en una de cada "
        "cinco, sube al [[e7_grupos_acierta]].",
        "La regresión logística es la mejor con cualquier listón: contestando a dos de cada tres, acierta el "
        "[[e7_lr_acierta]]."])
    m.p("Si pides un acierto del 90 %, la regresión logística contesta al [[e7_90_contesta]] de los pacientes, los que tienen "
        "una probabilidad del [[e7_90_desde]] o más. El árbol por grupos no llega a ese acierto con ningún listón, y el widget "
        "lo dice: «Ninguna fila llega a eso: no contestaría a ninguna».")
    m.recuadro("atencion", "El listón se ha elegido mirando estas mismas filas. Con pacientes nuevos, espera un poco menos.")
    m.recuadro("reto", "Con la regresión logística y el listón al 80 %, ¿a qué pacientes no contesta? Pista: mira qué dicen sus "
               "vecinos.")
    m.recuadro("solucion", "Deja sin contestar a [[e7_callan]]. El [[e7_callan_no_seguras]] no son filas seguras, según sus 10 "
               "vecinos; entre los que contesta, el [[e7_contesta_no_seguras]]. La regresión logística no sabe nada de "
               "vecinos, y aun así duda casi siempre en los mismos sitios: las fronteras son de los datos, no del modelo.")


def ocho(m):
    m.ficha(8, "¿Cuántas variables hacen falta?", "Intermedio", "20 min", "heart_disease")
    m.recuadro("objetivo", "Quedarse con las variables que bastan, y aprender que buscar entre muchas siempre encuentra "
               "algo.")
    m.figura("wf8", "Workflow del ejercicio 8.", 11, borde=False)
    m.pasos("Conecta `heart_disease.tab` a **Neighborhood Subset** y lee «En pocas palabras».",
            "Para probarlas, lleva *Preprocessor* a un **XNN** con «Su etiqueta (kNN normal)» y k = 10, y compáralo en Test "
            "and Score, con 10 en «Number of folds», con otro igual, sin él.",
            "Ahora, el experimento. Añade **Randomize** después de File, y conecta ahí otro Neighborhood Subset.",
            "En Randomize, marca *Classes* y nada más, lleva «Shuffled rows» hasta *All* (100 %) y marca «Replicable "
            "shuffling».")
    m.figura("e8_curva", "Con los datos de verdad. La curva roja está muy por encima de las grises.", 13.5)
    m.recuadro("observa", [
        "Se quedan **[[e8_n]] de las 13**: [[e8_cuales]].",
        "Su mérito es [[e8_merito]]; el de todas, [[e8_todas]]; el que se encuentra con las clases barajadas, [[e8_azar]] de "
        "media. Para fiarse hacía falta más de [[e8_hace_falta]].",
        "En Test and Score, el kNN tiene un AUC de [[e8_knn]] con todas y de [[e8_knn_n]] con las elegidas. **No acierta "
        "más: hace lo mismo con menos de la mitad.**"])
    m.p("Y con las clases barajadas, donde sabemos que no hay nada que encontrar:", junto=True)
    m.figura("e8_azar", "Con las clases barajadas. La curva roja se pierde entre las grises.", 13.5)
    m.p("La búsqueda también da un resultado, con un mérito de [[e8_b_merito]] que, visto solo, no parece malo. Pero no llega a "
        "los [[e8_b_hace_falta]] que hacen falta, y el widget avisa: «Puede ser azar».")
    m.recuadro("nota", "Con datos al azar, el widget se dejó engañar como mucho el [[m_azar_falsas]] de las veces en nuestras "
               "pruebas. Con 60 filas y 12 variables, reconoció una que sí contaba el [[m_azar_60]] de las veces.")
    m.recuadro("reto", "¿Qué está mal en llevar la salida *Data* de Neighborhood Subset a Test and Score?")
    m.recuadro("solucion", "Que las variables se han elegido con todas las filas, también las del examen. El modelo empieza "
               "con ventaja. Con el Preprocessor, la búsqueda se repite en cada parte solo con lo que toca aprender.")


def nueve(m):
    m.ficha(9, "Columnas nuevas", "Intermedio", "15 min", "heart_disease")
    m.recuadro("objetivo", "Añadir lo que dicen los vecinos como variables, dárselo a un modelo por la conexión correcta y no "
               "dejarse impresionar.")
    m.figura("wf9", "Workflow del ejercicio 9.", 12, borde=False)
    m.pasos("Conecta `heart_disease.tab` a **Neighborhood Features**.",
            "Ordena la tabla: ¿qué columna dice más ella sola?",
            "Lleva *Preprocessor* a un **Tree**, llámalo Tree, new columns, y compáralo con otro sin él en Test and "
            "Score, con los datos de File y 10 en «Number of folds».",
            "Repite con las clases barajadas: pon **Randomize** después de File. En Randomize, marca *Classes* y nada más, lleva «Shuffled rows» hasta *All* (100 %) y marca «Replicable "
            "shuffling».")
    m.figura("e9_columnas", "Las [[e9_nuevas]] columnas nuevas, en rojo, y las que ya había.", 13.5)
    m.tabla(["Datos", "AUC del árbol solo", "AUC con las columnas"], [
        ["Los de verdad", "[[e9_solo]]", "[[e9_con]]"],
        ["Con las clases barajadas", "[[e9_b_solo]]", "[[e9_b_con]]"]], [6.6, 5.0, 5.0])
    m.recuadro("observa", [
        "**Una columna nueva dice más ella sola que cualquiera de las de siempre.** Es normal: resume 13 variables.",
        "Y, aun así, el árbol mejora poco. Lo que dice ya se podía sacar de las otras.",
        "**Con las clases barajadas no sale nada**, ni con columnas ni sin ellas: todo se queda cerca de 0,5. Es la prueba de que, "
        "con estos datos, las columnas no chivan la respuesta. Hazla siempre que añadas columnas tuyas calculadas con la clase."])
    m.recuadro("atencion", "Si llevas la salida *Data* a Test and Score, sale [[e9_trampa]]. Aquí la cifra se parece a la buena, "
               "pero no te fíes: las columnas de cada fila de prueba se han calculado con las clases de todas las demás. Con "
               "otros datos la diferencia puede ser grande. Usa siempre el Preprocessor.")
    m.recuadro("reto", "¿Le ayudan más las columnas a una regresión logística? Usa **Enhanced Learner** con «Ve lo que dice el "
               "vecindario»: son las mismas columnas.")
    m.recuadro("solucion", "Aquí no: AUC de [[e9_lr]] sin ellas y de [[e9_lr_con]] con ellas. Ya era buena. Hace falta Enhanced "
               "Learner porque Logistic Regression no admite bien un Preprocessor si hay categorías o huecos "
               "(apartado 9.4).")


def diez(m):
    m.ficha(10, "Clases que son varias", "Avanzado", "15 min", "titanic y heart_disease")
    m.recuadro("objetivo", "Partir unas clases en zonas, ver a quién le sirve y a quién no.")
    m.figura("wf10", "Workflow del ejercicio 10.", 7, borde=False)
    m.pasos("Conecta `titanic.tab` y **Naive Bayes** a **Class Splitter**.",
            "Mira en qué se distingue cada zona de los que no se salvaron (*no*) y de los que sí (*yes*).",
            "Lee el veredicto.",
            "Cambia Naive Bayes por **Tree** y, después, el fichero por `heart_disease.tab`.")
    m.figura("e10_zonas", "Las dos clases del Titanic, partidas en [[e10_no]] y [[e10_si]] zonas.", 14)
    m.recuadro("observa", [
        "**No hay una sola manera de no salvarse.** Hay una zona de hombres de la tripulación, otra de tercera clase… Son "
        "historias distintas con la misma etiqueta.",
        "**A naive Bayes le ayuda**: el AUC pasa de [[e10_auc_solo]] a [[e10_auc]]. Supone que las variables no tienen que ver "
        "entre sí, y dentro de cada zona eso es menos falso. En acierto, no hay una diferencia clara.",
        "**Al árbol le da igual**: [[e10_arbol_auc_solo]] y [[e10_arbol_auc]]. Partir es justo lo que hace un árbol.",
        "Con heart_disease no se parte nada: «en ninguna se ven zonas separadas». Es una buena respuesta."])
    m.recuadro("reto", "Con heart_disease y Naive Bayes, elige «Todas, en las mismas zonas». ¿Merece la pena?")
    m.recuadro("solucion", "No: el AUC va de [[e10_reto_auc_solo]] a [[e10_reto_auc]], sin una diferencia clara. Ahora hay zonas "
               "porque se lo has mandado, pero en los datos no están separadas.")


def once(m):
    m.ficha(11, "Lo mismo, desde Python", "Avanzado", "10 min", "heart_disease")
    m.recuadro("objetivo", "Usar los mismos cálculos en un programa, sin abrir Orange.")
    m.pasos("Copia el programa del **apéndice A** en un fichero, por ejemplo `vecinos.py`.",
            "Ejecútalo con el Python de Orange. En macOS: "
            "`/Applications/Orange.app/Contents/MacOS/python vecinos.py`.",
            "Compara lo que escribe con lo que dice el apéndice.")
    m.recuadro("reto", "Cambia `\"labels\"` por `\"weights\"`. ¿Qué dice ahora la comparación?")
    m.recuadro("solucion", "AUC de [[e11_pesos]], con un margen de [[e11_pesos_margen]]: como en el ejercicio 5, los pesos no cambian nada claro.")


with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ejemplo_python.py"), encoding="utf-8") as _f:
    PROGRAMA = _f.read()
