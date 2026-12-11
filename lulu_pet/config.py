"""配置读写：settings.json 落盘，缺省值集中在 DEFAULTS。"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from .paths import ensure_config_dir

DEFAULTS_PATH = "settings.json"


@dataclass
class Settings:
    # 契约称呼：气泡台词里的 {you} 会被替换
    name: str = ""
    # 窗口
    scale: float = 1.0
    skin: str = "latte"
    always_on_top: bool = True
    click_through: bool = False
    position: list[int] = field(default_factory=lambda: [-1, -1])
    # 提醒间隔（分钟）
    rest_every_min: int = 25
    idle_warn_min: int = 5
    sleep_after_min: int = 30
    rest_break_min: int = 5
    # 每 10 分钟最多开口几次
    max_lines_per_10min: int = 3
    # 打字节流阈值（10 秒内按键数）
    keymash_threshold: int = 45
    # 开机自启
    autostart: bool = False
    # 静音时段 "23:00-08:00"，留空表示不静音
    quiet_hours: str = ""
    # 是否显示打字速率气泡
    show_kpm: bool = False

    def save(self, path: Path | None = None) -> Path:
        p = path or (ensure_config_dir() / DEFAULTS_PATH)
        p.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")
        return p

    @classmethod
    def load(cls, path: Path | None = None) -> "Settings":
        p = path or (ensure_config_dir() / DEFAULTS_PATH)
        s = cls()
        if p.exists():
            try:
                raw = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                return s
            known = {f.name for f in fields(cls)}
            for k, v in raw.items():
                if k in known:
                    setattr(s, k, v)
        return s