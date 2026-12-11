# -*- coding: utf-8 -*-
"""从生图素材构建动画包。

思路不是「逐帧画」，而是「一张基础图 + 程序化变换」：

  1. 每张生图去掉白底 → 透明 PNG
  2. 按头部/吻部关键点做局部仿射（转头、低头、歪头）
  3. 整体做呼吸缩放、上下浮动、轻微倾斜
  4. 眨眼、飘 Z、气泡用代码叠上去

这样既保留了生图的质感，又不需要为每一帧都出一张图。
"""

import json
import math
import os

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "assets", "gen")
OUT_FRAMES = os.path.join(ROOT, "assets", "frames")
OUT_ATLAS = os.path.join(ROOT, "assets", "atlas")

FW, FH = 320, 320          # 输出格子
BUBBLE_TOP = 96            # 气泡距角色顶部的高度（Qt 里用）
SCALE = 0.42               # 生图 1024 → 角色实际高度


def alpha_from_white(img, lo=226, hi=247):
    img = img.convert("RGBA")
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, _ = px[x, y]
            lv = (r + g + b) / 3
            if lv >= hi:
                a = 0
            elif lv <= lo:
                a = 255
            else:
                a = int(255 * (hi - lv) / (hi - lo))
            px[x, y] = (r, g, b, a)
    return img


def bbox_of(img, thresh=8):
    a = img.split()[-1]
    return a.point(lambda v: 255 if v > thresh else 0).getbbox()


def load_cut(path):
    img = Image.open(path).convert("RGBA")
    cut = alpha_from_white(img)
    bb = bbox_of(cut)
    return cut.crop(bb) if bb else cut


def fit_to_canvas(img, target_h):
    w, h = img.size
    s = target_h / h
    return img.resize((max(1, int(w * s)), target_h), Image.LANCZOS)


def place(canvas, sprite, cx, ground_y):
    """把精灵按底边对齐放到画布上。"""
    w, h = sprite.size
    x = int(cx - w / 2)
    y = int(ground_y - h)
    canvas.alpha_composite(sprite, (x, y))


def warp_head(sprite, head_cy_ratio=0.34, dx=0, dy=0, rot=0.0):
    """以头部为中心做平移/旋转，带软过渡遮罩，避免出现硬接缝。"""
    w, h = sprite.size
    head = sprite.rotate(rot, center=(w // 2, int(h * head_cy_ratio) + dy),
                         translate=(dx, dy), resample=Image.BICUBIC)
    # 软遮罩：上半部分渐变到 0，避免切断处出现直线
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    cut = int(h * 0.58)
    fade = int(h * 0.12)
    d.rectangle([0, 0, w, cut - fade], fill=255)
    for i in range(fade):
        y = cut - fade + i
        v = int(255 * (1 - i / fade))
        d.line([(0, y), (w, y)], fill=v)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(sprite)
    out.paste(head, (0, 0), mask)
    return out


def squash(img, k):
    """整体竖向压缩（呼吸/趴下）。"""
    w, h = img.size
    return img.resize((w, max(1, int(h * k))), Image.LANCZOS)


def draw_z(img, phase):
    d = ImageDraw.Draw(img)
    w, h = img.size
    for i, (dx, dy, sz) in enumerate([(0, 0, 13), (16, -18, 17), (34, -38, 22)]):
        a = max(0.0, math.sin((phase - i * 0.22) * math.pi))
        if a < 0.05:
            continue
        x, y = w * 0.72 + dx, h * 0.18 + dy
        col = (140, 100, 64, int(210 * a))
        d.line([(x, y), (x + sz, y)], fill=col, width=3)
        d.line([(x + sz, y), (x, y + sz)], fill=col, width=3)
        d.line([(x, y + sz), (x + sz, y + sz)], fill=col, width=3)
    return img


def draw_bubble(img, text, alpha=1.0):
    if alpha <= 0.02:
        return img
    w, h = img.size
    font = None
    try:
        from PIL import ImageFont
        font = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 20)
    except Exception:
        font = None
    d = ImageDraw.Draw(img)
    tw = (font.getbbox(text)[2] if font else len(text) * 14) + 34
    bw, bh = max(120, tw), 46
    x0 = (w - bw) / 2 + 6
    y0 = 4
    a = int(245 * alpha)
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=18,
                        fill=(255, 253, 247, a), outline=(232, 134, 43, int(150 * alpha)), width=2)
    d.polygon([(x0 + bw * 0.42, y0 + bh - 1), (x0 + bw * 0.55, y0 + bh + 16),
               (x0 + bw * 0.62, y0 + bh - 1)], fill=(255, 253, 247, a))
    if font:
        bbx = font.getbbox(text)
        tw2, th2 = bbx[2] - bbx[0], bbx[3] - bbx[1]
        d.text((x0 + (bw - tw2) / 2 - bbx[0], y0 + (bh - th2) / 2 - bbx[1]),
               text, font=font, fill=(43, 29, 20, int(255 * alpha)))
    return img


