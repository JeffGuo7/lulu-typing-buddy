# build_art.py
# -*- coding: utf-8 -*-
"""Lulu 美术生成器

Python + Cairo 生成全部动作帧，输出透明 PNG 序列与 WebP 精灵图集。
全部程序化绘制，不依赖任何外部素材，随机种子固定，可完全复现。

用法:
    python scripts/build_art.py
"""

import json
import math
import os
import random

import cairo
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_FRAMES = os.path.join(ROOT, "assets", "frames")
OUT_ATLAS = os.path.join(ROOT, "assets", "atlas")

S = 2          # 2x 超采样
FW, FH = 320, 300   # 每格逻辑尺寸
CX, CY = 160.0, 186.0   # 角色中心

PAL = {
    "body":     "#BD8E5E",
    "body_d":   "#A5764A",
    "body_l":   "#D2A77B",
    "shade":    "#8E6440",
    "belly":    "#D9B183",
    "muzzle":   "#E3C299",
    "crown":    "#C99A6A",
    "ear":      "#8C6340",
    "foot":     "#A87C4E",
    "eye":      "#2E2019",
    "nose":     "#5C3D2A",
    "orange":   "#E8862B",
    "leaf":     "#5E8C46",
    "blush":    "#E0A086",
    "white":    "#FFFFFF",
    "ink":      "#2B1D14",
}


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def rgba(h, a=1.0):
    r, g, b = hexrgb(h)
    return r, g, b, a


