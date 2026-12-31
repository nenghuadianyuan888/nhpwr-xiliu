# -*- coding: utf-8 -*-
"""生成 1200x630 分享图 og.jpg（系留电源）"""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1200, 630
CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
CJK_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"


def bg():
    im = Image.new("RGB", (W, H), (10, 31, 66))
    d = ImageDraw.Draw(im)
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=(18, 45, 86), width=1)
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=(18, 45, 86), width=1)
    # 右下角蓝色光晕
    return im
    for i in range(240, 0, -8):
        d.ellipse([W - 320 - i, H - 260 - i, W - 320 + i, H - 260 + i], fill=(12 + i // 12, 40 + i // 6, 92 + i // 3))
    return im


im = bg()
d = ImageDraw.Draw(im)
d.rectangle([60, 96, 150, 104], fill=(92, 170, 255))
f1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
d.text((60, 120), "TETHERED UAV POWER", font=f1, fill=(125, 195, 255))
f2 = ImageFont.truetype(CJK_B, 62)
d.text((58, 170), "无人机系留电源", font=f2, fill=(255, 255, 255))
f3 = ImageFont.truetype(CJK_B, 52)
d.text((58, 262), "地面 DC 0–2000V", font=f3, fill=(120, 190, 255))
d.text((58, 330), "机载 DC 0–1000V", font=f3, fill=(120, 190, 255))
f4 = ImageFont.truetype(CJK, 30)
d.text((60, 415), "800V / 1000V / 1500V / 2000V · 3–60kW", font=f4, fill=(210, 224, 244))
f5 = ImageFont.truetype(CJK, 34)
d.text((60, 510), "济南能华机电设备有限公司", font=f5, fill=(255, 255, 255))
f6 = ImageFont.truetype(CJK, 26)
d.text((60, 560), "xiliu.nhpwr.com  |  18766446695", font=f6, fill=(150, 172, 205))

# 产品图
p = Image.open(os.path.join(BASE, "src_img/products/p19.png")).convert("RGBA")
ph = 520
p = p.resize((int(p.width * ph / p.height), ph), Image.LANCZOS)
shadow = Image.new("RGBA", p.size, (0, 0, 0, 0))
im.paste(p, (W - p.width - 40, H - ph - 40), p)
im.save(os.path.join(BASE, "src_img/og.jpg"), quality=88, optimize=True)
print("og saved", im.size)
