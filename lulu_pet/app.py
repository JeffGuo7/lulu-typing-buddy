"""应用装配：监听、状态机、动画、窗口、托盘串起来。"""

from __future__ import annotations

import os
import random
import sys
import time
from pathlib import Path

from PySide6.QtCore import QObject, QPoint, QTimer
from PySide6.QtGui import QAction, QActionGroup, QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QInputDialog

from .animator import Animator
from .config import Settings
from .listener import InputListener
from .mood import ANIM, Mood, MoodEngine, pick_line
from .paths import assets_dir
from .bubble import SpeechBubble
from .mood import pick_line
from .window import PetWindow, Tray

TICK_MS = 200


class LuluApp(QObject):
    def __init__(self, app: QApplication, settings: Settings) -> None:
        super().__init__()
        self.app = app
        self.settings = settings
        self.rng = random.Random(20261211)

        art = assets_dir() / "atlas"
        self.animator = Animator(art / "lulu_atlas.webp", art / "atlas.json", self)
        self.window = PetWindow(self.animator, settings.scale)

        self.engine = MoodEngine(
            rest_every_min=settings.rest_every_min,
            idle_warn_min=settings.idle_warn_min,
            sleep_after_min=settings.sleep_after_min,
            rest_break_min=settings.rest_break_min,
            keymash_threshold=settings.keymash_threshold,
            max_lines_per_10min=settings.max_lines_per_10min,
        )
        self.listener = InputListener()
        self.listener_ok = self.listener.start()

        # 窗口定位
        if settings.position and settings.position[0] >= 0:
            self.window.move(settings.position[0], settings.position[1])
        else:
            self.window.move_to_bottom_right()
        self.window.clamp_on_screen()

        self._build_tray()

        self.engine.user_name = settings.name
        self.window.set_click_through(settings.click_through)

        self._bubble: SpeechBubble | None = None
        self._bubble_until = 0.0

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(TICK_MS)

        self.animator.play("idle", 12)

    # ---------------- 托盘
    def _build_tray(self) -> None:
        pix = QPixmap(str(assets_dir() / "atlas" / "icon.png"))
        icon = QIcon(pix) if not pix.isNull() else QIcon()
        self.tray = Tray(icon, self.window)
        m = self.tray.menu

        act_show = QAction("显示 / 隐藏", m)
        act_show.triggered.connect(lambda: self.window.setVisible(not self.window.isVisible()))
        m.addAction(act_show)

        act_name = QAction("签订契约（设置称呼）…", m)
        act_name.triggered.connect(self._set_name)
        m.addAction(act_name)

        scale_menu = m.addMenu("缩放")
        group = QActionGroup(scale_menu)
        group.setExclusive(True)
        for label, val in [("小", 0.75), ("中", 1.0), ("大", 1.35), ("特大", 1.7)]:
            a = QAction(label, scale_menu, checkable=True)
            a.setChecked(abs(self.settings.scale - val) < 0.01)
            a.triggered.connect(lambda _=False, v=val: self._set_scale(v))
            group.addAction(a)
            scale_menu.addAction(a)

        self._act_through = QAction("鼠标穿透（不挡操作）", m, checkable=True)
        self._act_through.setChecked(self.settings.click_through)
        self._act_through.triggered.connect(self._set_click_through)
        m.addAction(self._act_through)

        self._act_autostart = QAction("开机自启", m, checkable=True)
        try:
            from .autostart import is_enabled
            self._act_autostart.setChecked(is_enabled())
        except Exception:
            self._act_autostart.setEnabled(False)
        self._act_autostart.triggered.connect(self._set_autostart)
        m.addAction(self._act_autostart)

        m.addSeparator()

        act_rest = QAction("让它休息一下", m)
        act_rest.triggered.connect(lambda: self.animator.play("rest", 12, once=True))
        m.addAction(act_rest)

        m.addSeparator()
        skin_menu = m.addMenu("换皮肤")
        self._skin_group = QActionGroup(skin_menu)
        self._skin_group.setExclusive(True)
        for key, label in [("latte", "拿铁"), ("mocha", "摩卡"), ("cream", "奶油"),
                           ("night", "夜色"), ("mint", "薄荷")]:
            a = QAction(label, skin_menu, checkable=True)
            a.setChecked(self.settings.skin == key)
            a.triggered.connect(lambda _=False, k=key: self._set_skin(k))
            self._skin_group.addAction(a)
            skin_menu.addAction(a)

        act_hide = QAction("退出", m)
        act_hide.triggered.connect(self.quit)
        m.addAction(act_hide)

        self.tray.activated.connect(
            lambda reason: self.window.setVisible(not self.window.isVisible())
            if reason == self.tray.ActivationReason.Trigger else None
        )
        self.tray.show()

    def _set_name(self) -> None:
        text, ok = QInputDialog.getText(self.window, "签订契约", "希望噜噜怎么称呼你？（最多 12 字）")
        if ok:
            self.settings.name = text.strip()[:12]
            self.settings.save()
            self.engine.user_name = self.settings.name
            self.animator.play("nod", 10, once=True)
            if self.settings.name:
                self.say(f"记住啦，{self.settings.name}")

    def _set_scale(self, val: float) -> None:
        self.settings.scale = val
        self.settings.save()
        self.window.set_scale(val)
        self.window.clamp_on_screen()

    def _set_skin(self, key: str) -> None:
        """换皮肤：重新构建图集（不同配色的同一套路径），再重新加载。"""
        if key == self.settings.skin:
            return
        import subprocess
        self.settings.skin = key
        self.settings.save()
        script = Path(__file__).resolve().parent.parent / "scripts" / "build_art_svg.py"
        if script.exists():
            env = dict(os.environ, LULU_SKIN=key, QT_QPA_PLATFORM="offscreen")
            subprocess.run([sys.executable, str(script)], env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        art = assets_dir() / "atlas"
        self.animator = Animator(art / "lulu_atlas.webp", art / "atlas.json", self)
        self.animator.frameChanged.connect(self.window._on_frame)
        self.window.animator = self.animator
        self.animator.play("idle", 12)

    def _set_click_through(self, on: bool) -> None:
        self.settings.click_through = on
        self.settings.save()
        self.window.set_click_through(on)

    def _set_autostart(self, on: bool) -> None:
        self.settings.autostart = on
        self.settings.save()
        try:
            from .autostart import set_enabled
            set_enabled(on)
        except Exception:
            pass

    # ---------------- 主循环
    def _tick(self) -> None:
        for ev in self.listener.drain():
            if ev.kind == "key":
                self.engine.feed_key(ev.at)
            else:
                self.engine.feed_move(ev.at, ev.delta)

        # 鼠标在窗口上时，噜噜抬头看你
        if self.window.rect().contains(self.window.mapFromGlobal(self.window.cursor().pos())):
            if self.engine.mood not in (Mood.REST,):
                self.animator.play("look", 12)
                return

        mood = self.engine.tick()
        name, fps = ANIM[mood]
        self.animator.play(name, fps)

        for action in self.engine.take_pending():
            if action == "rest":
                self.animator.play("rest", 12, once=True)
                self.say(pick_line(self.settings.name, self.rng))
            elif action in ANIM:
                self.animator.play(action, 10, once=True)

    # ---------------- 气泡
    def say(self, text: str, hold_ms: int = 2800) -> None:
        if not text:
            return
        if self._bubble is not None:
            self._bubble.close()
            self._bubble = None
        bubble = SpeechBubble(text)
        top = self.window.pos() + QPoint(
            int((self.window.width() - bubble.width()) / 2),
            -bubble.height() + int(self.window.height() * 0.30),
        )
        bubble.show_at(top, hold_ms)
        self._bubble = bubble

    # ---------------- 收尾
    def quit(self) -> None:
        pos = self.window.pos()
        self.settings.position = [pos.x(), pos.y()]
        self.settings.save()
        self.listener.stop()
        self.tray.hide()
        self.app.quit()

    def show(self) -> None:
        self.window.show()