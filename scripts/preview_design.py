# -*- coding: utf-8 -*-
"""把 design.py 的姿势画成一张对照图，快速看造型对不对。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import W, H, Pose, PALETTE, draw_character

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "gen", "design_preview")

POSES = [
    ("idle", Pose()),
    ("typing", Pose(eye_look=0.4, paw_r=0.55, paw_l=0.35, mouth="soft")),
    ("typing2", Pose(eye_look=0.2, paw_r=0.9, paw_l=0.2, bob=2, mouth="open")),
    ("keymash", Pose(brow=1.0, eye_scale=1.28, mouth="open", blush=0.8, paw_l=0.8, paw_r=0.8, lean=-4)),
    ("look_up", Pose(head_turn=10, head_tilt=6, eye_look=0.6, head_y=-4)),
    ("look_left", Pose(head_turn=-12, head_tilt=-4, eye_look=-0.8, head_y=-2)),
    ("nod", Pose(head_tilt=-10, head_y=6, eye_open=0.09, mouth="smile", blush=0.7)),
    ("sleep", Pose(head_tilt=-16, head_y=14, eye_open=0.0, mouth="soft", bob=6, breath=-0.6)),
    ("blink", Pose(eye_open=0.0)),
    ("smile", Pose(mouth="smile", eye_open=0.08, blush=0.9)),
    ("talk", Pose(mouth="open")),
    ("wave", Pose(paw_r=1.0, mouth="smile", eye_scale=1.05)),
]


def frame_svg(pose, pal=None):
    body = draw_character(pose, pal)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
            f'viewBox="0 0 {W} {H}">{body}</svg>')


def main():
    from PySide6.QtWidgets import QApplication
    from PySide6.QtSvg import QSvgRenderer
    from PySide6.QtGui import QImage, QPainter, QColor
    from PySide6.QtCore import QRectF, Qt
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication(sys.argv)
    os.makedirs(OUT, exist_ok=True)
    cols = 4
    rows = (len(POSES) + cols - 1) // cols
    sheet = QImage(W * cols, H * rows, QImage.Format.Format_ARGB32)
    sheet.fill(QColor("#F6F2E8"))
    p = QPainter(sheet)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    for i, (name, pose) in enumerate(POSES):
        svg = os.path.join(OUT, f"{name}.svg")
        with open(svg, "w", encoding="utf-8") as f:
            f.write(frame_svg(pose))
        p.save()
        p.translate((i % cols) * W, (i // cols) * H)
        r = QSvgRenderer(svg)
        r.render(p, QRectF(0, 0, W, H))
        p.restore()
    p.end()
    path = os.path.join(ROOT, "assets", "gen", "design_sheet.png")
    sheet.save(path)
    print(path, sheet.size())


if __name__ == "__main__":
    main()