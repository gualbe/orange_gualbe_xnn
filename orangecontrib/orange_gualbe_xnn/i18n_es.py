# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Los textos de la interfaz en español."""
ES = {
    # -- comunes
    "The disk gave an error: {}": "El disco ha dado un error: {}",
    "There is no free space left on the disk.": "No queda espacio libre en el disco.",
    "Language": "Idioma",
    "Saved options not recognised, set to their default value: {}":
        "Opciones guardadas que no se reconocen; pasan a su valor por defecto: {}",
    "Stop": "Parar",
    "Stopped. Change any option to compute again.":
        "Parado. Cambia cualquier opción para volver a calcular.",
    "Send": "Enviar",
    "Send automatically": "Enviar automáticamente",
    "No data.": "Sin datos.",
    "At least 2 rows are needed.": "Hacen falta al menos 2 filas.",
    "At least 2 rows with a class are needed.": "Hacen falta al menos 2 filas con clase.",
    "The table is too large: {} rows by {} columns.": "La tabla es demasiado grande: {} filas por {} columnas.",
    "No variable tells the rows apart: there is nothing to measure distances with.":
        "Ninguna variable distingue unas filas de otras: no hay con qué medir distancias.",
    "The data need one target variable.": "Los datos necesitan una variable objetivo.",
    "A categorical target is needed. For a numeric one, use Discretize first.":
        "Hace falta un objetivo con categorías. Si es numérico, usa antes Discretize.",
    "Rows of at least two classes are needed.": "Hacen falta filas de al menos dos clases.",
    "There are only {} rows: all of them are neighbors.": "Solo hay {} filas: todas son vecinas.",
    # -- distancia
    "Distance": "Distancia",
    "Measure": "Medida",
    "Scale by": "Escalar por",
    "Euclidean": "Euclídea",
    "Manhattan": "Manhattan",
    "Cosine": "Coseno",
    "Mixed (Gower)": "Mixta (Gower)",
    "Standard deviation": "Desviación típica",
    "Range": "Recorrido",
    "Robust (quartiles)": "Robusto (cuartiles)",
    "None, as they come": "Nada, como vienen",
    "Mixed is meant for tables with categories or gaps: each variable gives from 0 to 1, and one that is "
    "missing does not count.":
        "La mixta es para tablas con categorías o huecos: cada variable aporta de 0 a 1 y la que falta no "
        "cuenta.",
    # -- filas y tipos
    "Row": "Fila",
    "Rows": "Filas",
    "Row {}": "Fila {}",
    "New row {}": "Fila nueva {}",
    "Neighbors": "Vecinos",
    "How many": "Cuántos",
    "The nearer, the more it counts": "Cuanto más cerca, más cuenta",
    "Safe": "Segura",
    "Borderline": "De frontera",
    "Rare": "Rara",
    "Outlier": "Aislada",
    "without a class": "sin clase",
    # -- Class Space
    "Each row sits according to": "Cada fila se coloca según",
    "The classes of its neighbors": "Las clases de sus vecinos",
    "Its own class and its neighbors": "Su clase y sus vecinos",
    "How near each class is": "Lo cerca que está cada clase",
    "Weight of its own class": "Peso de su propia clase",
    "More than three classes": "Más de tres clases",
    "All of them, in a ring": "Todas, en corro",
    "{} against its rival and the rest": "{} contra su rival y el resto",
    "its closest rival": "su mayor rival",
    "the other {}": "las otras {}",
    "Each row, by the classes of its {} neighbors": "Cada fila, según las clases de sus {} vecinos",
    "Each row, by its class and those of its {} neighbors":
        "Cada fila, según su clase y las de sus {} vecinos",
    "Each row, by how near the closest row of each class is":
        "Cada fila, según lo cerca que está la fila más próxima de cada clase",
    "nearly all of their neighbors are of their class": "casi todos sus vecinos son de su clase",
    "their neighbors are divided": "sus vecinos están divididos",
    "only a few are of their class": "solo unos pocos son de su clase",
    "none or almost none is": "ninguno o casi ninguno lo es",
    "On average, rows give <b>{}</b> to their own class. With the classes shuffled it would be {}.":
        "De media, las filas dan un <b>{}</b> a su propia clase. Con las clases barajadas sería un {}.",
    "There is hardly any difference: these variables do not tell the classes apart.":
        "Apenas hay diferencia: estas variables no distinguen las clases.",
    "Too few rows to fill a neighborhood of {}, so none of theirs can be safe: {}.":
        "Tienen muy pocas filas para llenar un vecindario de {} y ninguna puede ser segura: {}.",
    "Connect data with a categorical target to see its map.":
        "Conecta datos con un objetivo de categorías para ver su mapa.",
    "Point at a row to see its neighbors. Click or drag to select.":
        "Señala una fila para ver sus vecinos. Haz clic o arrastra para elegir.",
    "{} rows selected. Click on an empty place to select none.":
        "{} filas elegidas. Haz clic en un hueco para no elegir ninguna.",
    "Its place:": "Su sitio:",
    "The lines go to its {} neighbors.": "Las líneas van a sus {} vecinos.",
    "More than three classes do not fit in a plane. This drawing keeps {} of the differences between rows: "
    "two that look together may not be. Point at them to see their profile.":
        "Más de tres clases no caben en un plano. Este dibujo conserva el {} de las diferencias entre filas: "
        "dos que se ven juntas pueden no estarlo. Señálalas para ver su perfil.",
    "The share of each corner is exact, but the classes put together cannot be told apart. It keeps {} of "
    "the differences between rows.":
        "La parte de cada vértice es exacta, pero las clases que van juntas no se distinguen. Conserva el "
        "{} de las diferencias entre filas.",
    # -- Neighborhood Explorer
    "In short": "En pocas palabras",
    "Vote": "Voto",
    "Class": "Clase",
    "Variable": "Variable",
    "This row": "Esta fila",
    "Its {} neighbors": "Sus {} vecinos",
    "the last ones are tied and share the vote": "los últimos empatan y se reparten el voto",
    "The nearest row of each class": "La fila más cercana de cada clase",
    "Times": "Veces",
    "How many times as far as the first one": "Cuántas veces más lejos que la primera",
    "{} of its {} neighbors are drawn.": "Se dibujan {} de sus {} vecinos.",
    "{} rows are identical to it.": "Hay {} filas idénticas a ella.",
    "{} rows are identical to it: {} of them are of its class.":
        "Hay {} filas idénticas a ella: el {} son de su clase.",
    "All its neighbors are identical to it.": "Todos sus vecinos son idénticos a ella.",
    "Its neighborhood reaches {}: it is one of the tightest.":
        "Su vecindario llega hasta {}: es de los más apretados.",
    "The values of the target are too large to compute with them.":
        "Los valores del objetivo son demasiado grandes para calcular con ellos.",
    "What separates it from {}": "Qué la separa de: {}",
    "Part of the distance": "Parte de la distancia",
    "The distance to the center is real; the angle only puts similar rows together.":
        "La distancia al centro es la real; el ángulo solo junta las filas parecidas.",
    "Hollow: the nearest of a class that is not among the neighbors.":
        "Huecas: la más cercana de una clase que no está entre los vecinos.",
    "Connect data to look at its rows one by one. New Data can bring other rows, or some of the same ones.":
        "Conecta datos para mirar sus filas una a una. New Data puede traer otras filas, o algunas de las "
        "mismas.",
    "The neighbors are looked for in Data, which is missing.":
        "Los vecinos se buscan en Data, que no está conectada.",
    "{} of {} in New Data": "{} de {} en New Data",
    "Its neighbors vote:": "Sus vecinos votan:",
    "The average of its neighbors is <b>{}</b>.": "La media de sus vecinos es <b>{}</b>.",
    "There is a row of {} at the same distance as the nearest of its own class.":
        "Hay una fila de {} a la misma distancia que la más cercana de su clase.",
    "There is an identical row of its own class.": "Hay una fila idéntica de su misma clase.",
    "There is an identical row of {}.": "Hay una fila idéntica de {}.",
    "The nearest row of its own class is closer than any other: {} is {} times as far.":
        "La más cercana es de su propia clase: {} está {} veces más lejos.",
    "The nearest row is of {}: its own class is {} times as far.":
        "La fila más cercana es de {}: su propia clase está {} veces más lejos.",
    "Its neighborhood reaches {}: farther than that of {} of the rows.":
        "Su vecindario llega hasta {}: más lejos que el del {} de las filas.",
    "It is an isolated row: its neighbors are not very like it.":
        "Es una fila apartada: sus vecinos se le parecen poco.",
    # -- XNN
    "Name": "Nombre",
    "Name in other widgets": "Nombre en los otros widgets",
    "Each neighbor votes with": "Cada vecino vota con",
    "Its label (ordinary kNN)": "Su etiqueta (kNN normal)",
    "Its label and its neighborhood": "Su etiqueta y su vecindario",
    "Its label and how near each class is": "Su etiqueta y lo cerca que está cada clase",
    "Weight of the label": "Peso de la etiqueta",
    "Its neighborhood: rows": "Su vecindario: filas",
    "Number of neighbors (k)": "Número de vecinos (k)",
    "Always the same": "Siempre el mismo",
    "The best for all rows": "El mejor para todas las filas",
    "One for each row": "Uno para cada fila",
    "Try up to": "Probar hasta",
    "Compare by": "Comparar por",
    "Probabilities (Brier)": "Probabilidades (Brier)",
    "Accuracy": "Acierto",
    "{} rows without a class are left out.": "Se dejan fuera {} filas sin clase.",
    "A numeric target has no classes: the neighborhood is used.":
        "Un objetivo numérico no tiene clases: se usa el vecindario.",
    "Connect data to train the model and see how k changes it. The Learner is already available.":
        "Conecta datos para entrenar el modelo y ver cómo cambia con k. El Learner ya está disponible.",
    "Accuracy: the higher, the better": "Acierto: cuanto más alto, mejor",
    "Error of the probabilities (Brier): the lower, the better":
        "Error de las probabilidades (Brier): cuanto más bajo, mejor",
    "Error (RMSE): the lower, the better": "Error (RMSE): cuanto más bajo, mejor",
    "ordinary kNN": "kNN normal",
    "ordinary kNN with its best k, {}": "kNN normal con su mejor k, {}",
    "always the usual frequencies": "siempre las frecuencias de las clases",
    "always the most common class": "siempre la clase más común",
    "always the mean": "siempre la media",
    "always the same answer": "siempre la misma respuesta",
    "How many training rows would get each k": "A cuántas filas de entrenamiento les tocaría cada k",
    "accuracy {}, Brier {}": "acierto {}, Brier {}",
    "With k = {}, predicting each row without it:": "Con k = {}, prediciendo cada fila sin ella:",
    "Each new row will use the k that worked best around it. With the best k for all of them, {}:":
        "Cada fila nueva usará el k que mejor ha ido a su alrededor. Con el mejor k para todas, {}:",
    "It does not improve on always giving the same answer: these variables say little about the target.":
        "No mejora a dar siempre la misma respuesta: estas variables dicen poco del objetivo.",
    "Its probabilities are better than those of ordinary kNN.":
        "Sus probabilidades son mejores que las del kNN normal.",
    "Its probabilities are about as good as those of ordinary kNN.":
        "Sus probabilidades son más o menos igual de buenas que las del kNN normal.",
    "Its probabilities are worse than those of ordinary kNN.":
        "Sus probabilidades son peores que las del kNN normal.",
    "Its error is lower than that of ordinary kNN.": "Su error es menor que el del kNN normal.",
    "Its error is about the same as that of ordinary kNN.":
        "Su error es más o menos el mismo que el del kNN normal.",
    "Its error is higher than that of ordinary kNN.": "Su error es mayor que el del kNN normal.",
    "These are the training rows, and they were used to choose. To know what to expect with new ones, use "
    "Test and Score.":
        "Son las filas de entrenamiento, y con ellas se ha elegido. Para saber qué esperar con otras nuevas, "
        "usa Test and Score.",
    "These are the training rows. To know what to expect with new ones, use Test and Score.":
        "Son las filas de entrenamiento. Para saber qué esperar con otras nuevas, usa Test and Score.",
    # -- Row Reliability
    "Set aside": "Apartar",
    "Labels that look wrong": "Etiquetas que parecen erróneas",
    "Another class leads by": "Otra clase gana por",
    "Outliers": "Las aisladas",
    "Rare rows": "Las raras",
    "Borderline rows": "Las de frontera",
    "{} rows marked by hand.": "{} filas marcadas a mano.",
    "Undo what was marked by hand": "Deshacer lo marcado a mano",
    "Set aside or put back the chosen ones": "Apartar o devolver las elegidas",
    "Outliers and rare rows": "Filas aisladas y raras",
    "All but the safe ones": "Todas menos las seguras",
    "Those set aside": "Las apartadas",
    "All the rows": "Todas las filas",
    "Thin bar: with the classes shuffled.": "Barra fina: con las clases barajadas.",
    "shuffled": "barajando",
    "Aside": "Aparte",
    "Its neighbors say": "Sus vecinos dicen",
    "the same": "lo mismo",
    "Lead": "Ventaja",
    "Type": "Tipo",
    "Difficulty": "Dificultad",
    "Tick it to set the row aside": "Márcala para apartar la fila",
    "{} rows": "{} filas",
    "Connect data with a categorical target to see how reliable its rows are.":
        "Conecta datos con un objetivo de categorías para ver lo fiables que son sus filas.",
    "On average, {} of the neighbors are of the same class. With the classes shuffled it would be {}.":
        "De media, el {} de los vecinos son de la misma clase. Con las clases barajadas sería el {}.",
    "There is hardly any difference: here the neighbors say nothing about wrong labels.":
        "Apenas hay diferencia: aquí los vecinos no dicen nada de las etiquetas erróneas.",
    "<b>{}</b> labels look wrong ({}): another class leads by {} or more among their neighbors.":
        "<b>{}</b> etiquetas parecen erróneas ({}): entre sus vecinos, otra clase gana por un {} o más.",
    "It is a hint, not a proof: look at them before deciding.":
        "Es un indicio, no una prueba: míralas antes de decidir.",
    "<b>{}</b> rows are set aside and {} stay.": "Se apartan <b>{}</b> filas y quedan {}.",
    "Nothing is set aside: tick a rule on the left or mark rows in the table.":
        "No se aparta nada: marca una regla a la izquierda o filas en la tabla.",
    "The rules would leave no rows of {}, so they do not touch it.":
        "Las reglas dejarían sin filas a {}, así que no la tocan.",
    "A model tested without the difficult rows always looks better. To compare fairly, give the "
    "Preprocessor to the model: it only cleans the training rows.":
        "Un modelo probado sin las filas difíciles siempre parece mejor. Para comparar bien, pasa el "
        "Preprocessor al modelo: solo limpia las filas de entrenamiento.",

    # -- los que mejoran otros modelos
    "There are too few rows to compare models.": "Hay muy pocas filas para comparar modelos.",
    "Weights need a categorical target.": "Los pesos necesitan un objetivo categórico.",
    "Without a target variable, only how far the neighborhood reaches can be measured.":
        "Sin variable objetivo solo se puede medir hasta dónde llega el vecindario.",
    "There are too few rows to compare variables.": "Hay muy pocas filas para comparar variables.",
    "The target always has the same value.": "El objetivo siempre vale lo mismo.",
    "it does not predict classes": "no predice clases",
    "it failed when it was tested ({})": "falló al probarlo ({})",
    "The results come without their rows, so there is no data to send.":
        "Los resultados vienen sin sus filas, así que no hay datos que enviar.",
    "There are no models in these results.": "No hay modelos en estos resultados.",
    "it has no answers to look at": "no tiene respuestas que mirar",
    "Connect a Learner, such as Tree or Logistic Regression.":
        "Conecta un Learner, como Tree o Logistic Regression.",
    "The Learner is already available. Connect data to see whether it helps.":
        "El Learner ya está disponible. Conecta datos para ver si ayuda.",
    "{}: {}.": "{}: {}.",
    "AUC": "AUC",
    "The models are compared with a sample of {} rows.":
        "Los modelos se comparan con una muestra de {} filas.",
    "{} failed: {}.": "{} ha fallado: {}.",
    "Does it help this model?": "¿Ayuda a este modelo?",
    "Comparing the models…": "Comparando los modelos…",
    "But it does not improve on always giving the same answer.":
        "Pero no mejora a contestar siempre lo mismo.",
    "With this measure, «{}» does better.": "Con esta medida, «{}» lo hace mejor.",
    "{}: {} against {} alone (difference {}, give or take {}).":
        "{}: {} frente a {} del modelo solo (diferencia {}, con un margen de {}).",
    "This Learner cannot work with these data: {}.": "Este Learner no puede con estos datos: {}.",
    "Yes, it helps.": "Sí, ayuda.",
    "No, it makes it worse.": "No, lo empeora.",
    "There is no clear difference.": "No hay una diferencia clara.",
    "Each small dot is one part of the data, predicted by a model trained with the rest; the big one is their mean. Dashed: blue, the model alone; grey, always the same answer.":
        "Cada punto pequeño es una parte de los datos, predicha por un modelo entrenado con el resto; el grande es su media. A trazos: en azul, el modelo solo; en gris, contestar siempre lo mismo.",
    "it failed": "ha fallado",
    "better": "mejor",
    "worse": "peor",
    "about the same": "parecido",
    "Error of the probabilities (Brier)": "Error de las probabilidades (Brier)",
    "Error (RMSE)": "Error (RMSE)",
    "Mean absolute error": "Error absoluto medio",
    "With its classes split": "Con las clases partidas",
    "Nothing is split, so the model is the same one.":
        "No se parte nada, así que el modelo es el mismo.",
    "Connect data with a categorical target.": "Conecta datos con un objetivo categórico.",
    "Zone": "Zona",
    "What sets it apart": "En qué se distingue",
    "The rows, seen from where they differ the most: {} of the differences.":
        "Las filas, vistas desde donde más se diferencian: el {} de las diferencias.",
    "The largest class was {} times the smallest; now, the largest zone is {} times.":
        "La clase mayor era {} veces la menor; ahora, la zona mayor es {} veces la menor.",
    "Learner": "Learner",
    "Split the classes": "Partir las clases",
    "No class is split: {}": "No se parte ninguna clase: {}",
    "no separate zones are seen in any of them.": "en ninguna se ven zonas separadas.",
    "{} classes are split:": "Se parten {} clases:",
    "not split": "sin partir",
    "they are of similar sizes.": "tienen tamaños parecidos.",
    "some zone would have fewer than {} rows.": "alguna zona tendría menos de {} filas.",
    "Not all of them reach {} zones: one with fewer than {} rows is joined to the nearest.":
        "No todas llegan a {} zonas: la que tendría menos de {} filas se junta con la más cercana.",
    "{} into {}": "{} en {}",
    "and {} more": "y {} más",
    "the other classes": "las demás clases",
    "Where separate zones are seen": "Donde se ven zonas separadas",
    "The large ones, to match the smallest": "Las grandes, para igualar a la menor",
    "All of them, into as many": "Todas, en las mismas zonas",
    "Zones, at most": "Zonas, como mucho",
    "Seed": "Semilla",
    "This Learner takes no weights: rows are repeated, up to {} times.":
        "Este Learner no admite pesos: se repiten filas, hasta {} veces.",
    "How the neighbors help": "Cómo ayudan los vecinos",
    "Extended labels": "Etiquetas extendidas",
    "More columns": "Más columnas",
    "Weights": "Pesos",
    "Instead of the class of each row, the model learns a mix of its class and those of its neighbors.":
        "En vez de la clase de cada fila, el modelo aprende una mezcla de su clase y las de sus vecinos.",
    "The variables of the model get new ones: the votes of the neighbors, how near each class is and how far the neighborhood reaches.":
        "El modelo recibe variables nuevas: los votos de los vecinos, lo cerca que está cada clase y hasta dónde llega el vecindario.",
    "The more neighbors agree with the class of a row, the more it weighs.":
        "Cuantos más vecinos coinciden con la clase de una fila, más pesa.",
    "It learns what its neighborhood says": "Aprende lo que dice el vecindario",
    "It sees what its neighborhood says": "Ve lo que dice el vecindario",
    "Reliable rows count more": "Las filas fiables cuentan más",
    "How its neighbors vote": "Qué votan sus vecinos",
    "How far its neighborhood reaches": "Hasta dónde llega su vecindario",
    "There are no rows.": "No hay filas.",
    "Data and Reference Data have no variables in common.":
        "Data y Reference Data no tienen variables en común.",
    "So as not to give its class away, each row is measured with the rows of the other four fifths of the table. To test a model with these columns, give it the Preprocessor: with this table, the test rows would have helped to compute the others.":
        "Para no delatar su clase, cada fila se mide con las de las otras cuatro quintas partes de la tabla. Para probar un modelo con estas columnas, dale el Preprocessor: con esta tabla, las filas de prueba habrían ayudado a calcular las demás.",
    "This column has no values": "Esta columna no tiene valores",
    "How near each class is can only be measured with a categorical target.":
        "Lo cerca que está cada clase solo se puede medir con un objetivo de categorías.",
    "Weights need a categorical target. Choose another way of helping.":
        "Los pesos necesitan un objetivo de categorías. Elige otra forma de ayudar.",
    "There are only {} rows, so the number of neighbors is lowered to {}: with more, the class would be "
    "given away.":
        "Solo hay {} filas, así que los vecinos se bajan a {}: con más, se delataría la clase.",
    "These variables are missing in Data and count as unknown: {}.":
        "Estas variables faltan en Data y cuentan como desconocidas: {}.",
    "Part of the rows of each class": "Parte de las filas de cada clase",
    "Part of the rows": "Parte de las filas",
    "What it tells on its own": "Lo que dice ella sola",
    "new": "nuevas",
    "the ones it had": "las que ya tenía",
    "Each point is a row": "Cada punto es una fila",
    "Connect data to add columns to it. The Preprocessor is already available.":
        "Conecta datos para añadirles columnas. El Preprocessor ya está disponible.",
    "{} new columns, measured with {} neighbors.": "{} columnas nuevas, medidas con {} vecinos.",
    "On its own, the one that tells the most is {} ({}).": "La que más dice ella sola es {} ({}).",
    "New columns": "Columnas nuevas",
    "The neighbors are looked for in Reference Data ({} rows).":
        "Los vecinos se buscan en Reference Data ({} filas).",
    "Of those it had, {} ({}).": "De las que ya tenía, {} ({}).",
    "Area under the ROC curve: 0.5 tells nothing, 1 tells it all":
        "Área bajo la curva ROC: 0,5 no dice nada y 1 lo dice todo",
    "Correlation with the target, without its sign": "Correlación con el objetivo, sin su signo",
    "As metas, what its own class says": "En las metas, lo que dice su propia clase",
    "The share of its neighbors that are of its class, and its type. A model must not use them: they give the class away.":
        "La parte de sus vecinos que es de su clase, y su tipo. Un modelo no debe usarlas: delatan la clase.",
    "Number of variables": "Número de variables",
    "Merit": "Mérito",
    "<b>{}</b> of the {} variables, with a merit of {}.":
        "<b>{}</b> de las {} variables, con un mérito de {}.",
    "The best merit possible is 1, and it is what was used to choose. To know what to expect, give the Preprocessor to a model in Test and Score: it repeats the search with the training rows.":
        "El mérito llega como mucho a 1 y es lo que se ha usado para elegir. Para saber qué esperar, dale el Preprocessor a un modelo en Test and Score: repite la búsqueda con las filas de entrenamiento.",
    "There are {} rows: the search uses a sample of {}.":
        "Hay {} filas: la búsqueda usa una muestra de {}.",
    "the best found": "lo mejor encontrado",
    "all the variables": "todas las variables",
    "with the classes shuffled": "con las clases barajadas",
    "Up to it": "Hasta ella",
    "On its own": "Ella sola",
    "kept": "se quedan",
    "left out": "quedan fuera",
    "Connect data with a target to look for its variables. The Preprocessor is already available.":
        "Conecta datos con un objetivo para buscar sus variables. El Preprocessor ya está disponible.",
    "With all of them, {}.": "Con todas, {}.",
    "Looking for them with the classes shuffled {} times, {} on average: to be trusted, more than {} is needed.":
        "Buscándolas con las clases barajadas {} veces, {} de media: para fiarse hace falta más de {}.",
    "This could be chance: with these rows, the variables do not show that they say anything about the target.":
        "Puede ser azar: con estas filas no se ve que las variables digan algo del objetivo.",
    "They seem to do better than all of them, but choosing among many already gives that much.":
        "Parecen ir mejor que todas, pero solo por elegir entre muchas ya sale una ventaja así.",
    "They do not reach what all of them give together.": "No llegan a lo que dan todas juntas.",
    "None is left over: with fewer, the merit drops.": "No sobra ninguna: con menos, el mérito baja.",
    "These are all the variables: none is left out.": "Son todas las variables: no se queda fuera ninguna.",
    "They do as well as all of them, with fewer variables.":
        "Valen tanto como todas, con menos variables.",
    "They do better than all of them: the others blur the neighborhoods.":
        "Van mejor que todas: las demás emborronan los vecindarios.",
    "With this variable and those above it": "Con esta variable y las de encima",
    "Those that are needed": "Las que hagan falta",
    "As many as I say": "Las que yo diga",
    "Variables to keep": "Variables que se quedan",
    "Variables": "Variables",
    "{} groups, of {} to {} rows.": "{} grupos, de {} a {} filas.",
    "One for each group": "Uno para cada grupo",
    "The model of all the rows is used in {} groups, where there are fewer than {} rows or it could not be trained.":
        "En {} grupos se usa el modelo de todas las filas: hay menos de {} filas o no se ha podido entrenar.",
    "Group {}": "Grupo {}",
    "Group": "Grupo",
    "The rows, by what their neighbors say.": "Las filas, según lo que dicen sus vecinos.",
    "There are not enough different rows for more.": "No hay filas distintas para más.",
    "These groups come from the classes of the neighbors, never from that of the row.":
        "Estos grupos salen de las clases de los vecinos, nunca de la de la fila.",
    "Connect data with a target.": "Conecta datos con un objetivo.",
    "Groups": "Grupos",
    "{} of the rows are in between: several models answer them.":
        "El {} de las filas está entre varios grupos: las contestan varios modelos.",
    "{}, a single model": "{}, un solo modelo",
    "Accuracy in the rows of this group, predicted without them":
        "Acierto en las filas de este grupo, predichas sin ellas",
    "Error (RMSE) in the rows of this group, predicted without them":
        "Error (RMSE) en las filas de este grupo, predichas sin ellas",
    "Rows with similar values": "Filas con valores parecidos",
    "Rows with similar neighborhoods": "Filas con vecindarios parecidos",
    "Rows in between belong to several": "Las de en medio son de varios",
    "Single": "Uno solo",
    
    "Support: rows it answers (%)": "Soporte: filas a las que contesta (%)",
    "Confidence: right among them (%)": "Confianza: aciertos entre ellas (%)",
    "It is surer when it is right than when it is wrong {} of the times; 50 % would be chance.":
        "Está más seguro cuando acierta que cuando falla el {} de las veces; el azar sería el 50 %.",
    "Class by class": "Clase por clase",
    "No row reaches that: it would answer none.":
        "Ninguna fila llega a eso: no contestaría a ninguna.",
    "It answers": "Contesta",
    "Right among them": "Aciertos entre ellas",
    "Answering them all": "Contestando a todas",
    "Connect the Evaluation Results of Test and Score or Predictions.":
        "Conecta los Evaluation Results de Test and Score o de Predictions.",
    "It answers <b>{}</b> of the rows ({} of {}) and gets <b>{}</b> of them right.":
        "Contesta al <b>{}</b> de las filas ({} de {}) y acierta el <b>{}</b> de ellas.",
    "Answering them all, {}.": "Contestando a todas, el {}.",
    "The bar was set with these same rows: with new ones, expect a little less.":
        "El listón se ha puesto con estas mismas filas: con otras nuevas, espera un poco menos.",
    "Model": "Modelo",
    "Answer when": "Contestar cuando",
    "answering all the rows": "contestando a todas las filas",
    "The true figure may well be between {} and {}.":
        "La cifra verdadera puede estar entre el {} y el {}.",
    "Of the {} it leaves out, it would have got {} right.":
        "De las {} que deja, habría acertado el {}.",
    "That means answering from a probability of {}.":
        "Eso es contestar a partir de una probabilidad del {}.",
    "Its confidence says nothing about whether it is right.":
        "Su seguridad no dice nada de si acierta.",
    "Model {}": "Modelo {}",
    "It is at least this sure": "Está al menos así de seguro",
    "The surest rows, about": "Las más seguras, más o menos",
    "It gets right at least": "Acierta al menos",
}

