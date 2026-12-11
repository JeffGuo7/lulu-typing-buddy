"""状态机：把「按键节奏」翻译成「噜噜的情绪」。

只看三样东西：按键次数、按键间隔、鼠标移动距离。
任何时候都不接触按键内容，也不存键盘历史。
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Mood(str, Enum):
    IDLE = "idle"
    TYPING = "type"
    KEYMASH = "keymash"
    LOOK = "look"
    NOD = "nod"
    REST = "rest"
    SLEEP = "sleep"


# 每个状态对应的动画名与帧率
ANIM = {
    Mood.IDLE: ("idle", 12),
    Mood.TYPING: ("type", 10),
    Mood.KEYMASH: ("keymash", 14),
    Mood.LOOK: ("look", 12),
    Mood.NOD: ("nod", 10),
    Mood.REST: ("rest", 12),
    Mood.SLEEP: ("sleep", 8),
}


@dataclass
class MoodEngine:
    rest_every_min: int = 25
    idle_warn_min: int = 5
    sleep_after_min: int = 30
    rest_break_min: int = 5
    keymash_threshold: int = 45
    max_lines_per_10min: int = 3

    # 运行时
    now: float = field(default_factory=time.monotonic)
    last_key: float = field(default_factory=time.monotonic)
    typing_since: Optional[float] = None   # 本次坐姿会话起点；None = 尚未落座
    keys_in_window: list[float] = field(default_factory=list)
    last_rest_prompt: float = 0.0
    last_idle_prompt: float = 0.0
    line_times: list[float] = field(default_factory=list)
    mood: Mood = Mood.IDLE
    user_name: str = ""    # 契约称呼，仅用于拼台词
    # 事件队列：状态机要求界面播放什么，由界面消费
    pending: list[str] = field(default_factory=list)
    last_line: str = ""

    # ---------------- 输入
    def feed_key(self, at: float) -> None:
        self.last_key = at
        self.keys_in_window = [t for t in self.keys_in_window if at - t <= 10.0]
        self.keys_in_window.append(at)
        # 用 None 判断「还没落座」：0.0 是合法时间戳（monotonic 起点）
        if self.typing_since is None:
            self.typing_since = at

    def feed_move(self, at: float, delta: float) -> None:
        # 轻微晃鼠标不算活跃，快速晃动才算
        if delta > 60:
            self.last_key = at

    # ---------------- 节奏
    def kpm(self) -> int:
        """最近 10 秒的平均 KPM（仅用于显示，不落盘）。"""
        return len(self.keys_in_window) * 6

    def _can_speak(self, at: float) -> bool:
        self.line_times = [t for t in self.line_times if at - t <= 600]
        return len(self.line_times) < self.max_lines_per_10min

    def _speak(self, at: float, anim: str) -> None:
        if not self._can_speak(at):
            return
        self.line_times.append(at)
        self.pending.append(anim)
        self.last_line = pick_line(self.user_name)   # 预留给气泡展示

    # ---------------- 主循环
    def tick(self, at: Optional[float] = None) -> Mood:
        at = at if at is not None else time.monotonic()
        self.keys_in_window = [t for t in self.keys_in_window if at - t <= 10.0]
        busy_typing = len(self.keys_in_window) >= 2
        since_key = at - self.last_key

        # 0. 清掉过时的一次性请求
        if since_key >= 12 and "nod" in self.pending:
            self.pending = [p for p in self.pending if p != "nod"]
        # 会话跨度超过门口阈值说明是「新的一段」，重置坐姿计时
        seated = (at - self.typing_since) if self.typing_since is not None else 0.0
        if self.typing_since is not None and since_key >= self.sleep_after_min * 60:
            self.typing_since = None
            seated = 0.0

        # 1. 长坐提醒优先级最高：坐满 N 分钟后每过一个休息周期提醒一次
        if seated >= self.rest_every_min * 60:
            if at - self.last_rest_prompt >= self.rest_break_min * 60:
                self._speak(at, "rest")
                self.last_rest_prompt = at
            new = Mood.REST
        # 2. 打字过猛
        elif len(self.keys_in_window) >= self.keymash_threshold:
            new = Mood.KEYMASH
        # 3. 正在打字
        elif busy_typing and since_key < 2.5:
            new = Mood.TYPING
        # 4. 一段连续打字结束 → 点头收尾
        elif self.typing_since is not None and since_key >= 2.5:
            if since_key < 12:
                self.pending.append("nod")
            new = Mood.IDLE
        # 5. 久坐不动 → 睡觉
        elif since_key >= self.sleep_after_min * 60:
            new = Mood.SLEEP
        # 6. 短暂发呆 → 抬头看你
        elif since_key >= self.idle_warn_min * 60:
            if at - self.last_idle_prompt >= 120:
                self.last_idle_prompt = at
                self.pending.append("look")
            new = Mood.LOOK
        else:
            new = Mood.IDLE

        self.mood = new
        return new

    def take_pending(self) -> list[str]:
        out, self.pending = self.pending, []
        return out


LINE_BANK = [
    "喝口水吧，{you}",
    "坐直一点，{you}",
    "{you}，眼睛歇 20 秒看看远处",
    "敲了这么久，{you}手不酸吗",
    "{you}，起来走两步",
    "橘子都剥好了，{you}先吃一个",
    "{you}，还有一口气就写完啦",
    "别急，{you}慢慢来也没关系",
]


def pick_line(name: str = "", rng: Optional[random.Random] = None) -> str:
    rng = rng or random.Random()
    line = rng.choice(LINE_BANK)
    return line.format(you=name or "朋友")