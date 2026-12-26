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
from orangecontrib.orange_gualbe_xnn.widgets.owneighborhoodexplorer import OWNeighborhoodExplorer
from orangecontrib.orange_gualbe_xnn.widgets.owrowreliability import OWRowReliability
from orangecontrib.orange_gualbe_xnn.widgets.owxnn import OWXNN

i18n.write_help_pref = lambda lang: None
WIDGETS = {c.__name__: c for c in (OWClassSpace, OWNeighborhoodExplorer, OWXNN, OWRowReliability)}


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
        descripcion="The four widgets with the iris data: the map of the classes, a row and its neighbors, "
                    "the doubtful rows and the model. / Los cuatro widgets con los datos iris: el mapa de las "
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
