"""入口：python -m lulu_pet"""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from .app import LuluApp
from .config import Settings


def main() -> int:
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("LuluTypingBuddy")

    settings = Settings.load()
    lulu = LuluApp(app, settings)
    lulu.show()
    if not lulu.listener_ok:
        print(f"[lulu] 键盘监听未启用：{lulu.listener.error}", file=sys.stderr)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
