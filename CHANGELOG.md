# Cambios

Cada versión se publica a la vez en GitHub (release `vX.Y.Z`) y en
[PyPI](https://pypi.org/project/orange-gualbe-xnn/).

## 0.1.0 (sin publicar)

Primera versión: cuatro widgets, con la interfaz y la ayuda en inglés y en español.

- **Class Space**: el mapa de las clases. Una línea con dos, un triángulo con tres y, con más, un corro o una clase
  frente a su rival y el resto, diciendo qué parte de las diferencias se ve. Selección enlazada y perfil al señalar.
- **Neighborhood Explorer**: una fila, sus vecinos, la más cercana de cada clase y qué pone cada variable en la
  distancia. También sin clase, con clase numérica y con filas de otra tabla.
- **XNN**: vecinos que votan con su etiqueta, con su vecindario o con lo cerca que está cada clase; k fijo, elegido o
  propio de cada fila, y la curva de k junto al kNN normal.
- **Row Reliability**: filas seguras, de frontera, raras y aisladas, y etiquetas que parecen erróneas, para revisarlas y
  decidir. Con un Preprocessor que solo limpia el entrenamiento.
- Una sola tabla de vecinos, compartida entre los widgets: 20.000 filas con 30 variables, en un segundo.
- Tres workflows de ejemplo.
