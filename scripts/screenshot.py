# -*- coding: utf-8 -*-
"""GUI 截图：离屏跑一遍应用，把每个状态各截一张，拼成展示图。

用法:
    python scripts/screenshot.py
输出:
    docs/shot-*.png 与 docs/screenshot-tour.png
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("LULU_CONFIG_DIR", os.path.join(ROOT, "config"))

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from lulu_pet.animator import Animator  # noqa: E402
from lulu_pet.paths import assets_dir  # noqa: E402

ACTIONS = [("idle", 5, 12), ("type", 3, 10), ("keymash", 1, 14),
           ("look", 8, 12), ("nod", 7, 10), ("sleep", 20, 8), ("rest", 10, 12)]


def main():
    app = QApplication(sys.argv)
    art = assets_dir() / "atlas"
    anim = Animator(art / "lulu_atlas.webp", art / "atlas.json")
    docs = os.path.join(ROOT, "docs")
    os.makedirs(docs, exist_ok=True)

    shots = []
    for name, idx, fps in ACTIONS:
        anim.play(name, fps)
        for _ in range(idx + 1):
            anim._advance()
        frame = anim._sheet.copy(
            anim._sheet.rect().adjusted(
                anim.frames[name]["row"] * 0 and 0, 0, 0, 0))
        # 直接取指定帧
        row = anim.frames[name]["row"]
        col = idx
        from PySide6.QtCore import QRect
        rect = QRect(col * anim.cell_w, row * anim.cell_h, anim.cell_w, anim.cell_h)
        pix = anim._sheet.copy(rect)
        out = os.path.join(docs, f"shot-{name}.png")
        pix.save(out)
        shots.append((name, pix))
        print("  ", out, pix.size().toTuple())

    # 拼贴
    from PySide6.QtGui import QColor, QImage, QPainter
    W, H = 320, 300
    cols = 4
    rows = (len(shots) + cols - 1) // cols
    sheet = QImage(W * cols, H * rows, QImage.Format.Format_ARGB32)
    sheet.fill(QColor("#F6F2E8"))
    p = QPainter(sheet)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    for i, (name, pix) in enumerate(shots):
        r, c = divmod(i, cols)
        p.drawPixmap(c * W, r * H, pix)
    p.end()
    path = os.path.join(docs, "screenshot-tour.png")
    sheet.save(path)
    print("tour:", path, sheet.size())


if __name__ == "__main__":
    main()
