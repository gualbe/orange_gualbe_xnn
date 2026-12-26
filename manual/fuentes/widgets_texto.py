# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Los widgets, control a control (capítulo 4 del manual)."""

from cifras import CIFRAS

WIDGETS = (
    ("classspace", "Class Space", "**Dibuja** las clases en un mapa y pone cada fila donde dicen sus vecinos."),
    ("neighborhoodexplorer", "Neighborhood Explorer", "Mira **una fila**: quiénes son sus vecinos, qué votan y qué la "
     "separa de otra clase."),
    ("rowreliability", "Row Reliability", "Dice qué **filas son dudosas** y cuáles parecen mal etiquetadas. Decides tú."),
    ("xnn", "XNN", "Un **modelo** de vecinos que votan con su etiqueta y con lo que dice su propio vecindario."),
    ("enhancedlearner", "Enhanced Learner", "**Ayuda a cualquier modelo** con sus vecinos, y dice si sirve de algo."),
    ("subproblemlearner", "Subproblem Learner", "Un modelo para **cada grupo** de filas parecidas, y un reparto suave "
     "entre ellos."),
    ("classsplitter", "Class Splitter", "**Parte las clases** que son varios grupos en uno, y las junta al contestar."),
    ("neighborhoodfeatures", "Neighborhood Features", "Añade **columnas nuevas** con lo que dicen los vecinos."),
    ("neighborhoodsubset", "Neighborhood Subset", "Busca **las variables que bastan**, y avisa si pueden ser azar."),
    ("supportconfidence", "Support & Confidence", "Cuánto acierta un modelo si **solo contesta cuando está seguro**."))
CONEXIONES = ["Conexión", "Nombre", "Contenido"]
ANCHOS = [2.0, 4.4, 10.2]
IDIOMA = ("Idioma", "Español o inglés, para los diez widgets.")
PARAR = ("«Parar»", "Se enciende mientras calcula. Si lo pulsas, cambia cualquier opción para volver a calcular.")
NOMBRE = ("«Nombre en los otros widgets»", "Cómo se llamará en Test and Score. Si lo dejas vacío, lo pone el widget.")
DISTANCIA = ("«Distancia»", "Cómo se mide el parecido (apartado 4.1). Con «Desviación típica» acertarás casi siempre.")
MODELOS = ["Modelo", "Solo"]


def cuando(m, si, no):
    m.recuadro("consejo", si, titulo="Cuándo ayuda")
    m.recuadro("atencion", no, titulo="Cuándo no")


def widgets(m):
    assert CIFRAS["m_arbol_etiquetas_v"] == "15–0 ✓", "el apartado 4.5 dice que mejoró en los 15 conjuntos"
    m.h1("4. Los diez widgets, control a control")
    m.p("Cada apartado enseña el widget con sus controles numerados, dice para qué sirve cada uno y acaba con cuándo "
        "ayuda y cuándo no. Si prefieres aprender haciendo, ve a los ejercicios del capítulo 5 y vuelve aquí cuando lo "
        "necesites.")
    m.p("Las cifras de los recuadros son medias de 15 conjuntos de datos (14 en Row Reliability), siempre probando con "
        "filas que el modelo no había visto. El capítulo 6 las reúne.")
    for f in (mapa, explorador, fiabilidad, xnn, ayuda, grupos, trozos, columnas, variables, soporte):
        f(m)