#: con una cantidad de 1: (cuál de los datos es, en inglés, en español)
ONE = {
    "{} rows without a class are left out.": (
        0, "{} row without a class is left out.", "Se deja fuera {} fila sin clase."),
    "{} rows selected. Click on an empty place to select none.": (
        0, "{} row selected. Click on an empty place to select none.",
        "{} fila elegida. Haz clic en un hueco para no elegir ninguna."),
    "{} rows marked by hand.": (0, "{} row marked by hand.", "{} fila marcada a mano."),
    "{} rows": (0, "{} row", "{} fila"),
    "Its {} neighbors": (0, "Its neighbor", "Su vecino"),
    "Each row, by the classes of its {} neighbors": (
        0, "Each row, by the class of its neighbor", "Cada fila, según la clase de su vecino"),
    "Each row, by its class and those of its {} neighbors": (
        0, "Each row, by its class and that of its neighbor", "Cada fila, según su clase y la de su vecino"),
    "The lines go to its {} neighbors.": (0, "The line goes to its neighbor.", "La línea va a su vecino."),
    "<b>{}</b> labels look wrong ({}): another class leads by {} or more among their neighbors.": (
        0, "<b>{}</b> label looks wrong ({}): another class leads by {} or more among its neighbors.",
        "<b>{}</b> etiqueta parece errónea ({}): entre sus vecinos, otra clase gana por un {} o más."),
    "<b>{}</b> rows are set aside and {} stay.": (
        0, "<b>{}</b> row is set aside and {} stay.", "Se aparta <b>{}</b> fila y quedan {}."),
    "{} classes are split:": (0, "{} class is split:", "Se parte {} clase:"),
    "{} groups, of {} to {} rows.": (0, "{} group, of {} to {} rows.", "{} grupo, de {} a {} filas."),
}
