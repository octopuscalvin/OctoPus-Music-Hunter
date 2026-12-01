"""Generate assets/icon.ico — near-black rounded tile, silver radar rings, soft pink core."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

S = 1024
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([40, 40, S - 40, S - 40], radius=220, fill=(18, 19, 21, 255), outline=(255, 255, 255, 34), width=10)
c = S // 2
for r, a, w in [(330, 70, 18), (235, 110, 18), (140, 160, 18)]:
    d.ellipse([c - r, c - r, c + r, c + r], outline=(214, 217, 222, a), width=w)
# sweep line
d.line([c, c, c + 250, c - 250], fill=(236, 237, 238, 200), width=22)
glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
g = ImageDraw.Draw(glow)
g.ellipse([c - 120, c - 120, c + 120, c + 120], fill=(243, 180, 201, 150))
glow = glow.filter(ImageFilter.GaussianBlur(60))
img = Image.alpha_composite(img, glow)
d = ImageDraw.Draw(img)
d.ellipse([c - 62, c - 62, c + 62, c + 62], fill=(243, 180, 201, 255))
d.ellipse([c + 215, c - 285, c + 285, c - 215], fill=(236, 237, 238, 255))
out = Path(__file__).resolve().parent.parent / "assets"
img.save(out / "icon.png")
img.save(out / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("ok")
