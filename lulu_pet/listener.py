"""键盘与鼠标监听。

设计红线：只统计「按了几次 / 有多久没按」，从不记录按了什么键。

Windows 下用 pynput 的 win32 后端（底层是 Raw Input + 低级钩子），
macOS / Linux 自动切换到对应后端。监听线程只往队列里塞事件，
不碰界面，避免阻塞输入。
"""

from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass
from typing import Optional

EV_KEY = "key"
EV_MOVE = "move"


@dataclass
class InputEvent:
    kind: str       # "key" | "move"
    at: float
    # 鼠标移动的距离（像素），不是坐标
    delta: float = 0.0


class InputListener:
    """后台线程监听输入，只吐 InputEvent，不保存按键内容。"""

    def __init__(self) -> None:
        self.events: "queue.Queue[InputEvent]" = queue.Queue()
        self._keyboard = None
        self._mouse = None
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._last_pos: Optional[tuple[int, int]] = None
        self.available = False
        self.error: Optional[str] = None

    # ---------------- 生命周期
    def start(self) -> bool:
        try:
            from pynput import keyboard, mouse
        except Exception as exc:  # pragma: no cover - 环境相关
            self.error = f"pynput 不可用: {exc}"
            return False

        self._running = True
        import threading as _threading
        try:
            self._keyboard = keyboard.Listener(on_press=self._on_press)
            self._mouse = mouse.Listener(on_move=self._on_move)
            # 监听器自己起线程，不要抢占调用线程（否则界面永远等不到事件）
            self._keyboard.start()
            self._mouse.start()
            self._thread = _threading.Thread(target=self._joiner, daemon=True)
            self._thread.start()
            self.available = True
            return True
        except Exception as exc:  # pragma: no cover
            self.error = f"监听启动失败: {exc}"
            return False

    def _joiner(self) -> None:
        """等监听线程自然结束；不调用 join()，避免阻塞 Qt 主线程。"""
        while self._running:
            if self._keyboard is not None and not self._keyboard.is_alive():
                break
            time.sleep(0.5)

    def stop(self) -> None:
        self._running = False
        for listener in (self._keyboard, self._mouse):
            try:
                if listener is not None:
                    listener.stop()
            except Exception:
                pass

    # ---------------- 回调（只留时间与距离）
    def _on_press(self, _key) -> None:
        if self._running:
            self.events.put(InputEvent(EV_KEY, time.monotonic()))

    def _on_move(self, x, y) -> None:
        if not self._running:
            return
        if self._last_pos is None:
            self._last_pos = (x, y)
            return
        dx = x - self._last_pos[0]
        dy = y - self._last_pos[1]
        self._last_pos = (x, y)
        d = (dx * dx + dy * dy) ** 0.5
        if d > 1.0:
            self.events.put(InputEvent(EV_MOVE, time.monotonic(), d))

    # ---------------- 取事件
    def drain(self) -> list[InputEvent]:
        out = []
        while True:
            try:
                out.append(self.events.get_nowait())
            except queue.Empty:
                break
        return out