def mapa(m):
    m.h2("4.1. Class Space")
    m.p("**¿Se distinguen bien mis clases?** Un mapa con un vértice por clase. Cada fila está donde dice su vecindario: "
        "en el vértice si todos sus vecinos son de esa clase, y entre dos si están divididos.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Data", "Una tabla con un objetivo de categorías."],
        ["Salida", "Selected Data", "Las filas elegidas con el ratón."],
        ["Salida", "Data", "Todas, con una columna que dice si están elegidas. Las dos salidas llevan el perfil, el tipo "
         "de fila y su sitio en el mapa, en las metas."]], ANCHOS, 9)
    m.figura("e1_mapa", "Class Space con los datos iris.", marcas=(
        "caja:Cada fila se coloca según", "k_row", "boton:Cuanto más cerca, más cuenta", "caja:Distancia", "caja:Filas",
        "stop_button", "map_view", "detail", "boton:Enviar", "_lang_combo"))
    m.leyenda(
        ("«Cada fila se coloca según»", "«Las clases de sus vecinos» no mira la clase de la propia fila: es la honrada. "
         "«Su clase y sus vecinos» acerca cada fila a su vértice, y parece más ordenado de lo que es. «Lo cerca que está "
         "cada clase» usa la distancia a la fila más próxima de cada una."),
        ("«Vecinos»", "Cuántas filas se miran alrededor de cada una. 10 es un buen comienzo."),
        ("«Cuanto más cerca, más cuenta»", "Cada vecino pesa según lo cerca que esté."),
        ("«Distancia»", "«Medida» dice cómo se suman las diferencias, y «Escalar por», cómo se igualan las variables. Con "
         "categorías o huecos, prueba «Mixta (Gower)»."),
        ("«Filas»", "Cuántas hay de cada tipo, con la forma que las dibuja. Una fila sin clase es un cuadrado."),
        PARAR,
        ("El mapa", "El color es la clase de la fila. Señala una para ver sus vecinos; haz clic o arrastra para elegir; "
         "Mayúsculas añade; la rueda amplía y el doble clic vuelve."),
        ("Debajo del mapa", "Lo que las filas dan de media a su propia clase y, al lado, **lo que saldría con las clases "
         "barajadas**. Si se parecen, el mapa no dice nada."),
        ("«Enviar»", "Con la casilla marcada, las salidas se envían solas."), IDIOMA)
    m.h3("Según cuántas clases haya")
    m.tabla(["Clases", "Dibujo", "Qué tener en cuenta"], [
        ["Dos", "Una línea, con las filas de una clase encima y las de la otra debajo.", "Nada se pierde."],
        ["Tres", "Un triángulo. Las líneas a trazos separan dónde gana cada clase.", "Nada se pierde."],
        ["Cuatro o más", "Un corro, o el triángulo de una clase, su mayor rival y el resto.", "En un plano no caben. El "
         "widget dice qué parte de las diferencias conserva: dos filas juntas pueden no estarlo."]], [2.6, 7.4, 6.6], 9)
    m.figura("e1_zoo", "Siete clases en corro, con los datos zoo. El aviso de abajo dice que tres clases tienen tan pocas "
             "filas que ninguna puede ser segura.", 12.5)
    cuando(m, "Siempre como primer vistazo: dice en segundos si las variables distinguen las clases, y qué clases se "
           "confunden entre sí.", "No dice cuánto acertará un modelo. Y con muchas clases el dibujo pierde "
           "detalle: guíate por las cifras y por el perfil de cada fila.")