class Pen:
    def __init__(self, ctx):
        self.c = ctx

    def fill(self, color, a=1.0):
        self.c.set_source_rgba(*rgba(color, a))
        self.c.fill_preserve()
        self.c.new_path()

    def stroke(self, color, w, a=1.0):
        c = self.c
        c.set_source_rgba(*rgba(color, a))
        c.set_line_width(w)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.stroke()
        c.new_path()

    def ell(self, cx, cy, rx, ry, rot=0.0, a0=0.0, a1=2 * math.pi):
        c = self.c
        c.save()
        c.translate(cx, cy)
        if rot:
            c.rotate(rot)
        c.scale(rx, ry)
        c.arc(0, 0, 1, a0, a1)
        c.restore()

    def rrect(self, x, y, w, h, r):
        c = self.c
        r = min(r, w / 2, h / 2)
        c.new_sub_path()
        c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
        c.close_path()

    def blob(self, cx, cy, rx, ry, seed=0, wob=0.06, rot=0.0, n=16):
        c = self.c
        rnd = random.Random(seed)
        pts = []
        for i in range(n):
            a0 = 2 * math.pi * i / n
            r = 1.0 + wob * (rnd.random() * 2 - 1)
            pts.append((math.cos(a0) * rx * r, math.sin(a0) * ry * r))
        c.save()
        c.translate(cx, cy)
        if rot:
            c.rotate(rot)
        c.move_to(pts[0][0], pts[0][1])
        # Catmull-Rom -> cubic bezier
        m = len(pts)
        for i in range(m):
            p0 = pts[(i - 1) % m]
            p1 = pts[i]
            p2 = pts[(i + 1) % m]
            p3 = pts[(i + 2) % m]
            c1 = (p1[0] + (p2[0] - p0[0]) / 6.0, p1[1] + (p2[1] - p0[1]) / 6.0)
            c2 = (p2[0] - (p3[0] - p1[0]) / 6.0, p2[1] - (p3[1] - p1[1]) / 6.0)
            c.curve_to(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
        c.close_path()
        c.restore()

    def fill2(self, color, a=1.0):
        """二次填充时补上一条从圆心到边界的半径线段，避免画出栅格状楔形。"""
        self.c.move_to(0, 0)
        self.c.line_to(1e4, 0)
        self.fill(color, a)

    def fill2(self, color, a=1.0):
        """二次填充：补一条半径线段，避免抗锯齿留下栅格楔形。"""
        self.c.move_to(0, 0)
        self.c.line_to(1e4, 0)
        self.fill(color, a)

    def ground(self, cx, cy, rx, ry, a=0.15):
        self.ell(cx, cy, rx, ry)
        self.fill("#3A2A1E", a)


# ---------------------------------------------------------------- 角色
def draw_lulu(pen, st):
    bob = st.get("bob", 0.0)
    sx = st.get("sx", 0.0)
    breath = st.get("breath", 0.0)
    hx = st.get("head_x", 0.0)
    hy = st.get("head_y", 0.0)
    tilt = st.get("tilt", 0.0)
    ear = st.get("ear", 0.0)
    eye = st.get("eye", "open")
    pupil = st.get("pupil", 0.0)
    look = st.get("look", 0.0)
    mouth = st.get("mouth", "soft")
    paw = st.get("paw", 0.0)
    paw2 = st.get("paw2", 0.0)
    tail = st.get("tail", 0.0)
    lying = st.get("lying", 0.0)
    blush = st.get("blush", 0.0)
    enh = st.get("enh", 0.0)

    base_y = 232 + bob - 34 * lying
    bx = 160 + sx

    pen.ground(bx, 272 - 10 * lying, 104 + 14 * lying, 12, 0.14)

    # 尾巴
    tx, ty = bx - 82 - 4 * lying, base_y + 2
    pen.c.save()
    pen.c.translate(tx, ty)
    pen.c.rotate(tail)
    pen.blob(0, 0, 19, 25, seed=11, wob=0.05, rot=0.35)
    pen.fill(PAL["body_d"])
    pen.c.restore()

    # 后脚
    for sgn in (-1, 1):
        fx = bx + sgn * 58
        fy = 262 - 12 * lying
        pen.ell(fx, fy, 27, 16)
        pen.fill(PAL["foot"])
        pen.c.move_to(fx - 4, fy - 5)
        pen.ell(fx - 4, fy - 5, 13, 5)
        pen.fill2(PAL["body_l"], 0.30)

    # 身体
    brx = 92 * (1 + 0.020 * breath)
    bry = 74 * (1 - 0.012 * breath)
    pen.blob(bx, base_y, brx, bry + 18 * lying, seed=3, wob=0.030)
    pen.fill(PAL["body"])

    pen.c.move_to(bx - 6, base_y - 32)
    pen.blob(bx - 6, base_y - 32, brx * 0.62, 22, seed=7, wob=0.09)
    pen.fill2(PAL["body_l"], 0.42)

    pen.ell(bx + 4, base_y + 30, brx * 0.60, 32)
    pen.fill(PAL["belly"], 0.80)

    for i, (mx, my, mr) in enumerate([(-52, -20, 19), (-18, -38, 13), (24, -30, 10)]):
        pen.blob(bx + mx, base_y + my, mr, mr * 0.85, seed=20 + i, wob=0.14)
        pen.fill(PAL["shade"], 0.38)

    # 前爪（打字时抬起）
    for sgn in (-1, 1):
        px = bx + sgn * 40
        rise = (paw if sgn > 0 else paw2)
        py = 252 - 12 * lying - rise * 30
        pen.ell(px, py, 15, 12)
        pen.fill(PAL["foot"])
        pen.c.move_to(px - 3, py - 2)
        pen.ell(px - 3, py - 2, 7, 4)
        pen.fill2(PAL["body_l"], 0.28)

    # ---------------- 头
    hcx = bx + hx
    hcy = base_y - 82 + hy - 4 * lying
    pen.c.save()
    pen.c.translate(hcx, hcy)
    pen.c.rotate(tilt)

    for sgn in (-1, 1):
        ex = sgn * 58
        ey = -34 + ear * (5 if sgn > 0 else -3)
        pen.blob(ex, ey, 14, 11, seed=31 + sgn, wob=0.12, rot=sgn * 0.4)
        pen.fill(PAL["ear"])

    pen.blob(0, 0, 77, 62, seed=5, wob=0.035)
    pen.fill(PAL["body"])
    pen.c.move_to(-6, -30)
    pen.blob(-6, -30, 48, 20, seed=9, wob=0.10)
    pen.fill2(PAL["body_l"], 0.38)

    # 吻部（水豚方形）
    pen.rrect(-40, 1, 80, 46, 22)
    pen.fill(PAL["muzzle"])
    pen.ell(-40, 18, 15, 14)
    pen.fill(PAL["muzzle"])
    pen.ell(40, 18, 15, 14)
    pen.fill(PAL["muzzle"])

    if blush > 0.01:
        for sgn in (-1, 1):
            pen.c.move_to(sgn * 46, 12)
            pen.ell(sgn * 46, 12, 14, 9)
            pen.fill2(PAL["blush"], 0.50 * blush)

    # 眼睛
    ez = 0.92 + 0.30 * pupil
    for sgn in (-1, 1):
        ex = sgn * 33 + look * 4
        ey = -18
        if eye == "blink":
            pen.c.move_to(ex - 12, ey)
            pen.c.curve_to(ex - 5, ey + 6, ex + 5, ey + 6, ex + 12, ey)
            pen.stroke(PAL["ink"], 3.4)
            continue
        if eye == "smile":
            pen.c.move_to(ex - 11, ey + 3)
            pen.c.curve_to(ex - 5, ey - 8, ex + 5, ey - 8, ex + 11, ey + 3)
            pen.stroke(PAL["ink"], 3.6)
            continue
        ry = 11.5 * ez * (1.0 if eye == "open" else 0.84 if eye == "wide" else 0.46)
        pen.ell(ex, ey, 9.5 * ez, ry)
        pen.fill(PAL["eye"])
        pen.ell(ex - 3.2 * ez + look * 1.5, ey - 3.8 * ez, 3.5 * ez, 3.1 * ez)
        pen.fill(PAL["white"], 0.94)
        pen.ell(ex + 3.0 * ez, ey + 3.2 * ez, 1.5, 1.3)
        pen.fill(PAL["white"], 0.5)

    # 鼻子
    pen.blob(0, 12, 12, 8, seed=41, wob=0.10)
    pen.fill(PAL["nose"])
    pen.c.move_to(-3.4, 9.6)
    pen.ell(-3.4, 9.6, 3.2, 2.3)
    pen.fill2(PAL["white"], 0.32)

    # 嘴
    if mouth == "soft":
        pen.c.move_to(0, 22)
        pen.c.line_to(0, 28)
        pen.c.move_to(-10, 31)
        pen.c.curve_to(-6, 36, -1, 35, 0, 30)
        pen.c.curve_to(1, 35, 6, 36, 10, 31)
        pen.stroke(PAL["ink"], 2.6)
    elif mouth == "open":
        pen.ell(0, 33, 9.5, 8)
        pen.fill("#7A4038")
        pen.c.move_to(0, 39)
        pen.ell(0, 39, 6, 3.8)
        pen.fill2("#D9737A")
    elif mouth == "grit":
        pen.rrect(-13, 27, 26, 12, 5)
        pen.fill("#7A4038")
        pen.c.move_to(-12, 33)
        pen.c.line_to(12, 33)
        pen.stroke(PAL["white"], 3.2)

    # 小橘子帽
    pen.c.save()
    pen.c.translate(4, -66)
    pen.c.rotate(-0.10)
    pen.blob(0, 0, 25, 21, seed=51, wob=0.06)
    pen.fill(PAL["orange"])
    pen.c.move_to(-7, -7)
    pen.blob(-7, -7, 12, 9, seed=52, wob=0.12)
    pen.fill2("#F4A64B", 0.72)
    pen.c.move_to(-9, -9)
    pen.ell(-9, -9, 5, 3)
    pen.fill2(PAL["white"], 0.33)
    pen.c.save()
    pen.c.translate(15, -13)
    pen.c.rotate(-0.50 + 0.08 * ear)
    pen.blob(0, 0, 14, 5.5, seed=53, wob=0.10)
    pen.fill(PAL["leaf"])
    pen.c.restore()
    pen.c.move_to(2, -19)
    pen.c.line_to(4, -27)
    pen.stroke("#7A5A2E", 3.0)
    pen.c.restore()

    pen.c.restore()

    # 头顶叹号
    if enh > 0.02:
        pen.c.save()
        pen.c.translate(hcx + 56, hcy - 66 - 6 * enh)
        pen.c.set_source_rgba(*rgba(PAL["orange"], enh))
        pen.c.set_line_width(9)
        pen.c.set_line_cap(cairo.LINE_CAP_ROUND)
        pen.c.move_to(0, -15)
        pen.c.line_to(0, 4)
        pen.c.stroke()
        pen.c.arc(0, 15, 4.6, 0, 2 * math.pi)
        pen.c.fill()
        pen.c.restore()


# ---------------------------------------------------------------- 气泡

def draw_z(pen, alpha=1.0, phase=0.0):
    c = pen.c
    c.save()
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    for i, (dx, dy, sz) in enumerate([(0, 0, 15), (18, -20, 19), (38, -42, 24)]):
        a = alpha * max(0.0, math.sin((phase - i * 0.22) * math.pi))
        if a < 0.03:
            continue
        x, y = CX + 62 + dx, CY - 96 + dy
        c.set_source_rgba(*rgba(PAL["body_d"], a * 0.85))
        c.set_line_width(max(1.6, sz * 0.16))
        # Z 字形：横、斜、横
        c.move_to(x, y)
        c.line_to(x + sz, y)
        c.line_to(x, y + sz)
        c.line_to(x + sz, y + sz)
        c.stroke()
    c.restore()


def draw_bubble_text(pen, text, alpha=1.0, tail_x=CX - 44):
    """带小尾巴的橘子气泡"""
    c = pen.c
    c.save()
    c.select_font_face("Microsoft YaHei", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(23)
    ext = c.text_extents(text)
    w = max(150.0, ext.width + 52)
    h = 54.0
    x = CX - w / 2 - 40
    y = 22.0

    # 阴影
    c.set_source_rgba(*rgba("#2B1D14", 0.10 * alpha))
    pen.rrect(x + 3, y + 4, w, h, 20)
    c.fill()
    # 气泡主体
    c.set_source_rgba(*rgba("#FFFDF7", 0.97 * alpha))
    pen.rrect(x, y, w, h, 20)
    c.fill()
    # 尾巴
    c.set_source_rgba(*rgba("#FFFDF7", 0.97 * alpha))
    c.move_to(tail_x - 14, y + h - 2)
    c.curve_to(tail_x - 6, y + h + 20, tail_x + 10, y + h + 16, tail_x + 16, y + h - 2)
    c.close_path()
    c.fill()
    # 描边（橘子色）
    c.set_source_rgba(*rgba(PAL["orange"], 0.55 * alpha))
    c.set_line_width(2.2)
    pen.rrect(x, y, w, h, 20)
    c.stroke()
    c.new_path()
    # 文字
    c.move_to(x + (w - ext.width) / 2 - ext.x_bearing, y + 35)
    c.set_source_rgba(*rgba("#2B1D14", alpha))
    c.show_text(text)
    c.restore()


# ---------------------------------------------------------------- 渲染
def render_to_image(draw_fn):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, FW * S, FH * S)
    ctx = cairo.Context(surf)
    ctx.scale(S, S)
    pen = Pen(ctx)
    draw_fn(ctx, pen)
    surf.flush()
    data = bytes(surf.get_data())
    img = Image.frombuffer("RGBA", (surf.get_width(), surf.get_height()), data,
                           "raw", "BGRA", surf.get_stride(), 1).convert("RGBA")
    return img.resize((FW, FH), Image.LANCZOS)


def frames_from_states(states, extra=None):
    out = []
    for st in states:
        def draw(ctx, pen, st=st):
            if extra:
                extra(pen, st)
            draw_lulu(pen, st)
        out.append(render_to_image(draw))
    return out


# ---------------------------------------------------------------- 动作
def a_idle(n=48):
    states = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        eye = "blink" if 33 <= i <= 35 else "open"
        states.append(dict(bob=math.sin(ph) * 1.8, breath=math.sin(ph), eye=eye,
                           tail=math.sin(ph - 0.6) * 0.10,
                           ear=math.sin(ph * 0.5) * 0.4,
                           look=math.sin(ph * 0.5) * 0.30))
    return frames_from_states(states)


def a_type(n=8):
    states = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        k = abs(math.sin(ph))
        states.append(dict(bob=k * 2.2, eye="open", pupil=0.05,
                           paw=k * 0.55, paw2=(1 - k) * 0.35,
                           head_x=math.sin(ph * 2) * 1.2,
                           enh=0.60 + 0.35 * k))
    return frames_from_states(states)


def a_keymash(n=6):
    seq = [("grit", 1.0), ("wide", 1.0), ("grit", 0.85), ("wide", 0.95),
           ("grit", 0.7), ("wide", 0.9)]
    states = []
    for i in range(n):
        m, e = seq[i % len(seq)]
        states.append(dict(bob=-3 + (i % 2) * 2, eye="wide", pupil=0.55, mouth=m,
                           tilt=(0.08 if i % 2 else -0.06), blush=0.7,
                           paw=1.0, paw2=0.85, ear=1.0,
                           look=(0.85 if i % 2 else -0.85), enh=1.0))
    return frames_from_states(states)


def a_sleep(n=40):
    states = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        states.append(dict(lying=1.0, bob=math.sin(ph) * -2.0,
                           breath=math.sin(ph) * 1.6, eye="blink",
                           mouth="soft", head_y=8, tilt=-0.05,
                           ear=-0.4, tail=math.sin(ph) * 0.05))
    out = []
    for i, st in enumerate(states):
        phase = (i / n * 1.6) % 1.0

        def draw(ctx, pen, st=st, phase=phase):
            draw_lulu(pen, st)
            draw_z(pen, 1.0, phase)
        out.append(render_to_image(draw))
    return out


def a_rest(n=36, text="喝口水吧"):
    out = []
    for i in range(n):
        t = i / n
        talk = 0.5 + 0.5 * math.sin(t * math.pi * 6)
        bub = min(1.0, t * 7) if t < 0.88 else max(0.0, (1 - t) * 8.3)
        st = dict(head_y=-4, eye="open", mouth="open" if talk > 0.55 else "soft",
                  tilt=0.07, bob=math.sin(t * 2 * math.pi) * 1.4, blush=0.6,
                  paw=0.35, ear=0.6)

        def draw(ctx, pen, st=st, bub=bub):
            if bub > 0.02:
                draw_bubble_text(pen, text, bub)
            draw_lulu(pen, st)
        out.append(render_to_image(draw))
    return out


def a_look(n=24):
    states = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        states.append(dict(head_x=math.sin(ph) * 6, look=math.sin(ph),
                           eye="open", pupil=0.1, bob=math.sin(ph * 2) * 1.1,
                           ear=math.sin(ph) * 0.8, tail=math.sin(ph) * 0.12))
    return frames_from_states(states)


def a_nod(n=14):
    states = []
    for i in range(n):
        t = i / (n - 1)
        k = math.sin(t * math.pi)
        states.append(dict(head_y=9 * k, bob=-2.5 * k, eye="smile",
                           blush=0.85, paw=0.6 * k, ear=0.5))
    return frames_from_states(states)


ACTIONS = [
    ("idle", a_idle),
    ("type", a_type),
    ("keymash", a_keymash),
    ("sleep", a_sleep),
    ("rest", a_rest),
    ("look", a_look),
    ("nod", a_nod),
]


def main():
    os.makedirs(OUT_FRAMES, exist_ok=True)
    os.makedirs(OUT_ATLAS, exist_ok=True)

    meta, order = {}, []
    for name, fn in ACTIONS:
        frames = fn()
        d = os.path.join(OUT_FRAMES, name)
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
        for i, im in enumerate(frames):
            im.save(os.path.join(d, f"{i:03d}.png"))
        meta[name] = len(frames)
        order.append((name, frames))
        print(f"  {name}: {len(frames)} frames")

    cols = max(meta.values())
    rows = len(order)
    atlas = Image.new("RGBA", (FW * cols, FH * rows), (0, 0, 0, 0))
    index = {}
    for r, (name, frames) in enumerate(order):
        for c, im in enumerate(frames):
            atlas.paste(im, (c * FW, r * FH))
        index[name] = {"row": r, "count": len(frames)}
    atlas.save(os.path.join(OUT_ATLAS, "lulu_atlas.webp"), lossless=True, quality=100)
    atlas.save(os.path.join(OUT_ATLAS, "lulu_atlas.png"))
    with open(os.path.join(OUT_ATLAS, "atlas.json"), "w", encoding="utf-8") as f:
        json.dump({"cell": [FW, FH], "cols": cols, "rows": rows, "frames": index},
                  f, ensure_ascii=False, indent=2)
    print(f"atlas: {atlas.size} -> assets/atlas/lulu_atlas.webp")


if __name__ == "__main__":
    main()