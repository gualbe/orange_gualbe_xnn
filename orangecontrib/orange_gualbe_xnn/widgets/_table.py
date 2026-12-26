# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""Tablas de solo lectura para muchas filas, con barras en las celdas y colores de clase."""
import numpy as np
from AnyQt.QtCore import QAbstractTableModel, QItemSelectionModel, QModelIndex, QRectF, Qt, pyqtSignal
from AnyQt.QtGui import QColor
from AnyQt.QtWidgets import (QAbstractItemView, QHeaderView, QStyledItemDelegate, QTableView)

BAR, INK = Qt.ItemDataRole.UserRole + 1, Qt.ItemDataRole.UserRole + 2


#: ancho que le queda como poco a una columna de texto
LEAST = 56


class Column:
    """``text(fila)`` da lo que se lee; ``bar(fila)``, si la hay, de 0 a 1 lo que ocupa la barra;
    ``ink(fila)``, el color de su punto o de la barra; ``key``, por lo que se ordena."""

    def __init__(self, title, text, key=None, bar=None, ink=None, right=False, tip=None, check=None):
        self.title, self.text, self.key, self.bar, self.ink = title, text, key, bar, ink
        self.right, self.tip, self.check = right, tip, check


class Model(QAbstractTableModel):
    checked = pyqtSignal(int, bool)             # fila del modelo de partida y marca

    def __init__(self, parent=None):
        super().__init__(parent)
        self.columns, self.order, self.sorting = [], np.zeros(0, int), None

    def show(self, columns, n):
        self.beginResetModel()
        self.columns, self.order = columns, np.arange(n)
        if self.sorting and self.sorting[0] < len(columns):
            self._sort(*self.sorting)
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.order)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.columns)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        c, i = self.columns[index.column()], int(self.order[index.row()])
        if role == Qt.ItemDataRole.DisplayRole:
            return c.text(i)
        if role == Qt.ItemDataRole.ToolTipRole:
            return c.tip(i) if c.tip else c.text(i)
        if role == BAR:
            return None if c.bar is None else float(c.bar(i))
        if role == INK:
            return None if c.ink is None else c.ink(i)
        if role == Qt.ItemDataRole.CheckStateRole and c.check is not None:
            return Qt.CheckState.Checked if c.check(i) else Qt.CheckState.Unchecked
        if role == Qt.ItemDataRole.TextAlignmentRole and c.right:
            return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return None

    def flags(self, index):
        out = super().flags(index)
        if index.isValid() and self.columns[index.column()].check is not None:
            out |= Qt.ItemFlag.ItemIsUserCheckable
        return out

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if role != Qt.ItemDataRole.CheckStateRole or not index.isValid():
            return False
        self.checked.emit(int(self.order[index.row()]),
                          Qt.CheckState(value) == Qt.CheckState.Checked)
        return True

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role in (Qt.ItemDataRole.DisplayRole,
                                                                 Qt.ItemDataRole.ToolTipRole):
            return self.columns[section].title
        return None

    def sort(self, column, order=Qt.SortOrder.AscendingOrder):
        self.layoutAboutToBeChanged.emit()
        self.sorting = column, order
        self._sort(column, order)
        self.layoutChanged.emit()

    def _sort(self, column, order):
        c = self.columns[column] if 0 <= column < len(self.columns) else None
        n = len(self.order)
        if c is None or c.key is None:
            self.order = np.arange(n)
            return
        keys = np.asarray([c.key(i) for i in range(n)])
        _, rank = np.unique(keys, return_inverse=True) if n else (0, np.zeros(0, int))
        self.order = np.argsort(-rank if order == Qt.SortOrder.DescendingOrder else rank, kind="stable")


def whole(text):
    """Una enumeración, para que solo salte de línea en las comas: «sexo = mujer, edad ↑»."""
    return ", ".join("\u00a0".join(p.rsplit(" ", 1) if len(p) > 14 else p.split(" ")) for p in text.split(", "))


class Painter(QStyledItemDelegate):
    """Pinta la barra detrás del número y el punto de color delante del texto."""

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        if option.widget is not None and option.widget.wrap:
            option.text = whole(option.text)
        ink, bar = index.data(INK), index.data(BAR)
        if ink is not None and bar is None:
            option.text = "      " + option.text

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        if option.widget is not None and option.widget.wrap:
            size.setHeight(size.height() + 8)       # que se vea dónde acaba una fila
        return size

    def paint(self, painter, option, index):
        ink, bar = index.data(INK), index.data(BAR)
        super().paint(painter, option, index)
        if ink is None:
            return
        r = QRectF(option.rect)
        painter.save()
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        color = QColor(ink)
        if bar is None:
            painter.setBrush(color)
            painter.drawEllipse(QRectF(r.left() + 7, r.center().y() - 4, 8, 8))
        elif bar > 0:
            color.setAlpha(110)
            painter.setBrush(color)
            painter.drawRect(QRectF(r.left() + 2, r.top() + 4, (r.width() - 4) * min(bar, 1),
                                    r.height() - 8))
        painter.restore()