def explorador(m):
    m.h2("4.2. Neighborhood Explorer")
    m.p("**¿Por qué esta fila está ahí?** La pone en el centro, con sus vecinos alrededor.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Data", "Donde se buscan los vecinos. El objetivo puede ser de categorías, numérico o faltar."],
        ["Entrada", "New Data", "Opcional: las filas que quieres mirar, nuevas o elegidas en Class Space."],
        ["Salida", "Neighbors", "Los vecinos, con su orden, su distancia y su voto."],
        ["Salida", "Selected Row", "La fila que miras."]], ANCHOS, 9)
    m.figura("e2_fila", "Neighborhood Explorer con la fila 71 de iris.", marcas=(
        "caja:Fila", "caja:Vecinos", "caja:Distancia", "caja:En pocas palabras", "wheel", "near_table", "foe_table",
        "part_table"))
    m.leyenda(
        ("«Fila»", "Escribe un número o usa las flechas. Debajo, su clase y su tipo."),
        ("«Vecinos»", "Cuántos se buscan, y si los más cercanos cuentan más."), DISTANCIA,
        ("«En pocas palabras»", "Qué votan, si la más cercana es de su clase y si es una fila apartada: su vecindario "
         "llega más lejos que el del 95 % de las filas."),
        ("El dibujo", "La estrella es la fila. **La distancia al centro es la real**; el ángulo solo junta las que se "
         "parecen. Un punto hueco es la más cercana de una clase que no está entre los vecinos."),
        ("«Sus vecinos»", "Del más cercano al más lejano. Si los últimos empatan, salen todos y se reparten el voto."),
        ("«La fila más cercana de cada clase»", "«Veces» dice cuánto más lejos está cada clase que la primera."),
        ("«Qué la separa de…»", "Pulsa otra fila, en el dibujo o en las tablas, y verás las dos juntas y qué parte de su "
         "distancia pone cada variable."))
    cuando(m, "Para entender un caso: una fila que un modelo falla, una etiqueta sospechosa o un dato nuevo. También sin "
           "clase, para buscar lo más parecido a algo.", "Con filas apartadas o con decenas de variables que no dicen nada: los "
           "vecinos están casi todos igual de lejos y se parecen poco a la fila.")


def fiabilidad(m):
    m.h2("4.3. Row Reliability")
    m.p("**¿Qué filas merecen otra mirada?** No aparta nada por su cuenta: decides tú.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Data", "Una tabla con un objetivo de categorías."],
        ["Salida", "Reliable Data", "Las filas que quedan. **Para mirarlas, no para probar un modelo.**"],
        ["Salida", "Doubtful Data", "Las apartadas, para revisarlas."],
        ["Salida", "Preprocessor", "Las mismas reglas, para que un modelo limpie solo sus filas de entrenamiento."]],
            ANCHOS, 9)
    m.figura("e4_filas", "Row Reliability con las etiquetas que parecen erróneas de heart_disease.", ancho=15, marcas=(
        "caja:Vecinos", "caja:Distancia", "caja:Apartar", "legend", "bars", "verdict", "show_combo", "mark_button", "list"))
    m.leyenda(
        ("«Vecinos»", "Cuántos opinan sobre cada fila."), DISTANCIA,
        ("«Apartar»", "Cuatro reglas, todas quitadas al empezar. La primera aparta las filas en las que otra clase gana "
         "entre sus vecinos por lo que digas. Las otras tres, por tipo de fila. Ninguna deja una clase sin filas."),
        ("La leyenda", "Los cuatro tipos (apartado 3.4)."),
        ("Las barras", "Cuántas filas de cada clase hay de cada tipo. **La barra fina es lo que saldría con las clases "
         "barajadas.** A la derecha, cuántas se apartan: que no lo pague una clase pequeña."),
        ("El resumen", "Cuántas etiquetas parecen erróneas y cuántas filas se apartan."),
        ("Qué enseña la tabla", "Las sospechosas, las aisladas y raras, las apartadas o todas."),
        ("«Apartar o devolver las elegidas»", "Elige varias filas de la tabla y pulsa. Lo que marcas a mano se guarda con "
         "el workflow, pero no va en el Preprocessor."),
        ("La tabla", "«Ventaja» es lo que saca otra clase a la suya entre sus vecinos: 100 % si todos son de esa otra. "
         "«Dificultad» es la parte de vecinos de otras clases."))
    cuando(m, "Si sospechas que hay etiquetas equivocadas. Con el 5 % cambiadas a propósito encontró el "
           "[[m_busca_encuentra]], y acertó en el [[m_busca_acierta]] de las que señaló. Con el 10 % cambiadas, limpiar "
           "el entrenamiento subió el acierto de un árbol: [[m_ruido10_arbol]] %.",
           "Sin errores en las etiquetas apenas cambia nada, salvo en los árboles: un bosque, [[m_ruido0_bosque]] %. Una fila "
           "rara no es un error: aunque no hubiera nada cambiado, señaló el [[m_busca_nada]] de las filas.")


