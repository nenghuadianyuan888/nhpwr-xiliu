# -*- coding: utf-8 -*-
"""给机柜透明图加公司名（丝印风格），输出到 assets/img/products"""
import os, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "src_img")
OUT = os.path.join(BASE, "site", "assets", "img", "products")
os.makedirs(OUT, exist_ok=True)

CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
CJK_BLACK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def find_flat_rect(alpha, gray, w, h, pref_y=0.33, pref_x=0.34):
    H, W = alpha.shape
    ys, xs = np.where(alpha > 235)
    if len(xs) == 0:
        return None
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    bw, bh = x1 - x0, y1 - y0
    best, best_score = None, -1e9
    step = max(4, W // 120)
    for yy in range(y0 + int(bh * 0.08), max(y0 + int(bh * 0.08) + 1, y1 - h - int(bh * 0.08)), step):
        for xx in range(x0 + 4, max(x0 + 5, x1 - w - 4), step):
            sub = alpha[yy:yy + h, xx:xx + w]
            if sub.shape != (h, w) or sub.min() < 235:
                continue
            g = gray[yy:yy + h, xx:xx + w]
            if g.mean() < 165 or g.std() > 14:
                continue
            px = (xx - x0) / max(bw, 1)
            py = (yy - y0) / max(bh, 1)
            score = -abs(py - pref_y) * 2.0 - abs(px - pref_x) * 0.8
            if score > best_score:
                best_score, best = score, (xx, yy)
    return best

def add_brand(src_path, dst_path, scale=1.0):
    im = Image.open(src_path).convert("RGBA")
    W, H = im.size
    if W > 900:
        im = im.resize((900, int(H * 900 / W)), Image.LANCZOS)
        W, H = im.size
    arr = np.array(im)
    a = arr[:, :, 3]
    gray = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2])
    lines = [("济南能华机电", 1.0), ("NENGHUA POWER", 0.42)]
    size_main = int(max(13, min(W, H) * 0.044))
    f_main = ImageFont.truetype(CJK, size_main)
    f_sub = ImageFont.truetype(LATIN, max(9, int(size_main * 0.40)))
    tw = int(f_main.getlength(lines[0][0]))
    sub_w = int(f_sub.getlength(lines[1][0]))
    w = max(tw, sub_w) + int(size_main * 0.5)
    h = int(size_main * 1.05 + size_main * 0.55)
    pos = find_flat_rect(a, gray, w, h)
    if W / H > 1.9:
        im.save(dst_path, optimize=True)
        return dst_path
    if not pos:
        pos = (int(W * 0.32), int(H * 0.30))
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x, y = pos
    cx = x + w // 2
    # 主标
    d.text((cx - tw / 2, y), lines[0][0], font=f_main, fill=(40, 78, 132, 185))
    # 细线 + 英文副标
    ly = y + int(size_main * 1.12)
    d.line([(cx - tw / 2, ly), (cx + tw / 2, ly)], fill=(40, 78, 132, 110), width=max(1, size_main // 22))
    d.text((cx - sub_w / 2, ly + int(size_main * 0.12)), lines[1][0], font=f_sub, fill=(72, 88, 106, 175))
    # 轻微模糊让字“贴”在漆面上
    layer = layer.filter(ImageFilter.GaussianBlur(0.35))
    out = Image.alpha_composite(im, layer)
    out.save(dst_path, optimize=True)
    return dst_path

if __name__ == "__main__":
    files = sorted(glob.glob(os.path.join(SRC, "p*.png")), key=lambda p: int(os.path.basename(p)[1:-4]))
    for f in files:
        name = os.path.basename(f)
        add_brand(f, os.path.join(OUT, name))
        print("branded", name)
