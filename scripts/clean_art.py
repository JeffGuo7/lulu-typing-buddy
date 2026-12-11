# -*- coding: utf-8 -*-
"""把生图产出的白底 PNG 处理成透明图，并报告主体包围盒与基准线。

关键：所有动作必须共用同一套裁切框和缩放，否则动画会抖。
这里先分析，再统一 apply。
"""

import json
import os
import sys

from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def whiteness(rgb):
    r, g, b = rgb[:3]
    return (r + g + b) / 3


def alpha_from_white(img, lo=228, hi=248):
    """按亮度做软抠图：纯白 → 全透明，深色 → 不透明。"""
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


def analyze(paths):
    report = {}
    for p in paths:
        img = Image.open(p).convert("RGBA")
        cut = alpha_from_white(img)
        bb = bbox_of(cut)
        report[os.path.relpath(p, ROOT)] = {
            "size": img.size, "bbox": bb,
            "bbox_w": bb[2] - bb[0] if bb else 0,
            "bbox_h": bb[3] - bb[1] if bb else 0,
        }
    return report


def main():
    paths = sys.argv[1:]
    rep = analyze(paths)
    out = os.path.join(ROOT, "assets", "gen", "bbox_report.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
    for k, v in rep.items():
        print(f"{k}: {v['size']} bbox={v['bbox']} w={v['bbox_w']} h={v['bbox_h']}")
    print("saved:", out)


if __name__ == "__main__":
    main()