def xnn(m):
    m.h2("4.4. XNN")
    m.p("**Un modelo de vecinos que tiene en cuenta quién vota.** En el kNN normal, cada vecino vota por su clase y ya "
        "está. Aquí, un vecino del centro de su clase le da todo su voto, y uno de la frontera lo reparte.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Data", "Una tabla con un objetivo de categorías o numérico."],
        ["Entrada", "Preprocessor", "Opcional, por ejemplo el de Row Reliability."],
        ["Salida", "Learner", "Para Test and Score. Está disponible también sin datos."],
        ["Salida", "Model", "El modelo entrenado, para Predictions."]], ANCHOS, 9)
    m.figura("e3_curva", "XNN eligiendo k con heart_disease.", marcas=(
        "caja:Nombre en los otros widgets", "boton:Su etiqueta y su vecindario", "own_row", "near_row",
        "caja:Número de vecinos (k)", "choose_row", "caja:Distancia", "curve", "verdict"))
    m.leyenda(
        NOMBRE,
        ("«Cada vecino vota con»", "«Su etiqueta» es el kNN normal. «Su etiqueta y su vecindario» es XNN. Con «Su etiqueta "
         "y lo cerca que está cada clase», la parte de cada clase sale de la distancia a su fila más próxima."),
        ("«Peso de la etiqueta»", "Cuánto guarda cada vecino para su propia clase. Con 100 %, es el kNN normal."),
        ("«Su vecindario: filas»", "A cuántos vecinos suyos se pregunta."),
        ("«Número de vecinos (k)»", "El mismo siempre; el mejor para todas las filas, probando cada uno; o uno para cada "
         "fila, según lo que ha ido bien a su alrededor."),
        ("«Comparar por»", "Con qué se elige k: la calidad de las probabilidades (Brier) o el acierto."), DISTANCIA,
        ("La curva", "El error con cada k. En rojo, XNN; en azul, el kNN normal con los mismos vecinos; a trazos, "
         "contestar siempre lo mismo."),
        ("El veredicto", "Las cifras, y si mejora al kNN normal. Son las filas de entrenamiento, cada una predicha sin ella: "
         "para saber qué esperar con otras, usa Test and Score."))
    m.tabla(["k", "Acierto, kNN", "Acierto, XNN", "AUC, kNN", "AUC, XNN", "XNN tiene más AUC"],
            [[str(k), "[[m_k%d_knn_ca]]" % k, "[[m_k%d_ca]]" % k, "[[m_k%d_knn]]" % k, "[[m_k%d]]" % k, "[[m_k%d_gana]]" % k]
             for k in (3, 5, 10, 20)], [1.4, 3.0, 3.0, 2.8, 2.8, 3.6], 9)
    cuando(m, "Con pocos vecinos, 3 o 5, y cuando importan las probabilidades o el orden de las filas.",
           "**No acierta más que el kNN normal**, y con muchos vecinos acierta menos. Una regresión logística o un bosque "
           "suelen ganar a los dos.")


