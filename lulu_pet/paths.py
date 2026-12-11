"""资源路径解析：源码运行与 PyInstaller 打包运行都可用。"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def app_root() -> Path:
    """返回包含 assets/ 与 config/ 的根目录。"""
    frozen = getattr(sys, "frozen", False)
    if frozen:
        # PyInstaller onedir / onefile
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def assets_dir() -> Path:
    return app_root() / "assets"


def config_dir() -> Path:
    """用户配置写到 %APPDATA%/LuluTypingBuddy，源码运行时也可读项目内 config/。"""
    override = os.environ.get("LULU_CONFIG_DIR")
    if override:
        return Path(override)
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home())
        return Path(base) / "LuluTypingBuddy"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "LuluTypingBuddy"
    return Path.home() / ".config" / "lulu-typing-buddy"


def ensure_config_dir() -> Path:
    d = config_dir()
    d.mkdir(parents=True, exist_ok=True)
    return d
