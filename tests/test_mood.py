"""状态机单元测试：不依赖 GUI，直接推时间轴。"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lulu_pet.mood import Mood, MoodEngine, pick_line  # noqa: E402


def test_idle_when_nothing_happens():
    eng = MoodEngine()
    eng.last_key = 0.0
    assert eng.tick(0.5) == Mood.IDLE


def test_typing_detected():
    eng = MoodEngine()
    for i in range(6):
        eng.feed_key(100.0 + i * 0.15)
    assert eng.tick(101.0) == Mood.TYPING


def test_keymash_detected():
    eng = MoodEngine(keymash_threshold=20)
    for i in range(30):
        eng.feed_key(200.0 + i * 0.1)
    assert eng.tick(203.5) == Mood.KEYMASH


def test_sleep_after_long_silence():
    eng = MoodEngine(sleep_after_min=1)
    eng.last_key = 0.0
    assert eng.tick(90.0) == Mood.SLEEP


def test_look_after_short_silence():
    eng = MoodEngine(idle_warn_min=1, sleep_after_min=30)
    eng.last_key = 0.0
    assert eng.tick(90.0) == Mood.LOOK


def test_rate_limit_on_lines():
    eng = MoodEngine(rest_every_min=1, rest_break_min=1, sleep_after_min=100,
                     max_lines_per_10min=1)
    eng.feed_key(0.0)
    eng.feed_key(1.0)
    eng.tick(120.0)   # 第一句
    eng.tick(200.0)   # 撞到 10 分钟上限，不再开口
    assert len(eng.line_times) == 1


def test_rest_beats_typing():
    eng = MoodEngine(rest_every_min=1, rest_break_min=1, sleep_after_min=100)
    eng.feed_key(0.0)          # 第 0 秒落座
    for i in range(10):
        eng.feed_key(20.0 + i * 0.2)    # 20 秒还在打
    assert eng.tick(21.0) == Mood.TYPING
    for i in range(10):
        eng.feed_key(90.0 + i * 0.2)    # 坐了 90 秒仍在打：提醒优先于打字
    assert eng.tick(91.0) == Mood.REST


def test_window_is_bounded():
    eng = MoodEngine()
    for i in range(100):
        eng.feed_key(float(i))
    eng.tick(99.0)
    assert len(eng.keys_in_window) <= 101


def test_pick_line_replaces_placeholder():
    line = pick_line("阿杰")
    assert "{you}" not in line
    assert "阿杰" in line or "朋友" in line


def test_pick_line_default_name():
    line = pick_line("")
    assert "{you}" not in line
    assert "朋友" in line


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"  PASS {name}")
            except AssertionError as exc:
                failed += 1
                print(f"  FAIL {name}: {exc}")
    print("failed:", failed)
    raise SystemExit(1 if failed else 0)
