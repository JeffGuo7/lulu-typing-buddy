"""透明置顶窗口 + 托盘 + 台词气泡。"""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QAction, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

from .animator import Animator
from .mood import ANIM, Mood


class PetWindow(QWidget):
    """无边框透明置顶窗口，鼠标左键拖动，右键弹菜单。"""

    def __init__(self, animator: Animator, scale: float = 1.0) -> None:
        super().__init__(None)
        self.animator = animator
        self._scale = scale
        self._pix: Optional[QPixmap] = None
        self._drag_from: Optional[QPoint] = None
        self._win_from: Optional[QPoint] = None

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setWindowTitle("水豚噜噜 · 打字搭子")

        self.animator.frameChanged.connect(self._on_frame)
        self._resize_to_cell()

    # ---------------- 尺寸
    def _resize_to_cell(self) -> None:
        w = int(self.animator.cell_w * self._scale)
        h = int(self.animator.cell_h * self._scale)
        self.setFixedSize(w, h)
        if self._pix is not None:
            self._pix = None

    def set_scale(self, scale: float) -> None:
        self._scale = scale
        self._resize_to_cell()
        self._pix = None
        self.update()

    def set_click_through(self, on: bool) -> None:
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, on)

    def move_to_bottom_right(self) -> None:
        screen = QApplication.primaryScreen().availableGeometry()
        x = screen.right() - self.width() - 24
        y = screen.bottom() - self.height() - 4
        self.move(x, y)

    def clamp_on_screen(self) -> None:
        """保证整只噜噜都在可见区域内，不会被任务栏挡住半个身子。"""
        screen = QApplication.primaryScreen().availableGeometry()
        x = min(max(self.x(), screen.left()), screen.right() - self.width())
        y = min(max(self.y(), screen.top()), screen.bottom() - self.height())
        self.move(x, y)

    # ---------------- 绘制
    def _on_frame(self, frame: QPixmap) -> None:
        if self._scale != 1.0:
            frame = frame.scaled(
                self.width(), self.height(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        self._pix = frame
        self.update()

    def paintEvent(self, _event) -> None:
        if self._pix is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.drawPixmap(0, 0, self._pix)

    # ---------------- 拖拽
    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_from = event.globalPosition().toPoint()
            self._win_from = self.pos()

    def mouseMoveEvent(self, event) -> None:
        if self._drag_from is not None and self._win_from is not None:
            delta = event.globalPosition().toPoint() - self._drag_from
            self.move(self._win_from + delta)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_from = None
        self._win_from = None


class Tray(QSystemTrayIcon):
    def __init__(self, icon: QIcon, parent: Optional[QWidget] = None) -> None:
        super().__init__(icon, parent)
        self.menu = QMenu()
        self.setContextMenu(self.menu)
        self.setToolTip("水豚噜噜 · 打字搭子")