class Table(QTableView):
    """``pointed``: fila de los datos que se pulsa o a la que se llega con las flechas. ``wrap``: los
    textos que no caben siguen en otra línea; para tablas de pocas filas."""
    pointed = pyqtSignal(int)

    def __init__(self, sortable=False, many=False, wrap=False):
        super().__init__()
        self.wrap = wrap
        self.rows = Model(self)
        self.setModel(self.rows)
        self.setItemDelegate(Painter(self))
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection if many else
                              QAbstractItemView.SelectionMode.SingleSelection)
        self.setShowGrid(False)
        self.setAlternatingRowColors(True)
        self.setWordWrap(wrap)
        # lo que distingue dos nombres largos suele estar en una punta
        self.setTextElideMode(Qt.TextElideMode.ElideRight if wrap else Qt.TextElideMode.ElideMiddle)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(self.fontMetrics().height() + 9)
        head = self.horizontalHeader()
        head.setHighlightSections(False)
        head.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        head.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        head.setStretchLastSection(True)
        if sortable:
            head.setSortIndicator(-1, Qt.SortOrder.DescendingOrder)
            self.setSortingEnabled(True)
        self.selectionModel().currentRowChanged.connect(self._current)
        self.horizontalHeader().sectionResized.connect(self._resized)
        self._filling = self._fitting = False
        # ancho que pide cada columna, con su cabecera y sin ella; vacío si las mueve el usuario
        self._natural, self._tight = [], []

    def fill(self, columns, n):
        self._filling = True
        fresh = len(columns) != self.horizontalHeader().count()
        self.rows.show(columns, n)
        self._filling = False
        if fresh or self.wrap or not getattr(self, "_measured", False):
            self._measure(n)

    def _measure(self, n):
        self._measured = n > 0
        fm = self.fontMetrics()
        self._natural, self._tight = [], []
        for c in self.rows.columns:
            wide = [fm.horizontalAdvance(str(c.text(i))) + (36 if c.ink and not c.bar else 0)
                    for i in range(min(n, 60))]
            self._tight.append(int(min(max(wide, default=0) + 18, 190)))
            wide.append(fm.horizontalAdvance(c.title) + (14 if self.isSortingEnabled() else 0))
            self._natural.append(int(min(max(wide) + 18 + (20 if c.check else 0), 190)))
        self._fit()

    def _fit(self):
        """Si no caben, ceden las columnas de texto, para que las barras no queden fuera: primero el
        hueco que solo pide la cabecera y luego las más anchas."""
        wide = list(self._natural)
        if len(wide) != len(self.rows.columns):
            return
        gives = [j for j, c in enumerate(self.rows.columns) if c.bar is None and c.check is None]
        spare = sum(wide) - self.viewport().width()
        for floor in (self._tight, [0] * len(wide)):
            while spare > 0 and gives:
                j = max(gives, key=lambda j: wide[j] - max(floor[j], LEAST))
                if wide[j] <= max(floor[j], LEAST):
                    break
                wide[j] -= 2
                spare -= 2
        self._fitting = True
        for j, w in enumerate(wide):
            self.setColumnWidth(j, w)
        self._fitting = False
        if self.wrap:
            self.resizeRowsToContents()

    def _resized(self, j, *_):
        if not self._fitting and j < len(self._natural) - 1 and self.isVisible() and not self._filling:
            self._natural = []
        if self.wrap and not self._fitting and not self._filling:
            self.resizeRowsToContents()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit()

    def _current(self, now, _):
        if not self._filling and now.isValid():
            self.pointed.emit(int(self.rows.order[now.row()]))

    def go_to(self, i):
        """Pone encima la fila ``i`` de los datos, sin avisar."""
        at = np.flatnonzero(self.rows.order == i)
        self._filling = True
        if len(at):
            index = self.rows.index(int(at[0]), 0)
            self.selectionModel().setCurrentIndex(
                index, QItemSelectionModel.SelectionFlag.ClearAndSelect
                | QItemSelectionModel.SelectionFlag.Rows)
            self.scrollTo(index)
        else:
            self.clearSelection()
        self._filling = False

    def chosen(self):
        return np.array(sorted(int(self.rows.order[i.row()])
                               for i in self.selectionModel().selectedRows()), int)


__all__ = ["Column", "Table"]
