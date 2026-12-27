# Cambios

Cada versión se publica a la vez en GitHub (release `vX.Y.Z`) y en
[PyPI](https://pypi.org/project/orange-gualbe-xnn/).

## 0.2.0 (2026-12-27)

- Nuevo: el manual de usuario se abre desde Orange, en **Help → Add-on User Manuals → Extended Nearest Neighbors**. En ese
  submenú aparecen los manuales de todos los add-ons `orange_gualbe` instalados que ya incluyan esta novedad.
- La página del add-on en GitHub y en PyPI tiene las mismas secciones en inglés y en español.
- El manual se publica en PDF y en la web; ya no en Word.
- Los diez widgets no cambian: no hay que repetir nada.

## 0.1.0 (2026-12-27)

Primera versión. Add-on para [Orange Data Mining](https://orangedatamining.com/) que mira las filas más parecidas a cada
una, su vecindario, y lo usa para dibujar las clases, revisar las filas dudosas y ayudar a otros modelos.

**No promete más de lo que da.** Medido en 15 conjuntos de datos, XNN ordena mejor las filas que el kNN normal cuando hay
pocos vecinos, pero no acierta más; las etiquetas extendidas mejoran a un árbol solo, un modelo por grupo mejora también a
un bosque, y los pesos no ayudan a ningún modelo. Cada widget enseña su referencia y dice cuándo no hay mejora.

Son diez widgets, en la categoría **Extended Nearest Neighbors**, con la interfaz y la ayuda en inglés y en español:

- **Class Space**: el mapa de las clases. Una línea con dos, un triángulo con tres y, con más, un corro o una clase
  frente a su rival y el resto, diciendo qué parte de las diferencias se ve. Selección enlazada y perfil al señalar.
- **Neighborhood Explorer**: una fila, sus vecinos, la más cercana de cada clase y qué pone cada variable en la
  distancia. También sin clase, con clase numérica y con filas de otra tabla.
- **XNN**: vecinos que votan con su etiqueta, con su vecindario o con lo cerca que está cada clase; k fijo, elegido o
  propio de cada fila, y la curva de k junto al kNN normal.
- **Row Reliability**: filas seguras, de frontera, raras y aisladas, y etiquetas que parecen erróneas, para revisarlas y
  decidir. Con un Preprocessor que solo limpia el entrenamiento.
- **Neighborhood Features**: lo que dicen los vecinos, como variables para cualquier modelo. Las de cada fila se
  calculan con las filas de otras cuatro partes de cinco, para que apenas delaten su clase aunque haya filas repetidas o casi iguales.
- **Enhanced Learner**: un Learner ayudado con etiquetas extendidas, columnas o pesos, comparado con el modelo solo.
- **Class Splitter**: las clases, partidas en zonas de diez filas o más para aprenderlas y juntas otra vez al contestar.
- **Subproblem Learner**: un modelo por grupo de filas y un reparto suave entre ellos.
- **Neighborhood Subset**: las variables que les bastan a los vecinos, y si podrían haber salido por azar.
- **Support & Confidence**: cuánto se acierta si solo se contesta cuando se está seguro, con cualquier modelo.
- Una sola tabla de vecinos, compartida entre los widgets: 20.000 filas con 30 variables, en un segundo.
- Seis workflows de ejemplo.
- [Manual de usuario](https://gualbe.github.io/orange_gualbe_xnn/) en español, también en PDF y Word: las ideas necesarias, los
  widgets control a control, cuándo ayuda cada uno y cuándo no, y once ejercicios con sus soluciones.

Se ha probado en macOS, con Orange 3.40 (Python 3.11) y 3.41 (Python 3.12). En Windows, en Linux y con versiones
anteriores de Orange no se ha probado: si algo falla, cuéntalo en
[Issues](https://github.com/gualbe/orange_gualbe_xnn/issues).
