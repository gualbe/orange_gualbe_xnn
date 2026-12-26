# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.

"""Genera los workflows de ejemplo de Help → Example Workflows.

Uso, con el Python de Orange.app (la Orange más antigua que se use):
    python assets/generar_ejemplos.py [--imagenes CARPETA]

``--imagenes`` guarda además una captura del lienzo de cada uno (en macOS, con
``QT_QPA_PLATFORM=cocoa`` para que salga con la letra del sistema).

Cada add-on lleva al menos tres ejemplos, de menos a más, que entre todos usan todos sus
widgets. Los datos propios van junto a los .ows y se declaran en ``package-data``
(``datos_del_ejemplo``). El formato de ``EJEMPLOS`` está en ``ejemplos_lienzo.genera``.
"""
import os
import sys

from ejemplos_lienzo import abre, datos_de_orange, dibuja, genera, termina

from orangecontrib.orange_gualbe_xnn import i18n
from orangecontrib.orange_gualbe_xnn.widgets.owclassspace import OWClassSpace
from orangecontrib.orange_gualbe_xnn.widgets.owclasssplitter import OWClassSplitter
from orangecontrib.orange_gualbe_xnn.widgets.owenhancedlearner import OWEnhancedLearner
from orangecontrib.orange_gualbe_xnn.widgets.owneighborhoodexplorer import OWNeighborhoodExplorer
from orangecontrib.orange_gualbe_xnn.widgets.owneighborhoodfeatures import OWNeighborhoodFeatures
from orangecontrib.orange_gualbe_xnn.widgets.owneighborhoodsubset import OWNeighborhoodSubset
from orangecontrib.orange_gualbe_xnn.widgets.owrowreliability import OWRowReliability
from orangecontrib.orange_gualbe_xnn.widgets.owsubproblemlearner import OWSubproblemLearner
from orangecontrib.orange_gualbe_xnn.widgets.owsupportconfidence import OWSupportConfidence
from orangecontrib.orange_gualbe_xnn.widgets.owxnn import OWXNN

i18n.write_help_pref = lambda lang: None
WIDGETS = {c.__name__: c for c in (
    OWClassSpace, OWNeighborhoodExplorer, OWXNN, OWRowReliability, OWNeighborhoodFeatures, OWEnhancedLearner,
    OWClassSplitter, OWSubproblemLearner, OWNeighborhoodSubset, OWSupportConfidence)}


def de_fabrica(clase):
    """Los ajustes con los que nace un widget de este add-on, salvo los que son de Orange."""
    return {n: a.default for n, a in WIDGETS[clase].settingsHandler.provider.settings.items()
            if any(n in vars(c) for c in WIDGETS[clase].__mro__ if c.__module__.startswith(i18n.__package__))}


def completa(ejemplo):
    """Fija todos los ajustes. Al cerrar un widget, Orange se queda con los suyos para el siguiente que
    abra: sin esto, los de un ejemplo pasarían a los demás."""
    nodos = {k: (c, t, xy, {**de_fabrica(c), **a} if c in WIDGETS else a)
             for k, (c, t, xy, a) in ejemplo["nodos"].items()}
    return {**ejemplo, "nodos": nodos}


def en_es(en, es):
    return en + "\n\n" + es


