# -*- coding: utf-8 -*-
"""Lulu 的矢量造型：以「一套菜谱 + 参数」描述角色，而不是逐帧画。

这是从 KuroCat 学到的核心做法：它的猫没有一张图片，全是 SVG 路径，
每套皮肤只是同一套路径换几个颜色参数，所以五套皮肤、六种状态能一次画完。

这里把噜噜也拆成同一套：
  PALETTE  —— 一套配色（换皮肤 = 换这个 dict）
  POSE     —— 一组姿势参数（转头、抬爪、睁眼程度…）
  draw_*   —— 按参数在 400x360 的画布上画出来

任何一帧 = draw(palette, pose)。帧数、角度、表情全由参数算。
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

W, H = 400, 360          # 画布
CX, GROUND = 200, 330    # 角色中心 / 脚底基线

# ---------------------------------------------------------------- 配色
PALETTE = {
    "fur":       "#C89A66",
    "fur_dark":  "#AE8250",
    "fur_light": "#DCB584",
    "outline":   "#4A3526",
    "belly":     "#EACBA0",
    "muzzle":    "#D4A878",
    "ear_in":    "#9C7248",
    "foot":      "#B98A5A",
    "eye":       "#3A2A1F",
    "blush":     "#E39A86",
    "orange":    "#F08A2E",
    "orange_hi": "#FFAE5C",
    "leaf":      "#5A9B4A",
    "white":     "#FFFFFF",
}

OW = 3.2   # 描边粗细


def _hex(c: str, a: float = 1.0) -> str:
    return c if a >= 1.0 else c


# ---------------------------------------------------------------- 姿势
@dataclass(frozen=True)
class Pose:
    breath: float = 0.0        # -1..1 呼吸
    bob: float = 0.0           # 上下浮动（px）
    lean: float = 0.0          # 左右倾斜（度）
    head_turn: float = 0.0     # 头左右偏移（px）
    head_tilt: float = -6.0    # 歪头（度）
    head_y: float = 0.0        # 头上下偏移
    eye_open: float = 1.0      # 0 闭眼 1 睁眼
    eye_look: float = 0.0      # -1..1 横向视线
    eye_scale: float = 1.0     # 瞳孔放大
    mouth: str = "soft"        # soft / open / smile / flat
    brow: float = 0.0          # 0 平 1 皱
    paw_l: float = 0.0         # 左爪抬起 0..1
    paw_r: float = 0.0
    blush: float = 0.0
    ear: float = 0.0           # 耳朵抖动
    shadow: float = 1.0


# ---------------------------------------------------------------- 基础形状
def path_body(p: Pose) -> str:
    """坐姿身体：下宽上窄，两侧鼓出后腿。"""
    k = 1 + 0.012 * p.breath
    rx = 118 * (2 - k)
    top = GROUND - 132 + p.bob
    return (f"M {CX-rx} {GROUND} "
            f"C {CX-rx-6} {top+52} {CX-rx*0.74} {top-16} {CX} {top-16} "
            f"C {CX+rx*0.74} {top-16} {CX+rx+6} {top+52} {CX+rx} {GROUND} Z")


def path_haunch(p: Pose, side: int) -> str:
    """后腿鼓包：坐着的动物两条腿圆滚滚地撑在地上。"""
    hxp = CX + side * 78
    k = 1 + 0.012 * p.breath
    return (f"M {hxp-side*52} {GROUND} "
            f"C {hxp-side*54} {GROUND-64} {hxp+side*10} {GROUND-84} {hxp+side*44} {GROUND-52} "
            f"C {hxp+side*56} {GROUND-24} {hxp+side*44} {GROUND} {hxp+side*30} {GROUND} Z")


def path_head(p: Pose) -> str:
    """头部轮廓：水豚式方脸，吻部直接长在脸上（不另叠色块）。"""
    hx = CX + p.head_turn
    hy = GROUND - 202 + p.bob + p.head_y
    return (f"M {hx-104} {hy+4} "
            f"C {hx-108} {hy-66} {hx-64} {hy-108} {hx} {hy-108} "
            f"C {hx+64} {hy-108} {hx+108} {hy-66} {hx+104} {hy+4} "
            f"C {hx+102} {hy+66} {hx+58} {hy+104} {hx} {hy+104} "
            f"C {hx-58} {hy+104} {hx-102} {hy+66} {hx-104} {hy+4} Z")


def head_center(p: Pose) -> tuple[float, float]:
    return CX + p.head_turn, GROUND - 202 + p.bob + p.head_y


def path_muzzle(p: Pose) -> str:
    """水豚的吻部：方正的一大块，占下半张脸的主要面积。"""
    hx, hy = head_center(p)
    return (f"M {hx-66} {hy+12} C {hx-66} {hy-10} {hx-48} {hy-16} {hx} {hy-16} "
            f"C {hx+48} {hy-16} {hx+66} {hy-10} {hx+66} {hy+12} "
            f"C {hx+66} {hy+46} {hx+42} {hy+62} {hx} {hy+62} "
            f"C {hx-42} {hy+62} {hx-66} {hy+46} {hx-66} {hy+12} Z")


def path_ear(p: Pose, side: int) -> str:
    hx, hy = head_center(p)
    e = p.ear * side
    return (f"M {hx+side*66} {hy-70} "
            f"C {hx+side*88} {hy-96-e*4} {hx+side*112} {hy-92-e*6} {hx+side*112} {hy-64} "
            f"C {hx+side*112} {hy-44} {hx+side*94} {hy-34} {hx+side*72} {hy-42} Z")


def arm_tip(p: Pose, side: int, lift: float) -> tuple[float, float]:
    bx = CX + side * 74 - side * 6
    by = GROUND - 110 + p.bob
    return bx + side * 10, by + 30 - lift * 78


def path_arm(p: Pose, side: int, lift: float) -> str:
    """手臂：从肩部向前下方伸出，lift 控制抬到胸前的高度。"""
    bx = CX + side * 74 - side * 6
    by = GROUND - 110 + p.bob
    tx, ty = arm_tip(p, side, lift)
    return f"M {bx} {by} Q {bx - side*4} {by + 22 - lift*40} {tx:.1f} {ty:.1f}"


def path_foot(p: Pose, side: int) -> str:
    fx = CX + side * 62
    fy = GROUND - 8 + p.bob
    return (f"M {fx-34} {fy} C {fx-34} {fy-22} {fx-16} {fy-28} {fx} {fy-28} "
            f"C {fx+16} {fy-28} {fx+34} {fy-22} {fx+34} {fy} Z")


# ---------------------------------------------------------------- 组装
def _stroke(color: str, w: float = OW) -> str:
    return (f'stroke="{color}" stroke-width="{w}" '
            f'stroke-linejoin="round" stroke-linecap="round"')


def draw_eye(p: Pose, side: int, pal: dict) -> str:
    hx, hy = head_center(p)
    ex = hx + side * 36 + p.eye_look * 6
    ey = hy - 16
    open_k = max(0.06, p.eye_open)
    rx, ry = 11 * p.eye_scale, 13 * p.eye_scale * open_k

    if p.eye_open < 0.16:
        # 闭眼：一条弧线
        return (f'<path d="M {ex-11} {ey} Q {ex} {ey+9} {ex+11} {ey}" fill="none" '
                f'{_stroke(pal["outline"], 3.0)} />')
    out = [f'<ellipse cx="{ex:.1f}" cy="{ey:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{pal["eye"]}"/>']
    out.append(f'<circle cx="{ex-rx*0.34+p.eye_look*2:.1f}" cy="{ey-ry*0.36:.1f}" '
               f'r="{3.6*p.eye_scale:.1f}" fill="{pal["white"]}"/>')
    out.append(f'<circle cx="{ex+rx*0.32:.1f}" cy="{ey+ry*0.34:.1f}" r="{1.6*p.eye_scale:.1f}" '
               f'fill="{pal["white"]}" opacity="0.7"/>')
    return "".join(out)


def draw_mouth(p: Pose, pal: dict) -> str:
    hx, hy = head_center(p)
    mx, my = hx, hy + 30
    if p.mouth == "open":
        return (f'<path d="M {mx-13} {my-4} Q {mx} {my+22} {mx+13} {my-4} Q {mx} {my+2} {mx-13} {my-4} Z" '
                f'fill="#7A3F3A" {_stroke(pal["outline"], 2.4)}/>'
                f'<ellipse cx="{mx}" cy="{my+9}" rx="6.5" ry="4" fill="#D9737A"/>')
    if p.mouth == "smile":
        return (f'<path d="M {mx-14} {my} Q {mx} {my+14} {mx+14} {my}" fill="none" '
                f'{_stroke(pal["outline"], 2.8)} />')
    if p.mouth == "flat":
        return (f'<path d="M {mx-11} {my+3} L {mx+11} {my+3}" fill="none" {_stroke(pal["outline"], 2.8)}/>')
    # soft：小 w 嘴
    return (f'<path d="M {mx} {my-6} L {mx} {my} " fill="none" {_stroke(pal["outline"], 2.6)}/>'
            f'<path d="M {mx-12} {my+2} Q {mx-6} {my+11} {mx} {my+2} Q {mx+6} {my+11} {mx+12} {my+2}" '
            f'fill="none" {_stroke(pal["outline"], 2.6)}/>')


def draw_brow(p: Pose, pal: dict) -> str:
    if p.brow < 0.05:
        return ""
    hx, hy = head_center(p)
    out = []
    for side in (-1, 1):
        bx = hx + side * 36
        by = hy - 44
        inner_y = by + 7 * p.brow
        out.append(f'<path d="M {bx-side*13} {by} L {bx+side*13} {inner_y}" fill="none" '
                   f'{_stroke(pal["outline"], 3.4)} />')
    return "".join(out)


def draw_orange(p: Pose, pal: dict) -> str:
    hx, hy = head_center(p)
    ox, oy = hx + 6, hy - 104
    out = [f'<circle cx="{ox}" cy="{oy}" r="25" fill="{pal["orange"]}" {_stroke(pal["outline"], OW)}/>',
           f'<ellipse cx="{ox-8}" cy="{oy-8}" rx="11" ry="8" fill="{pal["orange_hi"]}" opacity="0.85"/>',
           f'<ellipse cx="{ox-10}" cy="{oy-10}" rx="4.4" ry="2.8" fill="{pal["white"]}" opacity="0.55"/>']
    # 叶子
    out.append(f'<path d="M {ox+8} {oy-22} C {ox+24} {oy-40} {ox+40} {oy-34} {ox+30} {oy-20} '
               f'C {ox+22} {oy-12} {ox+12} {oy-16} {ox+8} {oy-22} Z" fill="{pal["leaf"]}" '
               f'{_stroke(pal["outline"], 2.2)}/>')
    out.append(f'<path d="M {ox+2} {oy-24} L {ox+4} {oy-32}" {_stroke("#7A5A2E", 3.0)}/>')
    return "".join(out)


def draw_character(p: Pose, pal: dict | None = None) -> str:
    pal = pal or PALETTE
    hx, hy = head_center(p)
    tilt = f' transform="rotate({p.head_tilt} {hx} {hy})"'
    lean = f' transform="rotate({p.lean} {CX} {GROUND})"'

    s = []
    s.append(f'<g{lean}>')
    # 地面阴影
    s.append(f'<ellipse cx="{CX}" cy="{GROUND+6}" rx="{92*p.shadow:.1f}" ry="13" '
             f'fill="#000" opacity="0.10"/>')
    # 身体 + 后腿
    s.append(f'<path d="{path_body(p)}" fill="{pal["fur"]}" {_stroke(pal["outline"])}/>')
    for side in (-1, 1):
        s.append(f'<path d="{path_haunch(p, side)}" fill="{pal["fur_dark"]}" '
                 + _stroke(pal["outline"]) + ' />')
    # 肚皮
    s.append(f'<ellipse cx="{CX}" cy="{GROUND-56+p.bob}" rx="66" ry="52" fill="{pal["belly"]}" opacity="0.95"/>')
    # 脚掌
    for side in (-1, 1):
        fx = CX + side * 72
        fy = GROUND - 6 + p.bob
        s.append(f'<ellipse cx="{fx}" cy="{fy}" rx="30" ry="15" fill="{pal["foot"]}" '
                 + _stroke(pal["outline"]) + '/>')
        for t in (-10, 0, 10):
            s.append(f'<path d="M {fx+t} {fy+2} L {fx+t} {fy+11}" ' + _stroke(pal["outline"], 2.2) + ' />')
    # 头（含歪头旋转）
    s.append(f'<g{tilt}>')
    for side in (-1, 1):
        s.append(f'<path d="{path_ear(p, side)}" fill="{pal["fur"]}" {_stroke(pal["outline"])}/>')
        ex_, ey_ = hx + side * 88, hy - 64
        s.append(f'<path d="M {ex_} {ey_-16} C {ex_+side*16} {ey_-34} {ex_+side*34} {ey_-28} '
                 f'{ex_+side*26} {ey_-8} C {ex_+side*18} {ey_+2} {ex_+side*6} {ey_-2} {ex_} {ey_-16} Z" '
                 f'fill="{pal["ear_in"]}" opacity="0.75"/>')
    s.append(f'<path d="{path_head(p)}" fill="{pal["fur"]}" {_stroke(pal["outline"])}/>')
    s.append(f'<path d="{path_muzzle(p)}" fill="{pal["muzzle"]}" opacity="0.95"/>')
    if p.blush > 0.05:
        for side in (-1, 1):
            s.append(f'<ellipse cx="{hx+side*66}" cy="{hy+16}" rx="15" ry="9" '
                     f'fill="{pal["blush"]}" opacity="{0.55*p.blush:.2f}"/>')
    s.append(draw_eye(p, -1, pal))
    s.append(draw_eye(p, 1, pal))
    s.append(draw_brow(p, pal))
    # 鼻子
    s.append(f'<path d="M {hx-13} {hy+12} Q {hx} {hy+4} {hx+13} {hy+12} Q {hx} {hy+26} {hx-13} {hy+12} Z" '
             f'fill="{pal["outline"]}" opacity="0.9"/>')
    s.append(draw_mouth(p, pal))
    s.append(draw_orange(p, pal))
    s.append("</g>")
    # 手臂：粗描边打底 → 肉色填充 → 爪尖
    for side, lift in ((-1, p.paw_l), (1, p.paw_r)):
        d_arm = path_arm(p, side, lift)
        s.append(f'<path d="{d_arm}" fill="none" stroke="{pal["outline"]}" '
                 f'stroke-width="34" stroke-linecap="round"/>')
        s.append(f'<path d="{d_arm}" fill="none" stroke="{pal["fur"]}" '
                 f'stroke-width="28" stroke-linecap="round"/>')
        tipx, tipy = arm_tip(p, side, lift)
        s.append(f'<circle cx="{tipx:.1f}" cy="{tipy:.1f}" r="14.5" fill="{pal["foot"]}" '
                 + _stroke(pal["outline"], 2.4) + ' />')
        s.append(f'<path d="M {tipx-6:.1f} {tipy+6:.1f} L {tipx-6:.1f} {tipy+13:.1f}" '
                 + _stroke(pal["outline"], 2.0) + ' />')
        s.append(f'<path d="M {tipx+2:.1f} {tipy+7:.1f} L {tipx+2:.1f} {tipy+14:.1f}" '
                 + _stroke(pal["outline"], 2.0) + '/>')
    s.append("</g>")
    return "".join(s)