def ayuda(m):
    m.h2("4.5. Enhanced Learner")
    m.p("**¿Le vendría bien a mi modelo escuchar a los vecinos?** Conecta un Learner de Orange y lo sabrás.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Learner", "El modelo al que se ayuda: Tree, Random Forest, Logistic Regression…"],
        ["Entrada", "Data", "Opcional. Con ella, el widget lo compara."],
        ["Salida", "Learner", "El modelo ayudado, para Test and Score."],
        ["Salida", "Model", "El modelo ayudado y entrenado."]], ANCHOS, 9)
    m.figura("e5_arbol", "Enhanced Learner con un árbol y los datos heart_disease.", marcas=(
        "caja:Nombre en los otros widgets", "caja:Cómo ayudan los vecinos", "own_row", "caja:Vecinos", "caja:Distancia",
        "versus_box", "measure_combo", "all_table"))
    m.leyenda(
        NOMBRE,
        ("«Cómo ayudan los vecinos»", "Tres formas. **«Aprende lo que dice el vecindario»**: en vez de “esta fila es un 1”, "
         "aprende “es un 1 al 80 % y un 0 al 20 %”. **«Ve lo que dice el vecindario»**: recibe las columnas de "
         "Neighborhood Features. **«Las filas fiables cuentan más»**: las rodeadas de otra clase pesan hasta diez veces "
         "menos, y hace falta un objetivo de categorías."),
        ("«Peso de su propia clase»", "Cuánto cuenta la etiqueta de cada fila frente a sus vecinos."),
        ("«Vecinos»", "Cuántos, y si los más cercanos cuentan más."), DISTANCIA,
        ("«¿Ayuda a este modelo?»", "Una línea para cada forma. Pulsa una para elegirla. Cada punto pequeño es una parte "
         "de los datos; el grande, su media."),
        ("La medida", "AUC, acierto o Brier; con un objetivo numérico, error."),
        ("La tabla", "Todas las medidas de todas las formas, para no quedarse con la que más convenga."))
    m.tabla(MODELOS + ["Etiquetas extendidas", "Más columnas", "Pesos"], [
        [n, "[[m_%s_solo]]" % k] + ["[[m_%s_%s]] ([[m_%s_%s_v]])" % (k, f, k, f) for f in ("etiquetas", "columnas", "pesos")]
        for n, k in (("Árbol", "arbol"), ("Regresión logística", "lr"), ("Bosque", "bosque"), ("Naive Bayes", "nb"),
                     ("kNN", "knn"))], [3.8, 1.8, 3.9, 3.6, 3.5], 9)
    m.p("AUC. Entre paréntesis, en cuántos de los 15 conjuntos va mejor y peor que el modelo solo. ✓ y ✗ marcan las "
        "diferencias que difícilmente son suerte.", size=9)
    cuando(m, "**Un árbol solo**, con etiquetas extendidas: mejoró en los 15 conjuntos. También el kNN, algo.",
           "La regresión logística y el bosque ganan poco o nada, y **los pesos no ayudaron a ningún modelo**. Si el "
           "widget dice «No hay una diferencia clara», quédate con el modelo solo, que es más sencillo.")


def grupos(m):
    m.h2("4.6. Subproblem Learner")
    m.p("**¿Y si no hay una sola regla para todos?** Forma grupos de filas, entrena un modelo en cada uno y deja que las "
        "de en medio las contesten varios.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Data", "Una tabla con un objetivo de categorías o numérico."],
        ["Entrada", "Learner", "Opcional: el modelo que se entrena en cada grupo."],
        ["Salida", "Learner y Model", "El conjunto de modelos, que se usa como uno solo."],
        ["Salida", "Data", "La tabla, con el grupo de cada fila y cuánto pertenece a cada uno."]], ANCHOS, 9)
    m.figura("e6_grupos", "Subproblem Learner con un árbol y los datos heart_disease.", marcas=(
        "caja:Nombre en los otros widgets", "caja:Grupos", "caja:En pocas palabras", "map_view", "groups_table",
        "versus_box", "measure_combo"))
    m.leyenda(
        NOMBRE,
        ("«Grupos»", "Por valores parecidos o por vecindarios parecidos. «Cuántos» hay, y si «Las de en medio son de "
         "varios». La semilla hace que salgan siempre los mismos."),
        ("«En pocas palabras»", "Cuántas filas tiene cada grupo y cuántas están entre varios. Un grupo con menos de 10 filas "
         "usa el modelo de todas."),
        ("El mapa", "Las filas, vistas desde donde más se diferencian. Pulsa un grupo para destacarlo."),
        ("La tabla", "Las clases de cada grupo, lo que aciertan en él un solo modelo y el del grupo, y **en qué se "
         "distingue**: ↑ más alto que en el resto, ↓ más bajo."),
        ("«¿Ayuda a este modelo?»", "Un modelo por grupo, frente a uno solo."),
        ("La medida", "AUC, acierto, Brier o error."))
    m.tabla(MODELOS + ["Grupos por valores", "Grupos por vecindarios"], [
        [n, "[[m_%s_solo]]" % k] + ["[[m_%s_%s]] ([[m_%s_%s_v]])" % (k, f, k, f) for f in ("grupos", "perfiles")]
        for n, k in (("Árbol", "arbol"), ("Regresión logística", "lr"), ("Bosque", "bosque"), ("Naive Bayes", "nb"),
                     ("kNN", "knn"))], [4.4, 2.4, 4.9, 4.9], 9)
    cuando(m, "Con árboles, bosques y regresión logística, y con «Filas con valores parecidos». Es la ayuda que más veces "
           "mejora a un bosque. Además, la tabla de grupos enseña de qué se compone tu tabla.",
           "Con **naive Bayes empeora**, y con pocas filas los grupos se quedan pequeños. Tarda más: un modelo por grupo, "
           "más el de todas.")