EJEMPLOS = [
    dict(
        fichero="1-what-the-neighborhood-says.ows",
        titulo="Extended Nearest Neighbors 1: what the neighborhood says",
        descripcion="The four basic widgets with the iris data: the map of the classes, a row and its neighbors, "
                    "the doubtful rows and the model. / Los cuatro widgets básicos con los datos iris: el mapa de las "
                    "clases, una fila y sus vecinos, las filas dudosas y el modelo.",
        vacios=("Class Space",),
        nodos={
            "datos": ("OWFile", None, (110, 260), datos_de_orange("iris.tab")),
            "mapa": ("OWClassSpace", None, (330, 130), {}),
            "vecinos": ("OWNeighborhoodExplorer", None, (570, 130), {"position": 70}),
            "fiables": ("OWRowReliability", None, (330, 300), {"take_rare": True}),
            "revisar": ("OWTable", "Rows to review", (570, 300), {}),
            "xnn": ("OWXNN", None, (330, 470), {"k_mode": "auto"}),
            "dice": ("OWPredictions", None, (570, 470), {}),
        },
        enlaces=[("datos", "Data", "mapa", "Data"),
                 ("datos", "Data", "vecinos", "Data"),
                 ("datos", "Data", "fiables", "Data"),
                 ("fiables", "Doubtful Data", "revisar", "Data"),
                 ("datos", "Data", "xnn", "Data"),
                 ("xnn", "Model", "dice", "Predictors"),
                 ("datos", "Data", "dice", "Data")],
        notas=[(20, 20, 250, 190, en_es(
                    "Open Class Space. Setosa is alone in its corner; the other two share a side. Point at "
                    "a row to see its neighbors.",
                    "Abre Class Space. Setosa está sola en su vértice; las otras dos comparten un lado. "
                    "Señala una fila para ver sus vecinos.")),
               (670, 60, 360, 180, en_es(
                    "Row 71 is a versicolor, but the closest one is a virginica. In Neighborhood Explorer you "
                    "can see who votes what and which variable keeps them apart.",
                    "La fila 71 es una versicolor, pero la más cercana es una virginica. En Neighborhood "
                    "Explorer se ve quién vota qué y qué variable las separa.")),
               (670, 260, 360, 150, en_es(
                    "3 rows are surrounded by another class: all of them virginica. It is a hint, not a proof.",
                    "Hay 3 filas rodeadas de otra clase, las tres virginica. Es un indicio, no una prueba.")),
               (670, 430, 360, 190, en_es(
                    "XNN chooses k by itself and shows ordinary kNN in the same chart. Predictions uses the "
                    "rows it was trained with: the next example measures it properly.",
                    "XNN elige k él solo y enseña el kNN normal en el mismo gráfico. Predictions usa las "
                    "filas con las que aprendió: el ejemplo siguiente lo mide bien."))]),
    dict(
        fichero="2-xnn-against-ordinary-knn.ows",
        titulo="Extended Nearest Neighbors 2: XNN against ordinary kNN",
        descripcion="The same neighbors, voting with their label or with their neighborhood too, tested by "
                    "cross-validation. / Los mismos vecinos, votando con su etiqueta o también con su "
                    "vecindario, con validación cruzada.",
        nodos={
            "datos": ("OWFile", None, (110, 260), datos_de_orange("heart_disease.tab")),
            "xnn": ("OWXNN", "XNN", (330, 110), {"k_value": 3, "given_name": "XNN"}),
            "knn": ("OWXNN", "Ordinary kNN", (330, 260),
                    {"k_value": 3, "label": "plain", "given_name": "Ordinary kNN"}),
            "nada": ("OWConstant", None, (330, 410), {}),
            "prueba": ("OWTestAndScore", None, (560, 260), {"n_folds": 3}),
        },
        enlaces=[("datos", "Data", "prueba", "Data"),
                 ("datos", "Data", "xnn", "Data"),
                 ("datos", "Data", "knn", "Data"),
                 ("xnn", "Learner", "prueba", "Learner"),
                 ("knn", "Learner", "prueba", "Learner"),
                 ("nada", "Learner", "prueba", "Learner")],
        notas=[(660, 120, 380, 250, en_es(
                    "With 3 neighbors, ordinary kNN only knows four probabilities: 0, 1/3, 2/3 and 1. XNN "
                    "knows many more, and orders the patients better: AUC 0.89 against 0.86. The accuracy "
                    "(CA) hardly changes.",
                    "Con 3 vecinos, el kNN normal solo conoce cuatro probabilidades: 0, 1/3, 2/3 y 1. XNN "
                    "conoce muchas más y ordena mejor a los pacientes: AUC 0,89 frente a 0,86. El acierto "
                    "(CA) apenas cambia.")),
               (380, 480, 520, 150, en_es(
                    "Try 20 neighbors in both: the advantage goes away. XNN is for when there are few "
                    "neighbors to ask, not a kNN that always wins.",
                    "Prueba con 20 vecinos en los dos: la ventaja desaparece. XNN es para cuando hay pocos "
                    "vecinos a los que preguntar, no un kNN que gane siempre."))]),
    dict(
        fichero="3-cleaning-without-cheating.ows",
        titulo="Extended Nearest Neighbors 3: cleaning rows without cheating",
        descripcion="The same rule, applied to all the data before testing and applied only to the training "
                    "rows. / La misma regla, aplicada a todos los datos antes de probar y aplicada solo a las "
                    "filas de entrenamiento.",
        nodos={
            "datos": ("OWFile", None, (110, 260), datos_de_orange("heart_disease.tab")),
            "fiables": ("OWRowReliability", None, (320, 260), {"take_wrong": True}),
            "arbol": ("OWTreeLearner", "Tree", (320, 90), {}),
            "limpio": ("OWTreeLearner", "Clean tree", (530, 330), {"learner_name": "Clean tree"}),
            "trampa": ("OWTestAndScore", "Cheating", (560, 90), {"n_folds": 3}),
            "bien": ("OWTestAndScore", "Fair", (740, 260), {"n_folds": 3}),
        },
        enlaces=[("datos", "Data", "fiables", "Data"),
                 ("fiables", "Reliable Data", "trampa", "Data"),
                 ("arbol", "Learner", "trampa", "Learner"),
                 ("fiables", "Preprocessor", "limpio", "Preprocessor"),
                 ("datos", "Data", "bien", "Data"),
                 ("arbol", "Learner", "bien", "Learner"),
                 ("limpio", "Learner", "bien", "Learner")],
        notas=[(660, 10, 400, 150, en_es(
                    "The difficult rows have been taken out of the test too. The tree seems to be right in "
                    "84 % of the cases, but new patients will be difficult as well.",
                    "Las filas difíciles también se han quitado del examen. El árbol parece acertar el "
                    "84 %, pero los pacientes nuevos también serán difíciles.")),
               (840, 200, 330, 230, en_es(
                    "Here all the rows are predicted, and the Preprocessor only cleans those used to learn. "
                    "This is what cleaning is really worth: from 75 % to 77 %.",
                    "Aquí se predicen todas las filas y el Preprocessor solo limpia las que sirven para "
                    "aprender. Esto es lo que vale de verdad limpiar: del 75 % al 77 %.")),
               (60, 400, 400, 190, en_es(
                    "Open Row Reliability: 20 patients look mislabeled. Before setting them aside, look at them: "
                    "a rare patient is not a mistake.",
                    "Abre Row Reliability: 20 pacientes parecen mal etiquetados. Antes de apartarlos, míralos: "
                    "un paciente raro no es un error."))]),
    dict(
        fichero="4-helping-a-tree.ows",
        titulo="Extended Nearest Neighbors 4: helping a tree, and answering only when sure",
        descripcion="A tree alone, a tree that learns what the neighborhood says and one tree for each group of "
                    "rows, and which rows to answer. / Un árbol solo, uno que aprende lo que dice el vecindario y "
                    "uno para cada grupo de filas, y a qué filas contestar.",
        nodos={
            "datos": ("OWFile", None, (110, 300), datos_de_orange("heart_disease.tab")),
            "arbol": ("OWTreeLearner", "Tree", (110, 120), {}),
            "mejor": ("OWEnhancedLearner", None, (330, 120), {"given_name": "Extended labels"}),
            "grupos": ("OWSubproblemLearner", None, (330, 300), {"given_name": "By groups"}),
            "prueba": ("OWTestAndScore", None, (560, 210), {"n_folds": 3}),
            "seguro": ("OWSupportConfidence", None, (760, 210), {"model_name": "By groups"}),
            "mirar": ("OWTable", "To a doctor", (960, 210), {}),
        },
        enlaces=[("arbol", "Learner", "mejor", "Learner"),
                 ("datos", "Data", "mejor", "Data"),
                 ("arbol", "Learner", "grupos", "Learner"),
                 ("datos", "Data", "grupos", "Data"),
                 ("datos", "Data", "prueba", "Data"),
                 ("arbol", "Learner", "prueba", "Learner"),
                 ("mejor", "Learner", "prueba", "Learner"),
                 ("grupos", "Learner", "prueba", "Learner"),
                 ("prueba", "Evaluation Results", "seguro", "Evaluation Results"),
                 ("seguro", "Doubtful Data", "mirar", "Data")],
        notas=[(420, 380, 420, 190, en_es(
                    "The tree alone gets an AUC of 0.71; the one that learns what the neighborhood says and the one "
                    "with a tree for each group, 0.82. The accuracy hardly changes: what improves are the "
                    "probabilities. Open both widgets to see the comparison.",
                    "El árbol solo saca un AUC de 0,71; el que aprende lo que dice el vecindario y el que tiene un árbol "
                    "por grupo, 0,82. El acierto apenas cambia: lo que mejora son las probabilidades. Abre los dos "
                    "widgets para ver la comparación.")), (700, 10, 420, 150, en_es(
                    "If it only answers when it is 80 % sure, it answers 80 % of the patients and is right in 82 %, "
                    "instead of 76 %. The others go to a doctor.",
                    "Si solo contesta cuando está seguro al 80 %, contesta al 80 % de los pacientes y acierta el 82 %, "
                    "en vez del 76 %. Los demás van a un médico."))]),
    dict(
        fichero="5-variables-and-columns.ows",
        titulo="Extended Nearest Neighbors 5: fewer variables, or new ones",
        descripcion="The variables that are enough for the neighbors, and new columns with what the neighbors say, "
                    "tested without cheating. / Las variables que bastan a los vecinos, y columnas nuevas con lo que "
                    "dicen los vecinos, probadas sin hacer trampa.",
        nodos={
            "datos": ("OWFile", None, (110, 300), datos_de_orange("heart_disease.tab")),
            "elige": ("OWNeighborhoodSubset", None, (320, 130), {}),
            "columnas": ("OWNeighborhoodFeatures", None, (320, 300), {}),
            "pocas": ("OWXNN", "kNN, chosen", (520, 90), {"given_name": "kNN, chosen", "label": "plain", "k_value": 10}),
            "todas": ("OWXNN", "kNN, all", (520, 190), {"given_name": "kNN, all", "label": "plain", "k_value": 10}),
            "mas": ("OWTreeLearner", "Tree, new columns", (520, 300), {"learner_name": "Tree, new columns"}),
            "arbol": ("OWTreeLearner", "Tree", (520, 400), {"learner_name": "Tree"}),
            "prueba": ("OWTestAndScore", None, (750, 240), {"n_folds": 3}),
        },
        enlaces=[("datos", "Data", "elige", "Data"),
                 ("datos", "Data", "columnas", "Data"),
                 ("elige", "Preprocessor", "pocas", "Preprocessor"),
                 ("columnas", "Preprocessor", "mas", "Preprocessor"),
                 ("datos", "Data", "prueba", "Data")]
        + [(k, "Learner", "prueba", "Learner") for k in ("pocas", "todas", "mas", "arbol")]
        + [("datos", "Data", k, "Data") for k in ("pocas", "todas")],
        notas=[(840, 60, 400, 220, en_es(
                    "6 of the 13 variables are enough for the neighbors: kNN gets an AUC of 0.89 with them and with all. "
                    "The Preprocessor repeats the search in each fold, only with the training rows. Choosing "
                    "with all the rows and testing afterwards would be cheating.",
                    "A los vecinos les bastan 6 de las 13 variables: el kNN saca un AUC de 0,89 con ellas y con todas. "
                    "El Preprocessor repite la búsqueda en cada partición, solo con las filas de entrenamiento. "
                    "Elegir con todas las filas y probar después sería hacer trampa.")), (700, 380, 420, 170, en_es(
                    "The new columns take the tree from 0.71 to 0.74: too little to be sure. A tree gains more with "
                    "Enhanced Learner, as in the previous example.",
                    "Las columnas nuevas llevan el árbol de 0,71 a 0,74: muy poco para estar seguros. Un árbol gana más "
                    "con Enhanced Learner, como en el ejemplo anterior."))]),
    dict(
        fichero="6-classes-in-pieces.ows",
        titulo="Extended Nearest Neighbors 6: classes in pieces",
        descripcion="A class can be several groups in one. Splitting it helps a simple model. / Una clase puede ser "
                    "varios grupos en uno. Partirla ayuda a un modelo sencillo.",
        nodos={
            "datos": ("OWFile", None, (110, 280), datos_de_orange("titanic.tab")),
            "bayes": ("OWNaiveBayes", "Naive Bayes", (110, 130), {}),
            "trozos": ("OWClassSplitter", None, (330, 90), {"given_name": "Split classes"}),
            "ver": ("OWDistributions", "The zones", (560, 90), {}),
            "prueba": ("OWTestAndScore", None, (560, 280), {"n_folds": 3}),
        },
        enlaces=[("datos", "Data", "trozos", "Data"),
                 ("bayes", "Learner", "trozos", "Learner"),
                 ("trozos", "Data", "ver", "Data"),
                 ("datos", "Data", "prueba", "Data"),
                 ("bayes", "Learner", "prueba", "Learner"),
                 ("trozos", "Learner", "prueba", "Learner")],
        notas=[(660, 160, 400, 220, en_es(
                    "Those who died in the Titanic were not one group, and neither were those who survived. Class "
                    "Splitter sees 4 zones in each, and naive Bayes, which learns one description for each class, "
                    "goes from an AUC of 0.70 to 0.76.",
                    "Los que murieron en el Titanic no eran un solo grupo, y los que se salvaron, tampoco. Class "
                    "Splitter ve 4 zonas en cada clase, y naive Bayes, que aprende una descripción por clase, pasa "
                    "de un AUC de 0,70 a 0,76.")), (180, 400, 420, 150, en_es(
                    "The model still answers yes or no: the zones are only for learning. Try a tree instead of naive "
                    "Bayes: it already splits on its own, and gains nothing.",
                    "El modelo sigue contestando sí o no: las zonas son solo para aprender. Prueba con un árbol en vez "
                    "de naive Bayes: ya parte él solo y no gana nada."))]),
]
EJEMPLOS = [completa(e) for e in EJEMPLOS]


def main():
    imagenes = sys.argv[sys.argv.index("--imagenes") + 1] if "--imagenes" in sys.argv else None
    for ejemplo in EJEMPLOS:
        ruta = genera(ejemplo)
        print(os.path.basename(ruta), os.path.getsize(ruta), "bytes")
        if imagenes:
            esquema, _, segundos = abre(ruta)
            dibuja(esquema, os.path.join(imagenes, ejemplo["fichero"][:-4] + ".png"))
            print(f"  abierto en {segundos:.1f} s")
    termina()


if __name__ == "__main__":
    main()
