# orange_gualbe_xnn — Extended Nearest Neighbors

Extended nearest neighbors (XNN) for Orange Data Mining: what the neighborhood of each row says about its class. Responde siempre en español de España. Esta carpeta es la de la
sesión de trabajo `xnn-mant`; la coordinadora del grupo vive en
`../orange-hub` y te manda las peticiones.

Antes de tocar widgets, ayuda o empaquetado lee
`../orange-hub/conocimiento/trampas-orange.md`.

## Identidad

- Distribución y namespace: `orange_gualbe_xnn` / `orangecontrib.orange_gualbe_xnn` (en PyPI
  normalizado como `orange-gualbe-xnn`).
- Categoría: «Extended Nearest Neighbors», color `#D64545`.
- Dependencias: `Orange3>=3.32.0`.
- Repo público https://github.com/gualbe/orange_gualbe_xnn (rama `main`, fuente de
  verdad) · PyPI https://pypi.org/project/orange-gualbe-xnn/
- Idioma de la ayuda: `en`.

## Decisiones fijadas por el usuario

Petición 2026-12-26-xnn-alta. **El diseño y los fallos comprobados de la base están en
`../orange-hub/peticiones/2026-12-26-xnn-alta.md`: léelo antes de trabajar.**

- «Crea un nuevo add-on llamado orange_gualbe_xnn. Usa de base mi repo https://github.com/gualbe/XNN2 . Puede contener errores,
  defectos y cálculos mal hechos. Crea un add-on inspirado en mi repo pero mejora, amplía y corrige todo lo que consideres, para
  que sea útil, visual, robusto y eficiente. Integrado con la misma filosofía que el resto de addons orange_gualbe.»

Por defecto, mientras el usuario no diga otra cosa (propuesto por la coordinadora):

- **Publicar (repo, push, PyPI, release, Zenodo, GitHub Pages) e instalar en las apps exige su permiso expreso, versión a
  versión.** El permiso de una versión no vale para la siguiente: hay que volver a pedirlo.
- Bilingüe EN/ES como green, fund y eqp: nombres de widgets, categoría y señales fijos en inglés; el resto, con `i18n.tr()`.
- **Autor único, el usuario.** El artículo de 2003 se cita solo como bibliografía, con sus firmantes, donde se explica el
  método. Sin correos ni otros datos personales.
- El repo base (`gualbe/XNN2`) no se modifica ni se copia: se escribe desde cero en Python.

## Reglas de este add-on

- **La clase no se cuela**: no entra en la distancia; el vecindario de una fila no la incluye a ella; lo que depende de su propia
  clase va a metas, nunca a las variables. Con clases barajadas, nada debe parecer que predice. Hay un test que lo comprueba.
- **Lo mismo al entrenar que al predecir**: escalado, huecos y nominales se aprenden en el entrenamiento y se aplican igual después.
- Cambiar las unidades de una variable, el orden de las filas o el nombre de las clases no cambia el resultado. Todo lleva semilla.
- **Honestidad**: junto a cada resultado, su referencia (kNN normal, el clasificador sin mejorar, clases barajadas). Si no mejora, se dice.
- Cada fórmula lleva su referencia bibliográfica y un test con un resultado conocido.
- Sin numba ni dependencias nuevas: numpy, scipy, scikit-learn y lo que ya traen las dos apps.

## Widgets

| Widget | Fichero / clase | Qué hace |
|---|---|---|
| Class Space | `owclassspace.py` / `OWClassSpace` | El mapa de las clases: segmento, triángulo o polígono. Selección enlazada; el perfil, en metas. |
| Neighborhood Explorer | `owneighborhoodexplorer.py` / `OWNeighborhoodExplorer` | Una fila y sus vecinos: votos, la más cercana de cada clase y la parte de cada variable. Sirve sin clase. |
| XNN | `owxnn.py` / `OWXNN` | Learner y modelo; k fijo, elegido o por fila; curva de k junto al kNN normal. |
| Row Reliability | `owrowreliability.py` / `OWRowReliability` | Tipos de fila, etiquetas sospechosas y qué apartar. Preprocessor que solo limpia el entrenamiento. |
| Neighborhood Features | `owneighborhoodfeatures.py` / `OWNeighborhoodFeatures` | Columnas del vecindario y cuánto dice cada una. Preprocessor. |
| Enhanced Learner | `owenhancedlearner.py` / `OWEnhancedLearner` | Etiquetas extendidas, columnas o pesos para cualquier Learner, comparados con él solo. |
| Class Splitter | `owclasssplitter.py` / `OWClassSplitter` | Clases partidas en zonas; el modelo contesta con las originales. |
| Subproblem Learner | `owsubproblemlearner.py` / `OWSubproblemLearner` | Un modelo por grupo y reparto suave; dice si gana al único. |
| Neighborhood Subset | `owneighborhoodsubset.py` / `OWNeighborhoodSubset` | Curva de mérito, ranking y clases barajadas. Preprocessor. |
| Support & Confidence | `owsupportconfidence.py` / `OWSupportConfidence` | Curva soporte–confianza de unos Evaluation Results. |

Piezas comunes en `widgets/`: `_base.py` (`XnnWidget`: tareas, mensajes, caja de la distancia), `_chart.py` (dibujo de puntos con
selección, formas por tipo, nombre de las filas), `_table.py` (tablas grandes con barras), `_common.py` (formatos, ajustes),
`_enhancer.py` (Learner → Learner con comparación), `_groups.py` (mapa y tabla de grupos), `_strips.py` (las tiras).

## Motor (`core/`)

