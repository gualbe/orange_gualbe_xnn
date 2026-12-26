import warnings

from Orange.data import Table
from Orange.evaluation import AUC, CrossValidation
from Orange.modelling import TreeLearner

from orangecontrib.orange_gualbe_xnn.core.compare import compare
from orangecontrib.orange_gualbe_xnn.core.enhance import EnhancedLearner
from orangecontrib.orange_gualbe_xnn.core.features import AddNeighborhood
from orangecontrib.orange_gualbe_xnn.core.profile import Study
from orangecontrib.orange_gualbe_xnn.core.xnn import XNNLearner

# Orange llama a scikit-learn a la antigua: funciona, pero avisa
warnings.simplefilter("ignore", FutureWarning)
datos = Table("heart_disease")

# 1. El perfil de cada fila: qué parte de sus 10 vecinos es de cada clase
estudio = Study(datos, 10)
perfil = estudio.neighbors(10)
clase = datos.domain.class_var.values[int(datos.Y[0])]
print("Fila 1:", perfil[0].round(2), "de clase", clase)

# 2. XNN frente al kNN normal, los dos con 3 vecinos
modelos = [XNNLearner(k=3), XNNLearner("plain", k=3)]
r = CrossValidation(k=10, random_state=0)(datos, modelos)
print("AUC: XNN %.3f, kNN normal %.3f" % tuple(AUC(r)))

# 3. ¿Ayuda a un árbol aprender lo que dice el vecindario?
#    Es lo que hace Enhanced Learner
arbol = TreeLearner()
ayudado = EnhancedLearner(arbol, "labels")
v = compare(datos, [("solo", arbol), ("ayudado", ayudado)], 10)
diferencia, margen = v.difference("ayudado", "solo", 1)
cifras = v.mean("solo", 1), v.mean("ayudado", 1), margen
print("AUC: %.3f → %.3f (margen %.3f)" % cifras)

# 4. Columnas nuevas, calculadas solo con las filas de entrenamiento
modelo = TreeLearner(preprocessors=[AddNeighborhood()])(datos[::2])
print("Predice", modelo(datos[1::2])[:5].astype(int))
