"""台词气泡：不是画进精灵图里的，是运行时叠的一层真窗口。

这样做的好处：
- 台词能改（签订契约后喊你的名字），不用重新出图
- 中文字体用系统字体，不会糊
- 气泡能单独淡入淡出，不跟角色帧同步
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget


class SpeechBubble(QWidget):
    """一个无边框、透明、置顶的橘子气泡。"""

    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.text = text
        self._alpha = 0.0
        self._fading_out = False

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowTransparentForInput
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        self._font = QFont("Microsoft YaHei", 11, QFont.Weight.DemiBold)
        fm = QFontMetrics(self._font)
        pad_x, pad_y, tail = 18, 10, 12
        w = max(96, fm.horizontalAdvance(text) + pad_x * 2)
        h = fm.height() + pad_y * 2 + tail
        self._pad_x, self._pad_y, self._tail = pad_x, pad_y, tail
        self.resize(w, h)

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

    # ---------------- 动画
    def show_at(self, anchor: QPoint, hold_ms: int = 2600) -> None:
        self.move(anchor)
        self.show()
        self.raise_()
        self._alpha = 0.0
        self._fading_out = False
        self._timer.start()
        QTimer.singleShot(hold_ms, self.fade_out)

    def fade_out(self) -> None:
        self._fading_out = True

    def _tick(self) -> None:
        step = 0.14
        if self._fading_out:
            self._alpha -= step
            if self._alpha <= 0.0:
                self._alpha = 0.0
                self._timer.stop()
                self.close()
                return
        else:
            self._alpha = min(1.0, self._alpha + step)
        self.update()

    # ---------------- 绘制
    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setOpacity(self._alpha)

        w, h = self.width(), self.height()
        body = QRectF(1, 1, w - 2, h - self._tail - 2)

        path = QPainterPath()
        path.addRoundedRect(body, 18, 18)
        # 小尾巴
        tx = w * 0.52
        tail = QPainterPath()
        tail.moveTo(tx - 10, body.bottom() - 2)
        tail.quadTo(tx - 2, body.bottom() + self._tail + 2, tx + 12, body.bottom() - 2)
        tail.closeSubpath()
        path = path.united(tail)

        p.setPen(QPen(QColor(232, 134, 43, 170), 2))
        p.setBrush(QColor(255, 253, 247, 246))
        p.drawPath(path)

        p.setPen(QColor(43, 29, 20))
        p.setFont(self._font)
        p.drawText(body, Qt.AlignmentFlag.AlignCenter, self.text)