- `space.py`: distancia (métrica y escalado) aprendida de las filas de entrenamiento; `shares` dice qué pone cada variable.
- `neighbors.py`: `Index` junta las filas idénticas en puntos y busca (árbol o bloques en hilos); `CACHE`, compartida.
- `profile.py`: `Study` es lo que usan los widgets: vecinos, perfil de clase (`neighbors`, `geometric`, `blended`), tipos.
- `xnn.py`: `XNNLearner`/`XNNModel`; `Training` da la curva de k dejando una fuera de verdad (sin el rastro de la fila en las
  etiquetas de sus vecinos). `reliability.py`: sospecha, reglas y `RemoveDoubtful`. `around.py`: una fila. `layout.py`: el mapa.
- `features.py`: las columnas del vecindario; las de cada fila se calculan con las otras cuatro partes de cinco (las filas
  idénticas van juntas), porque quitarse cada una a sí misma delata su clase. `enhance.py`, `split.py`,
  `subproblems.py`: los Learner; heredan de `models.Wrapped`. `zones.py`: zonas y si de verdad se ven. `subset.py`:
  búsqueda de variables. `support.py`: contestar solo si se está seguro.
- `compare.py`: modelos con las mismas particiones y varianza corregida; es lo que dice «ayuda» o «no hay diferencia clara».
- Los empates se reparten: el resultado no depende del orden de las filas.
- Orange da por iguales dos nominales con los valores en otro orden y no los convierte: `models.Wrapped` sí.

## Workflows de ejemplo

Al menos tres, en `orangecontrib/orange_gualbe_xnn/tutorials/` (Help → Example Workflows).
Se describen en `assets/generar_ejemplos.py` y se generan con el Python de Orange.app.
`tests/test_ejemplos.py` los abre y contrasta lo que dicen las notas: si cambia un
widget o sus ajustes, hay que regenerarlos. El generador fija todos los ajustes (`completa`): al cerrar un widget, Orange
deja los suyos como valores de partida del siguiente, y los de un ejemplo pasarían a los demás.

Las cifras de la ayuda salen de `assets/medir_xnn.py`, `medir_limpieza.py`, `medir_mejoras.py` y `medir_azar.py`, que las
guardan en `tests/datos/`; `tests/test_cifras.py` comprueba que coinciden. `tests/lanza.sh [Orange|Orange-Gualbe]` lanza los tests en paralelo.

## Manual de usuario

En español: `manual/` (PDF) y `docs/` (web, para GitHub Pages: https://gualbe.github.io/orange_gualbe_xnn/). El Word del que
sale el PDF se queda en el equipo (`*.docx`, en `.gitignore`): no se sube ni se enlaza. No se
editan a mano: los rehace `manual/fuentes/generar.sh`, y con `--capturas` repite los ejercicios con los widgets reales y
falla si una cifra ya no es la de `cifras.json`.

- Textos: `generar_manual.py` (capítulos 1 a 3), `widgets_texto.py` (4), `ejercicios_texto.py` (5) y `lectura_texto.py`
  (6 a 9 y apéndices). `[[clave]]` es una cifra de `cifras.json`; las `m_…`, de `tests/datos/`.
- `web/` es común a los add-ons y se cambia en fs.
- Si cambia un widget, su ayuda, un ejemplo, una medida o la versión, hay que rehacer el manual.

En Orange se abre desde Help → Add-on User Manuals (`_manuales.py`; norma, en `../orange-hub/conocimiento/presentacion.md`).
`README.md` es para quien usa el add-on, en inglés y español; cómo se construye y se publica está en `DESARROLLO.md`.

## Pruebas

```bash
../orange-hub/scripts/probar.sh .            # humo + tests/test_*.py + ayuda + paquete
../orange-hub/scripts/probar.sh . --rapido   # solo humo y tests, en Orange.app
```

Cada `tests/test_*.py` es un script ejecutable con el Python de Orange que sale con
código distinto de 0 si algo falla.

## Ficheros comunes con los otros add-ons

Iguales en todos salvo el nombre del paquete: `.github/workflows/publish.yml`,
`.gitignore`, `LICENSE`, `assets/ejemplos_lienzo.py`, `assets/cabecera.py`, `_manuales.py`,
`tests/test_manuales.py`, `manual/fuentes/web/`,
`tests/comprobar_wheel_ejemplos.py`, `doc/conf.py` (salvo idioma y estáticos), la estructura de
`pyproject.toml` y la cabecera de `widgets/__init__.py` (`WIDGET_HELP_PATH`). Si un
cambio toca uno de ellos, dilo en el informe a la coordinadora.

Licencia y autoría: cada `.py` nuevo lleva la cabecera SPDX y de copyright de los
demás; `NOTICE` (términos adicionales del art. 7 de la GPL-3) y `CITATION.cff` se
mantienen al día, y `NOTICE` recoge cualquier componente o código de terceros.
`../orange-hub/scripts/comparar.sh <ruta>` muestra cuánto difiere.

## Cierre obligatorio de cada mantenimiento

Skill `orange-release`. En resumen: pruebas en verde → `version` en
`pyproject.toml` (parche para correcciones, menor para funciones nuevas) →
sección `## X.Y.Z (AAAA-MM-DD)` en `CHANGELOG.md` → si cambia un widget, su ayuda y
el README → commit en `main` («Descripción (X.Y.Z)») →
`../orange-hub/scripts/publicar.sh .` (push, release `vX.Y.Z`, CI a PyPI e
instalación en Orange.app y Orange-Gualbe.app). Los cambios que solo afectan al
repo no necesitan versión nueva.

## Pendientes conocidos

- Probado solo en macOS.
