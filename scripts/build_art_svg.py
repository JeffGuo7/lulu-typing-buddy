# -*- coding: utf-8 -*-
"""把 design.py 的参数化造型渲染成帧，打成 WebP 精灵图集。

和 KuroCat 一样：角色不是一张张画出来的图片，而是一套 SVG 路径 + 参数。
任何一帧 = draw(palette, pose)，所以「5 套皮肤 × 10 个状态」是相乘出来的，
不是手画 50 张。
"""

from __future__ import annotations

import json
import math
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from design import H, W, PALETTE, Pose, draw_character  # noqa: E402

from PySide6.QtCore import QByteArray, QRectF
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_FRAMES = os.path.join(ROOT, "assets", "frames")
OUT_ATLAS = os.path.join(ROOT, "assets", "atlas")
CELL = 320
SS = 2      # 超采样


def svg_doc(pose: Pose, pal: dict) -> bytes:
    body = draw_character(pose, pal)
    doc = (f'<?xml version="1.0" encoding="UTF-8"?>'
           f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
           f'viewBox="0 0 {W} {H}">{body}</svg>')
    return doc.encode("utf-8")


def render(pose: Pose, pal: dict) -> Image.Image:
    r = QSvgRenderer(QByteArray(svg_doc(pose, pal)))
    if not r.isValid():
        raise RuntimeError("SVG 无效")
    img = QImage(W * SS, H * SS, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(QColor(0, 0, 0, 0))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    r.render(p, QRectF(0, 0, W * SS, H * SS))
    p.end()
    from PySide6.QtCore import Qt
    img = img.scaled(CELL, int(CELL * H / W),
                     Qt.AspectRatioMode.IgnoreAspectRatio,
                     Qt.TransformationMode.SmoothTransformation)
    buf = img.constBits().tobytes()
    pil = Image.frombuffer("RGBA", (img.width(), img.height()), buf, "raw", "BGRA", img.bytesPerLine(), 1)
    return pil.convert("RGBA")


# ---------------------------------------------------------------- 动作（全是参数）
def act_idle(n=40):
    out = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        out.append(Pose(breath=math.sin(ph), bob=-1.6 * math.sin(ph),
                        head_tilt=-6 + 1.6 * math.sin(ph * 0.5),
                        eye_look=0.28 * math.sin(ph * 0.5),
                        eye_open=0.0 if 27 <= i <= 29 else 1.0))
    return out


def act_type(n=8):
    out = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        k = abs(math.sin(ph))
        out.append(Pose(breath=0.4 * k, bob=-2.2 * k, paw_r=0.45 + 0.35 * k,
                        paw_l=0.30 + 0.25 * (1 - k), eye_look=0.45,
                        head_tilt=-8, mouth="open" if k > 0.6 else "soft"))
    return out


def act_keymash(n=6):
    out = []
    for i in range(n):
        s = 1 if i % 2 else -1
        out.append(Pose(brow=1.0, eye_scale=1.22, mouth="open", blush=0.75,
                        paw_l=0.85, paw_r=0.85, lean=-3.0 * s,
                        head_tilt=-6 + 4 * s, eye_look=0.6 * s, bob=-2))
    return out


def act_look(n=20):
    out = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        out.append(Pose(head_turn=11 * math.sin(ph), head_tilt=-6 + 5 * math.sin(ph),
                        eye_look=0.9 * math.sin(ph), head_y=-3 + 2 * math.cos(ph),
                        bob=-1.2 * (1 + math.cos(ph))))
    return out


def act_nod(n=14):
    out = []
    for i in range(n):
        t = i / (n - 1)
        k = math.sin(t * math.pi)
        out.append(Pose(head_tilt=-6 - 8 * k, head_y=7 * k, eye_open=0.08,
                        mouth="smile", blush=0.85, bob=-2 * k, paw_l=0.35 * k))
    return out


def act_sleep(n=32):
    out = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        out.append(Pose(head_tilt=-14, head_y=16 + 1.5 * math.sin(ph), eye_open=0.0,
                        bob=3 * math.sin(ph), breath=-0.7 + 0.3 * math.sin(ph),
                        paw_l=-0.2, paw_r=-0.2, mouth="soft"))
    return out


def act_rest(n=32):
    """提醒：说话口型 + 抬手。气泡由运行时叠。"""
    out = []
    for i in range(n):
        t = i / n
        talk = math.sin(t * 2 * math.pi * 3) > 0
        out.append(Pose(mouth="open" if talk else "soft", paw_r=0.9, paw_l=0.15,
                        head_tilt=-4, blush=0.6, bob=-1.0 + 1.2 * math.sin(t * 2 * math.pi),
                        eye_open=1.0, eye_scale=1.05))
    return out


ACTIONS = [
    ("idle", act_idle),
    ("type", act_type),
    ("keymash", act_keymash),
    ("look", act_look),
    ("nod", act_nod),
    ("sleep", act_sleep),
    ("rest", act_rest),
]

# ---------------------------------------------------------------- 皮肤
SKINS = {
    "latte": dict(PALETTE),
    "mocha": {**PALETTE, "fur": "#8E6244", "fur_dark": "#75503A", "fur_light": "#A87B57",
              "belly": "#C79A73", "muzzle": "#9C6E4E", "foot": "#7E573C"},
    "cream": {**PALETTE, "fur": "#E8CFA8", "fur_dark": "#D2B78D", "fur_light": "#F5E2C4",
              "belly": "#FAF0DC", "muzzle": "#DCBE93", "foot": "#DBC39C"},
    "night": {**PALETTE, "fur": "#5C5560", "fur_dark": "#464049", "fur_light": "#736B79",
              "belly": "#8A818F", "muzzle": "#655D6B", "foot": "#4E4851"},
    "mint":  {**PALETTE, "fur": "#A8C6AE", "fur_dark": "#8DAC94", "fur_light": "#C3DCC7",
              "belly": "#E4F0E2", "muzzle": "#B2CDB6", "foot": "#9BBBA1"},
}


def main():
    app = QApplication.instance() or QApplication(sys.argv)
    os.makedirs(OUT_FRAMES, exist_ok=True)
    os.makedirs(OUT_ATLAS, exist_ok=True)

    meta, order = {}, []
    skin = os.environ.get("LULU_SKIN", "latte")
    pal = SKINS.get(skin, PALETTE)
    for name, fn in ACTIONS:
        poses = fn()
        frames = [render(p, pal) for p in poses]
        d = os.path.join(OUT_FRAMES, name)
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
        for i, im in enumerate(frames):
            im.save(os.path.join(d, f"{i:03d}.png"))
        meta[name] = len(frames)
        order.append((name, frames))
        print(f"  {name}: {len(frames)} frames")

    cw, ch = order[0][1][0].size
    cols = max(meta.values())
    rows = len(order)
    atlas = Image.new("RGBA", (cw * cols, ch * rows), (0, 0, 0, 0))
    index = {}
    for r, (name, frames) in enumerate(order):
        for c, im in enumerate(frames):
            atlas.paste(im, (c * cw, r * ch))
        index[name] = {"row": r, "count": len(frames)}
    atlas.save(os.path.join(OUT_ATLAS, "lulu_atlas.webp"), lossless=True, quality=100)
    atlas.save(os.path.join(OUT_ATLAS, "lulu_atlas.png"))
    with open(os.path.join(OUT_ATLAS, "atlas.json"), "w", encoding="utf-8") as f:
        json.dump({"cell": [cw, ch], "cols": cols, "rows": rows, "skin": skin,
                   "bubble_top": 96, "frames": index}, f, ensure_ascii=False, indent=2)

    # 托盘图标：待机第一帧裁头像
    head = order[0][1][0]
    w, h = head.size
    icon = head.crop((int(w * 0.22), 0, int(w * 0.78), int(h * 0.52))).resize((256, 256), Image.LANCZOS)
    icon.save(os.path.join(OUT_ATLAS, "icon.png"))
    icon.save(os.path.join(OUT_ATLAS, "icon.ico"), sizes=[(16, 16), (32, 32), (48, 48), (256, 256)])
    print("atlas:", atlas.size, "skin:", skin)


if __name__ == "__main__":
    main()