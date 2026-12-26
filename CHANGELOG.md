# Cambios

Cada versión se publica a la vez en GitHub (release `vX.Y.Z`) y en
[PyPI](https://pypi.org/project/orange-gualbe-xnn/).

## 0.1.0 (sin publicar)

Primera versión: diez widgets, con la interfaz y la ayuda en inglés y en español.

- **Class Space**: el mapa de las clases. Una línea con dos, un triángulo con tres y, con más, un corro o una clase
  frente a su rival y el resto, diciendo qué parte de las diferencias se ve. Selección enlazada y perfil al señalar.
- **Neighborhood Explorer**: una fila, sus vecinos, la más cercana de cada clase y qué pone cada variable en la
  distancia. También sin clase, con clase numérica y con filas de otra tabla.
- **XNN**: vecinos que votan con su etiqueta, con su vecindario o con lo cerca que está cada clase; k fijo, elegido o
  propio de cada fila, y la curva de k junto al kNN normal.
- **Row Reliability**: filas seguras, de frontera, raras y aisladas, y etiquetas que parecen erróneas, para revisarlas y
  decidir. Con un Preprocessor que solo limpia el entrenamiento.
- **Neighborhood Features**: lo que dicen los vecinos, como variables para cualquier modelo. Las de cada fila se
  calculan con las filas de otras cuatro partes de cinco: ni con filas repetidas o casi iguales se delata su clase.
- **Enhanced Learner**: un Learner ayudado con etiquetas extendidas, columnas o pesos, comparado con el modelo solo.
- **Class Splitter**: las clases, partidas en zonas de diez filas o más para aprenderlas y juntas otra vez al contestar.
- **Subproblem Learner**: un modelo por grupo de filas y un reparto suave entre ellos.
- **Neighborhood Subset**: las variables que les bastan a los vecinos, y si podrían haber salido por azar.
- **Support & Confidence**: cuánto se acierta si solo se contesta cuando se está seguro, con cualquier modelo.
- Una sola tabla de vecinos, compartida entre los widgets: 20.000 filas con 30 variables, en un segundo.
- Seis workflows de ejemplo.
- [Manual de usuario](https://gualbe.github.io/orange_gualbe_xnn/) en español, también en PDF y Word: las ideas necesarias, los
  widgets control a control, cuándo ayuda cada uno y cuándo no, y once ejercicios con sus soluciones.
