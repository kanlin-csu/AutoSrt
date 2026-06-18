# -*- coding: utf-8 -*-
"""產生應用程式圖示 app.ico(自動字幕轉檔校對 / H2C 工作室)"""
from PIL import Image, ImageDraw

S = 256
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# --- 圓角漸層底(深藍 → 青) ---
top = (24, 49, 83)      # #183153
bot = (16, 116, 146)    # #107492
grad = Image.new("RGB", (1, S))
for y in range(S):
    t = y / (S - 1)
    grad.putpixel((0, y), tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
grad = grad.resize((S, S))
mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle([8, 8, S - 8, S - 8], radius=54, fill=255)
img.paste(grad, (0, 0), mask)

# --- 字幕框(白色半透明面板)---
panel = [44, 60, S - 44, S - 78]
d.rounded_rectangle(panel, radius=22, fill=(255, 255, 255, 235))

# --- 字幕線條(青色,長短不一,代表字幕文字)---
cap = (28, 121, 184)
x0, x1 = panel[0] + 20, panel[2] - 20
rows = [
    (panel[1] + 34, x0, x1 - 18),
    (panel[1] + 70, x0, x1),
    (panel[1] + 106, x0, x1 - 46),
]
for cy, a, b in rows:
    d.rounded_rectangle([a, cy, b, cy + 16], radius=8, fill=cap)

# --- 綠色校對勾徽章(右下角,代表「校對」)---
cx, cy, r = S - 70, S - 70, 40
d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(46, 160, 67, 255),
          outline=(255, 255, 255, 255), width=6)
d.line([(cx - 17, cy + 1), (cx - 4, cy + 15), (cx + 19, cy - 15)],
       fill=(255, 255, 255, 255), width=9, joint="curve")

# --- 輸出多尺寸 .ico + 預覽 png ---
img.save("app.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
img.save("app_icon_preview.png")
print("OK -> app.ico, app_icon_preview.png")
