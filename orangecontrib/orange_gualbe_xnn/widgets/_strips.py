# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_xnn. See the LICENSE and NOTICE files for details.
"""La comparación de varios modelos: un renglón por modelo, con un punto por partición."""
import numpy as np
from AnyQt.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from AnyQt.QtGui import QColor, QPainter, QPen
from AnyQt.QtWidgets import QHBoxLayout, QToolTip, QVBoxLayout, QWidget

from ..i18n import tr
from ._common import BLUE, GREY, RED, Note, dark_ink, esc, num, percent, short

GREEN = "#3B8F5A"
MEASURE_NAMES = {"accuracy": "Accuracy", "auc": "AUC", "brier": "Error of the probabilities (Brier)",
                 "rmse": "Error (RMSE)", "mae": "Mean absolute error"}


def said(measure, value):
    """Una medida, escrita."""
    if measure == "accuracy":
        return percent(value, 1)
    return num(value, 3) if measure in ("auc", "brier") else short(value)


class Strips(QWidget):
    """``picked``: la clave del renglón que se pulsa."""
    picked = pyqtSignal(object)
    HIGH, TOP = 38, 20

    def __init__(self):
        super().__init__()
        self.lines, self.versus, self.at, self.base, self.mine = [], None, 0, None, None
        self.setMouseTracking(True)
        self.pickable = False

    def show_versus(self, versus, lines, at, base, mine):
        """``lines``: pares (clave, nombre); ``at``: qué medida; ``mine``: el renglón destacado."""
        self.versus, self.lines, self.at, self.base, self.mine = versus, lines, at, base, mine
        self.setMinimumHeight(self.TOP + self.HIGH * len(lines) + 20 if versus is not None else 0)
        self.updateGeometry()
        self.update()

    def sizeHint(self):
        return QSize(420, self.minimumHeight())

    def _range(self):
        v = self.versus
        all_ = np.concatenate([v.scores[k][:, self.at] for k, _ in self.lines])
        all_ = np.r_[all_, v.mean(None, self.at)]
        all_ = all_[np.isfinite(all_)]
        if not len(all_):
            return 0., 1.
        low, high = all_.min(), all_.max()
        gap = (high - low) or abs(high) or 1
        most = 1. if v.measures[self.at][0] in ("accuracy", "auc") else np.inf
        return max(low - .04 * gap, 0.), min(high + .04 * gap, most)

    def _place(self):
        fm = self.fontMetrics()
        left = min(max(fm.horizontalAdvance(n) for _, n in self.lines) + 26, self.width() * 2 // 5)
        right = max(fm.horizontalAdvance(t) for t in (tr("better"), tr("worse"), tr("about the same"), "–")) \
            + fm.horizontalAdvance("00,0 %") + 28
        return left, max(self.width() - left - right, 40)

    def paintEvent(self, _):
        v = self.versus
        if v is None or not self.lines:
            return
        p = QPainter(self)
        p.setRenderHint(p.RenderHint.Antialiasing)
        left, wide = self._place()
        low, high = self._range()
        name = v.measures[self.at][0]
        ink, fm = dark_ink(self), self.fontMetrics()

        def x(value):
            return left + wide * (value - low) / (high - low)
        bottom = self.TOP + self.HIGH * len(self.lines)
        dull = v.mean(None, self.at)
        for value, color in ((dull, GREY), (v.mean(self.base, self.at), BLUE)):
            if np.isfinite(value):
                p.setPen(QPen(QColor(color), 1.3, Qt.PenStyle.DashLine))
                p.drawLine(QPointF(x(value), self.TOP - 4), QPointF(x(value), bottom))
        p.setPen(QColor(GREY))
        for value, flag in ((low, Qt.AlignmentFlag.AlignLeft), (high, Qt.AlignmentFlag.AlignRight)):
            p.drawText(QRectF(left, 0, wide, self.TOP - 4), flag, said(name, value))
        for i, (key, title) in enumerate(self.lines):
            top = self.TOP + i * self.HIGH
            mine = key == self.mine
            if mine:
                back = dark_ink(self, 18)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(back)
                p.drawRoundedRect(QRectF(0, top + 1, self.width(), self.HIGH - 2), 4, 4)
            font = p.font()
            font.setBold(mine)
            p.setFont(font)
            p.setPen(ink)
            p.drawText(QRectF(6, top, left - 14, self.HIGH), Qt.AlignmentFlag.AlignVCenter,
                       p.fontMetrics().elidedText(title, Qt.TextElideMode.ElideRight, left - 14))
            middle = top + self.HIGH / 2
            p.setPen(QPen(dark_ink(self, 40), 1))
            p.drawLine(QPointF(left, middle), QPointF(left + wide, middle))
            if key in v.errors:
                p.setPen(QColor(RED))
                p.drawText(QRectF(left + 6, top, wide, self.HIGH), Qt.AlignmentFlag.AlignVCenter,
                           tr("it failed"))
                continue
            color = QColor(BLUE if key == self.base else RED)
            each = v.scores[key][:, self.at]
            soft = QColor(color)
            soft.setAlpha(90)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(soft)
            for value in each[np.isfinite(each)]:
                p.drawEllipse(QPointF(x(value), middle), 3.2, 3.2)
            mean = v.mean(key, self.at)
            if not np.isfinite(mean):
                continue
            p.setBrush(color)
            p.drawEllipse(QPointF(x(mean), middle), 6, 6)
            at = left + wide + 10
            p.setPen(ink)
            p.drawText(QRectF(at, top, 80, self.HIGH), Qt.AlignmentFlag.AlignVCenter, said(name, mean))
            if key != self.base and self.base not in v.errors:
                way = v.verdict(key, self.base, self.at)
                p.setPen(QColor({1: GREEN, -1: RED, 0: GREY}[way]))
                p.drawText(QRectF(at + fm.horizontalAdvance("00,0 %") + 10, top, 200, self.HIGH),
                           Qt.AlignmentFlag.AlignVCenter,
                           tr({1: "better", -1: "worse", 0: "about the same"}[way]))
        p.end()

    def _line(self, ev):
        at = ev.position() if hasattr(ev, "position") else ev.pos()
        i = int((at.y() - self.TOP) // self.HIGH)
        return (i if self.versus is not None and 0 <= i < len(self.lines) else -1), at

    def mousePressEvent(self, ev):
        i, _ = self._line(ev)
        if i >= 0 and self.pickable:
            self.picked.emit(self.lines[i][0])

    def mouseMoveEvent(self, ev):
        i, at = self._line(ev)
        if i < 0:
            QToolTip.hideText()
            return
        key, title = self.lines[i]
        v, out = self.versus, ["<b>%s</b>" % esc(title)]
        if key in v.errors:
            out.append(esc(v.errors[key]))
        else:
            out += ["%s: %s" % (tr(MEASURE_NAMES[m]), said(m, v.mean(key, j)))
                    for j, (m, _) in enumerate(v.measures)]
        QToolTip.showText(self.mapToGlobal(at.toPoint() if hasattr(at, "toPoint") else at), "<br>".join(out), self)


class VersusBox(QWidget):
    """Las tiras con su título, la medida que se mira y lo que dicen."""

    def __init__(self, combo):
        super().__init__()
        self.combo, self.title, self.text, self.strips = combo, Note(), Note(), Strips()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(3)
        line = QHBoxLayout()
        line.addWidget(self.title, 1)
        line.addWidget(combo)
        lay.addLayout(line)
        lay.addWidget(self.strips)
        lay.addWidget(self.text)
        lay.addStretch(1)

    def legend(self):
        return tr("Each small dot is one part of the data, predicted by a model trained with the rest; the "
                  "big one is their mean. Dashed: blue, the model alone; grey, always the same answer.")


__all__ = ["MEASURE_NAMES", "Strips", "VersusBox", "said"]