# ---------------------------------------------------------------- 动作定义
# (表情图, 帧数, 生成函数)

def anim_idle(base):
    frames = []
    for i in range(40):
        ph = 2 * math.pi * i / 40
        s = squash(base, 1.0 + 0.012 * math.sin(ph))
        c = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        place(c, s, FW / 2, FH - 16 + 1.6 * math.sin(ph))
        frames.append(c)
    return frames


def anim_type(expr, n=8):
    frames = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        bob = abs(math.sin(ph)) * 3
        c = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        place(c, expr, FW / 2, FH - 16 - bob)
        frames.append(c)
    return frames


def anim_keymash(expr, n=6):
    frames = []
    for i in range(n):
        s = int(1 if i % 2 else -1)
        w = warp_head(expr, rot=s * 3.5, dx=s * 3)
        c = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        place(c, w, FW / 2 + s * 2, FH - 16 - (2 if s > 0 else 0))
        frames.append(c)
    return frames


def anim_look(expr, n=24):
    frames = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        dx = int(4 * math.sin(ph))
        c = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        place(c, expr, FW / 2 + dx, FH - 16)
        frames.append(c)
    return frames


def anim_nod(expr, n=14):
    frames = []
    for i in range(n):
        t = i / (n - 1)
        k = math.sin(t * math.pi)
        dy = int(6 * k)
        s = squash(expr, 1.0 - 0.03 * k)
        c = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        place(c, s, FW / 2, FH - 16 - dy + int(6 * k))
        frames.append(c)
    return frames


def anim_sleep(expr, n=36):
    frames = []
    for i in range(n):
        ph = i / n
        s = squash(expr, 1.0 + 0.015 * math.sin(ph * 2 * math.pi))
        c = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        place(c, s, FW / 2, FH - 16)
        draw_z(c, ph * 1.6 % 1.0)
        frames.append(c)
    return frames


def anim_rest(talk, alt, n=36):
    """说话循环：两张图交替 + 轻微点头。气泡由运行时叠，不进图集。"""
    frames = []
    for i in range(n):
        t = i / n
        src = talk if int(t * 8) % 2 == 0 else alt
        s = squash(src, 1.0 + 0.010 * math.sin(t * 2 * math.pi))
        c = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        place(c, s, FW / 2, FH - 16 - 2 * max(0.0, math.sin(t * 2 * math.pi)))
        frames.append(c)
    return frames


def main():
    src = {
        "idle": "expr/idle_01.png",
        "blink": "expr/blink_01.png",
        "type": "expr2/type_a_01.png",
        "keymash": "expr/keymash_01.png",
        "look": "expr2/look_right_01.png",
        "nod": "expr/nod_01.png",
        "sleep": "expr2/sleep_alt_01.png",
        "rest_a": "expr2/rest_talk_01.png",
        "rest_b": "expr2/rest_alt_01.png",
    }
    cut = {}
    for k, rel in src.items():
        p = os.path.join(GEN, rel)
        if not os.path.exists(p):
            raise SystemExit(f"缺少素材: {p}")
        cut[k] = fit_to_canvas(load_cut(p), int(FH * 0.86))
        print("  loaded", k, cut[k].size)

    os.makedirs(OUT_FRAMES, exist_ok=True)
    os.makedirs(OUT_ATLAS, exist_ok=True)

    actions = {
        "idle": anim_idle(cut["idle"]),
        "type": anim_type(cut["type"]),
        "keymash": anim_keymash(cut["keymash"]),
        "look": anim_look(cut["look"]),
        "nod": anim_nod(cut["nod"]),
        "sleep": anim_sleep(cut["sleep"]),
        "rest": anim_rest(cut["rest_a"], cut["rest_b"]),
    }

    meta, order = {}, []
    for name, frames in actions.items():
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
        json.dump({"cell": [FW, FH], "cols": cols, "rows": rows,
                   "bubble_top": BUBBLE_TOP, "frames": index},
                  f, ensure_ascii=False, indent=2)
    print("atlas:", atlas.size)


if __name__ == "__main__":
    main()