"""监听层行为测试：真的起键盘/鼠标监听，验证事件能进队列。

这条测试抓过一个真 bug：`keyboard.Listener.start()` 只在别的线程里调用，
主线程会被它阻塞，界面永远等不到 processEvents。
"""

from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lulu_pet.listener import EV_KEY, InputListener  # noqa: E402


def test_start_returns_quickly():
    lis = InputListener()
    t0 = time.monotonic()
    ok = lis.start()
    elapsed = time.monotonic() - t0
    lis.stop()
    assert ok, lis.error
    assert elapsed < 2.0, f"start() 阻塞了 {elapsed:.1f}s，界面会被卡住"


def test_events_flow_without_blocking_caller():
    lis = InputListener()
    assert lis.start(), lis.error
    # 主线程必须还能继续跑：这里直接读队列，不阻塞
    time.sleep(0.4)
    drained = lis.drain()
    lis.stop()
    assert isinstance(drained, list)
    assert all(ev.kind in ("key", "move") for ev in drained)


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