def trozos(m):
    m.h2("4.7. Class Splitter")
    m.p("**¿Mi clase es en realidad varias?** Una clase puede ser varios grupos en uno: “avería” reúne averías que no se "
        "parecen. Este widget busca las zonas, las aprende por separado y contesta con las clases de siempre.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Data", "Una tabla con un objetivo de categorías."],
        ["Entrada", "Learner", "Opcional: el modelo que aprende las zonas."],
        ["Salida", "Learner y Model", "Parten, aprenden y vuelven a juntar."],
        ["Salida", "Data", "La tabla con las zonas como objetivo, para mirarlas."]], ANCHOS, 9)
    m.figura("e10_zonas", "Class Splitter con naive Bayes y los datos titanic.", marcas=(
        "caja:Nombre en los otros widgets", "caja:Partir las clases", "parts_row", "caja:En pocas palabras", "map_view",
        "groups_table", "versus_box", "measure_combo"))
    m.leyenda(
        NOMBRE,
        ("«Partir las clases»", "**«Donde se ven zonas separadas»** solo parte si están claramente aparte, y puede no partir "
         "nada. «Las grandes, para igualar a la menor» es para clases muy desiguales. «Todas, en las mismas zonas», para "
         "experimentar."),
        ("«Zonas, como mucho»", "El límite por clase. Ninguna zona tiene menos de 10 filas."),
        ("«En pocas palabras»", "Qué se ha partido y en cuántas zonas."),
        ("El mapa", "Cada clase con su color, y cada zona con su tono y su forma."),
        ("La tabla", "Cuántas filas tiene cada zona y en qué se distingue."),
        ("«¿Ayuda a este modelo?»", "El modelo con las clases partidas, frente al de siempre."),
        ("La medida", "AUC, acierto o Brier."))
    m.tabla(MODELOS + ["Zonas que se ven", "Para igualar a la menor"], [
        [n, "[[m_%s_solo_ca]]" % k] + ["[[m_%s_%s_ca]] ([[m_%s_%s_ca_v]])" % (k, f, k, f) for f in ("zonas", "igualar")]
        for n, k in (("Árbol", "arbol"), ("Regresión logística", "lr"), ("Bosque", "bosque"), ("Naive Bayes", "nb"),
                     ("kNN", "knn"))], [4.4, 2.4, 4.9, 4.9], 9)
    cuando(m, "Con **naive Bayes**, y con otros modelos sencillos si las zonas están bien separadas.",
           "A los árboles, los bosques y el kNN no les sirve: ya ven las zonas ellos solos. Partir donde no hay nada que "
           "partir empeora las cosas.")


