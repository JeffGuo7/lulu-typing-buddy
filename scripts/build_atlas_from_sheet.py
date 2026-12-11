# -*- coding: utf-8 -*-
"""把上游 Codex 图集（8 列 × 11 行，192×208）转成本项目用的格式。

这是「借用素材」的过渡方案：素材来自 czy666chen/lulu（MIT），
以后换成自己画的噜噜时，只需要替换 assets/skin/ 下的图集，
本脚本与运行时都不用改。

行映射（上游行号从 0 开始）：
  0 idle(8)  3 waving(4)  4 jumping(5)  5 failed(8)  6 waiting(6)
  7 running(任务中,6)  8 review(6)  9/10 look(16 向)
"""

from __future__ import annotations

import json
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEET = os.path.join(ROOT, "assets", "skin", "spritesheet.webp")
OUT_DIR = os.path.join(ROOT, "assets", "atlas")
COLS, ROWS = 8, 11

# 本项目的动作名 -> (上游行, 帧数)
MAP = {
    "idle":    (0, 8),
    "type":    (7, 6),      # 上游「执行任务」：双手在胸前，最适合打字
    "keymash": (4, 5),      # 跳起来：慌乱
    "look":    (3, 4),      # 挥手：吸引注意
    "nod":     (6, 6),      # 等待：点头
    "sleep":   (5, 8),      # 失败行里有闭眼垂头的姿态
    "rest":    (3, 4),      # 暂时复用挥手
}

# 上游泳/咖啡杯这些小动作可选
EXTRA = {"review": (8, 6), "run": (7, 6)}


def crop(sheet: Image.Image, row: int, col: int) -> Image.Image:
    cw, ch = sheet.width // COLS, sheet.height // ROWS
    return sheet.crop((col * cw, row * ch, (col + 1) * cw, (row + 1) * ch))


def main():
    sheet = Image.open(SHEET).convert("RGBA")
    cw, ch = sheet.width // COLS, sheet.height // ROWS
    os.makedirs(OUT_DIR, exist_ok=True)

    frames_meta = {}
    rows = list(MAP.items())
    cols = max(n for _, (_, n) in rows)

    atlas = Image.new("RGBA", (cw * cols, ch * len(rows)), (0, 0, 0, 0))
    for r, (name, (src_row, count)) in enumerate(rows):
        for c in range(count):
            cell = crop(sheet, src_row, c)
            atlas.paste(cell, (c * cw, r * ch))
        frames_meta[name] = {"row": r, "count": count}

    atlas.save(os.path.join(OUT_DIR, "lulu_atlas.webp"), lossless=True, quality=100)
    atlas.save(os.path.join(OUT_DIR, "lulu_atlas.png"))
    with open(os.path.join(OUT_DIR, "atlas.json"), "w", encoding="utf-8") as f:
        json.dump({"cell": [cw, ch], "cols": cols, "rows": len(rows),
                   "bubble_top": 40, "frames": frames_meta,
                   "source": "czy666chen/lulu (MIT)"}, f, ensure_ascii=False, indent=2)

    # 托盘图标：待机第一帧裁头像
    head = crop(sheet, 0, 0)
    w, h = head.size
    icon = head.crop((int(w * 0.18), 0, int(w * 0.82), int(h * 0.55))).resize((256, 256), Image.LANCZOS)
    icon.save(os.path.join(OUT_DIR, "icon.png"))
    icon.save(os.path.join(OUT_DIR, "icon.ico"), sizes=[(16, 16), (32, 32), (48, 48), (256, 256)])
    print("atlas:", atlas.size, "cell:", (cw, ch), "actions:", list(frames_meta))


if __name__ == "__main__":
    main()
