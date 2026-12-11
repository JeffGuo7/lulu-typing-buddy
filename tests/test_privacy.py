"""隐私红线测试：监听层只能吐出时间戳与距离，不含任何按键内容。

这一层是项目的核心承诺，测试要能证伪：
如果有人给 InputEvent 加了 chars / key 字段，这里会红。
"""

from __future__ import annotations

import os
import sys
from dataclasses import fields

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lulu_pet.listener import InputEvent  # noqa: E402


FORBIDDEN = {"key", "char", "chars", "text", "code", "vk", "scancode", "name", "content"}


def test_event_fields_are_anonymous():
    names = {f.name for f in fields(InputEvent)}
    assert not (names & FORBIDDEN), f"InputEvent 泄露了按键内容字段: {names & FORBIDDEN}"
    assert "at" in names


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