def columnas(m):
    m.h2("4.8. Neighborhood Features")
    m.p("**Lo que dicen los vecinos, como variables.** Para dárselas a cualquier modelo o para mirarlas.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Data", "La tabla a la que se añaden columnas."],
        ["Entrada", "Reference Data", "Opcional: los vecinos se buscan ahí, y Data puede venir sin objetivo."],
        ["Salida", "Data", "La tabla con las columnas nuevas. **Para mirarla, no para probar un modelo.**"],
        ["Salida", "Preprocessor", "Las calcula dentro del entrenamiento de un modelo."]], ANCHOS, 9)
    m.figura("e9_columnas", "Neighborhood Features con heart_disease.", marcas=(
        "caja:Columnas nuevas", "caja:Vecinos", "caja:Distancia", "caja:En pocas palabras", "list", "view"))
    m.leyenda(
        ("«Columnas nuevas»", "Los votos de los vecinos, *XNN p(clase)*; lo cerca que está cada clase, *XNN near(clase)*; y "
         "hasta dónde llega el vecindario, *XNN Reach*: 1 es lo normal, y más, una zona despoblada. La última "
         "opción delata la clase, y por eso va a las metas."),
        ("«Vecinos»", "Cuántos se miran."), DISTANCIA,
        ("«En pocas palabras»", "Cuántas columnas hay y cuál dice más."),
        ("La tabla", "Cuánto dice cada columna ella sola: 0,5 es nada y 1, todo. Las rojas son las nuevas."),
        ("El gráfico", "Cómo se reparte en cada clase la columna que pulses."))
    m.h3("Cómo se evita que la clase se cuele")
    m.p("Que una fila no se cuente a sí misma no basta. Si diez filas casi iguales comparten vecinos, a cada una le falta "
        "justo su voto, y lo que falta dice su clase. Un árbol lo aprende y parece un genio. Por eso las filas se reparten en "
        "cinco partes:", junto=True)
    m.figura("partes", "Las columnas de cada fila se calculan con filas de otras partes.", borde=False)
    m.recuadro("atencion", "**Varias filas del mismo sujeto** (un paciente medido varios días). Las columnas todavía delatan un "
               "poco la clase: sin nada que aprender, un árbol sacó de ellas un AUC de [[m_fuga2]] con dos filas casi iguales "
               "por sujeto, y de [[m_fuga_mas]] con más; 0,5 es nada. Y no ayudan: con dos filas, el AUC de un árbol pasó de "
               "[[m_sujetos2]]; con 8, de [[m_sujetos8]]. Además, si un sujeto está a la vez en el entrenamiento y en la prueba, "
               "cualquier modelo parece mejor de lo que es. Deja una fila por sujeto, o prueba dejando fuera sujetos enteros: "
               "en Test and Score, «Cross validation by feature».", titulo="Medidas repetidas")
    cuando(m, "Para entender una tabla, y para la regresión logística: sus probabilidades mejoran (Brier, de "
           "[[m_lr_solo_brier]] a [[m_lr_columnas_brier]]). Si hay categorías o huecos, dáselas con Enhanced Learner "
           "(apartado 9.4).",
           "**A un árbol, un bosque o un kNN no les cambia nada claro.** Para un árbol, mejor las etiquetas extendidas de "
           "Enhanced Learner.")


