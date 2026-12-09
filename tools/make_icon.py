"""Generate the application icon (dark rounded square + blue drum)."""

from pathlib import Path

from PIL import Image, ImageDraw

S = 1024
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# rounded dark background
d.rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.22), fill=(23, 24, 28, 255))
d.rounded_rectangle([int(S * 0.045)] * 2 + [int(S * 0.955)] * 2,
                    radius=int(S * 0.19), outline=(60, 66, 82, 255), width=int(S * 0.012))

# drum shell
cx, cy = S * 0.5, S * 0.58
rw, rh = S * 0.30, S * 0.135
d.ellipse([cx - rw, cy - rh, cx + rw, cy + rh], fill=(76, 141, 255, 255))
d.rectangle([cx - rw, cy, cx + rw, cy + rh * 1.15], fill=(52, 106, 214, 255))
d.ellipse([cx - rw, cy + rh * 0.35, cx + rw, cy + rh * 1.95], fill=(41, 84, 172, 255))
d.ellipse([cx - rw, cy - rh, cx + rw, cy + rh], fill=(120, 170, 255, 255))
d.ellipse([cx - rw * 0.78, cy - rh * 0.78, cx + rw * 0.78, cy + rh * 0.78],
          fill=(32, 44, 70, 255))
d.ellipse([cx - rw * 0.55, cy - rh * 0.55, cx + rw * 0.55, cy + rh * 0.55],
          fill=(76, 141, 255, 255))

# crossed sticks
w = int(S * 0.032)
for x0, y0, x1, y1 in [
    (S * 0.30, S * 0.78, S * 0.70, S * 0.34),
    (S * 0.70, S * 0.78, S * 0.30, S * 0.34),
]:
    d.line([x0, y0, x1, y1], fill=(240, 244, 255, 255), width=w)
for x, y in [(S * 0.30, S * 0.78), (S * 0.70, S * 0.78)]:
    d.ellipse([x - w * 1.1, y - w * 1.1, x + w * 1.1, y + w * 1.1], fill=(255, 214, 120, 255))

out = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\assets")
out.mkdir(parents=True, exist_ok=True)
png = out / "icon.png"
img.resize((256, 256), Image.LANCZOS).save(png)
img.save(out / "DrumScoreAI.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("wrote", png, "and", out / "DrumScoreAI.ico")
