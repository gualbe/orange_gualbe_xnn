# Desarrollo de orange_gualbe_xnn

## Entorno

```bash
git clone https://github.com/gualbe/orange_gualbe_xnn.git
cd orange_gualbe_xnn
python -m venv .venv && source .venv/bin/activate
pip install Orange3 PyQt5 sphinx
pip install -e .
python -m Orange.canvas
```

## Pruebas

Cada `tests/test_*.py` se ejecuta con el Python de Orange y sale con un código distinto de 0 si algo falla. En macOS,
con Orange instalado, se lanzan todas a la vez, o solo las que se nombren:

```bash
python tests/test_vecinos.py
tests/lanza.sh Orange
tests/lanza.sh Orange cifras vecinos
```

## Cabecera del README

`assets/banner.svg` sale de la descripción de `pyproject.toml` y del icono y el color de la categoría:

```bash
python3 assets/cabecera.py
```

## Workflows de ejemplo

Se describen en `assets/generar_ejemplos.py`, que los monta con los widgets reales
y los guarda en `orangecontrib/orange_gualbe_xnn/tutorials/`:

```bash
python assets/generar_ejemplos.py
```

## Ayuda de los widgets

La ayuda (F1 / icono "?") se genera con Sphinx dentro del propio paquete y debe
reconstruirse antes de empaquetar:

```bash
pip install sphinx
python -m sphinx -b html doc orangecontrib/orange_gualbe_xnn/_help/html
```

Las capturas las hace `assets/capturas_ayuda.py`, y las cifras, `assets/medir_xnn.py`,
`assets/medir_limpieza.py`, `assets/medir_mejoras.py` y `assets/medir_azar.py`. Se guardan en `tests/datos/`, y
`tests/test_cifras.py` comprueba que la ayuda dice lo mismo. Las de «Qué esperar», en el README, salen de ahí.

## Manual de usuario

El PDF (`manual/`) y la versión web (`docs/`, para GitHub Pages) salen de los mismos textos con
`manual/fuentes/generar.sh`; no se editan a mano. Con `--capturas` repite además los ejercicios con los widgets reales, y
falla si alguna cifra ha cambiado. El guion hace también un Word, del que sale el PDF y con el que se compara la web: se
queda en el equipo donde se genera, no se sube. No confundas `docs/` con `doc/`, la ayuda de los widgets.

En Orange, el manual se abre desde **Help → Add-on User Manuals** (`orangecontrib/orange_gualbe_xnn/_manuales.py`).

## Mantenimiento y publicación en PyPI

Este repositorio es la **fuente de verdad** del add-on. La publicación en
[PyPI](https://pypi.org/project/orange-gualbe-xnn/) es automática mediante
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/): al publicar una
release `vX.Y.Z` en GitHub, el workflow `.github/workflows/publish.yml` genera la
ayuda, construye el paquete, lo sube a PyPI y adjunta los ficheros a la release.
El workflow rechaza la publicación si la etiqueta no coincide con la versión de
`pyproject.toml`.