def variables(m):
    m.h2("4.9. Neighborhood Subset")
    m.p("**¿Cuántas variables hacen falta de verdad?** Busca el grupo más pequeño con el que los vecinos de cada fila son de "
        "su clase, y lo compara con lo que saldría por azar.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Data", "Una tabla con un objetivo de categorías o numérico."],
        ["Salida", "Data", "La tabla, solo con las variables que se quedan."],
        ["Salida", "Ranking", "Todas las variables, con su mérito."],
        ["Salida", "Preprocessor", "Repite la búsqueda con las filas de entrenamiento de un modelo."]], ANCHOS, 9)
    m.figura("e8_curva", "Neighborhood Subset con heart_disease.", marcas=(
        "caja:Vecinos", "caja:Distancia", "caja:Variables que se quedan", "caja:En pocas palabras", "curve", "list"))
    m.leyenda(
        ("«Vecinos»", "Con cuántos se mide el mérito."), DISTANCIA,
        ("«Variables que se quedan»", "«Las que hagan falta» es el grupo más pequeño que apenas pierde frente al mejor. «Las "
         "que yo diga» deja elegir. «Probar hasta» limita la búsqueda."),
        ("«En pocas palabras»", "Cuántas se quedan y **cuánto mérito hace falta para fiarse**. Si no se llega, dice «Puede "
         "ser azar»."),
        ("El gráfico", "En rojo, el mejor grupo de cada tamaño; en azul, todas las variables; en gris, la misma búsqueda "
         "con las clases barajadas. Pulsa la curva para elegir otro tamaño."),
        ("La tabla", "Por orden de entrada. «Hasta ella» es el mérito con esa y las de encima; «Ella sola», el suyo."))
    m.p("El **mérito** llega como mucho a 1: todos los vecinos de cada fila son de su clase. Estar seguro y fallar resta más "
        "que dudar.")
    cuando(m, "Para **entender** qué variables importan y para medir menos cosas: se quedó con el [[m_variables]] de "
           "las variables, y un árbol o un kNN hicieron con ellas más o menos lo mismo.",
           "**No es para acertar más.** La regresión logística y naive Bayes pierden: usan variables que a los vecinos les "
           "dicen poco. Y con pocas filas se le puede escapar algo: con 30, encontró una variable que sí contaba el "
           "[[m_azar_30]] de las veces.")


def soporte(m):
    m.h2("4.10. Support & Confidence")
    m.p("**¿Y si el modelo pudiera decir “no lo sé”?** Enseña cuánto acierta si solo contesta cuando está seguro. Vale para "
        "cualquier modelo de Orange que dé probabilidades.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Evaluation Results", "De Test and Score o de Predictions."],
        ["Salida", "Accepted Data", "Las filas a las que contesta, con su respuesta, su seguridad y si acertó."],
        ["Salida", "Doubtful Data", "Las que deja para otro: una persona, otra prueba, otro modelo."]], ANCHOS, 9)
    m.figura("e7_curva", "Support & Confidence con tres modelos.", marcas=(
        "caja:Modelo", "caja:Contestar cuando", "caja:En pocas palabras", "curve", "list"))
    m.leyenda(
        ("«Modelo»", "El que se mira, en rojo. Los demás quedan de fondo."),
        ("«Contestar cuando»", "**«Está al menos así de seguro»**: su probabilidad llega al listón. «Las más seguras, más o "
         "menos»: una parte de las filas. «Acierta al menos»: el listón que deja más filas con ese acierto."),
        ("«En pocas palabras»", "A cuántas contesta, cuántas acierta, entre qué valores puede estar la cifra verdadera y si su "
         "seguridad dice algo."),
        ("La curva", "**Soporte** (a cuántas contesta) hacia la derecha y **confianza** (cuántas de esas acierta) hacia "
         "arriba. Pulsa en ella para mover el listón. La sombra es el margen del 95 %."),
        ("«Clase por clase»", "A cuántas filas de cada clase contesta. Comprueba que no deje a una clase sin respuesta."))
    m.tabla(["Modelo", "Todas las filas", "El 80 % más seguro", "El 50 % más seguro"], [
        [n] + ["[[m_%s_sop_%s]]" % (k, p) for p in ("todas", "80", "50")]
        for n, k in (("Árbol", "arbol"), ("Regresión logística", "lr"), ("Bosque", "bosque"), ("Naive Bayes", "nb"),
                     ("kNN", "knn"))], [5.0, 3.8, 3.9, 3.9], 9)
    cuando(m, "Cuando los casos dudosos los puede ver otra persona: un médico, un revisor.",
           "Si la curva es plana o sube hacia la derecha, el modelo no sabe cuándo falla. Es lo normal en un **árbol solo**: "
           "casi todas sus hojas dicen 100 %.")
