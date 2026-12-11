"""精灵图播放：从 WebP 图集切帧，按状态切动画，支持一次性动画。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QPixmap


class Animator(QObject):
    frameChanged = Signal(QPixmap)

    def __init__(self, atlas_path: Path, meta_path: Path, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._sheet = QPixmap(str(atlas_path))
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        self.cell_w, self.cell_h = meta["cell"]
        self.frames: dict[str, dict] = meta["frames"]
        self.bubble_top = int(meta.get("bubble_top", 64))

        self._current: Optional[str] = None
        self._index = 0
        self._one_shot: Optional[str] = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._advance)

    # ---------------- 对外
    def play(self, name: str, fps: int = 12, once: bool = False) -> None:
        if name not in self.frames:
            name = "idle"
        if once:
            self._one_shot = name
        elif self._one_shot is not None:
            # 不打断一次性动画
            return

        if name != self._current:
            self._current = name
            self._index = 0
            self._emit_frame()
        interval = max(16, int(1000 / max(1, fps)))
        if self._timer.interval() != interval:
            self._timer.setInterval(interval)
        if not self._timer.isActive():
            self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    # ---------------- 内部
    def _advance(self) -> None:
        if not self._current:
            return
        info = self.frames[self._current]
        self._index += 1
        if self._index >= info["count"]:
            if self._one_shot is not None and self._current == self._one_shot:
                # 一次性动画播完，回到待机
                self._one_shot = None
                self._current = "idle"
                self._index = 0
            else:
                self._index = 0
        self._emit_frame()

    def _emit_frame(self) -> None:
        if not self._current:
            return
        info = self.frames[self._current]
        row, count = info["row"], info["count"]
        col = min(self._index, count - 1)
        rect = self._sheet.rect().adjusted(
            col * self.cell_w, row * self.cell_h,
            -((self._sheet.width() // self.cell_w) - col - 1) * self.cell_w,
            -((self._sheet.height() // self.cell_h) - row - 1) * self.cell_h,
        )
        frame = self._sheet.copy(rect)
        self.frameChanged.emit(frame)

    @property
    def action_names(self) -> list[str]:
        return list(self.frames.keys())