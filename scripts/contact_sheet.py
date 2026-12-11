# -*- coding: utf-8 -*-
import os, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FR = os.path.join(ROOT, "assets", "frames")
order = ["idle", "type", "keymash", "sleep", "rest", "look"]
rows = []
for name in order:
    d = os.path.join(FR, name)
    fs = sorted(os.listdir(d))
    picks = fs[:8] if len(fs) <= 8 else [fs[int(i*(len(fs)-1)/7)] for i in range(8)]
    rows.append([Image.open(os.path.join(d, f)).convert("RGBA") for f in picks])
w, h = rows[0][0].size
sc = 0.6
W, H = int(w*sc), int(h*sc)
sheet = Image.new("RGBA", (W*8, H*len(rows)), (246,242,232,255))
for r, row in enumerate(rows):
    for c, im in enumerate(row):
        sheet.alpha_composite(im.resize((W,H), Image.LANCZOS), (c*W, r*H))
out = os.path.join(ROOT, "assets", "contact_sheet.png")
sheet.save(out)
print(out, sheet.size)
