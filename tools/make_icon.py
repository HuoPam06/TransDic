"""Tao icon .ico cho TransDic (nen xanh, chu T trang, mui ten hai chieu)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(parents=True, exist_ok=True)

SIZE = 256
BLUE_TOP = (59, 130, 246)
BLUE_BOTTOM = (29, 78, 216)


def rounded_mask(size: int, radius: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    return mask


def vertical_gradient(size: int, top: tuple, bottom: tuple) -> Image.Image:
    image = Image.new("RGB", (size, size))
    draw = ImageDraw.Draw(image)
    for y in range(size):
        t = y / max(size - 1, 1)
        color = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.line([(0, y), (size, y)], fill=color)
    return image


def load_font(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_icon(size: int = SIZE) -> Image.Image:
    base = vertical_gradient(size, BLUE_TOP, BLUE_BOTTOM)
    base.putalpha(rounded_mask(size, radius=int(size * 0.22)))

    draw = ImageDraw.Draw(base)

    # Chu "T" lon o nua tren.
    font = load_font(int(size * 0.52))
    text = "T"
    box = draw.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    draw.text(
        ((size - tw) / 2 - box[0], size * 0.06 - box[1]),
        text,
        font=font,
        fill=(255, 255, 255, 255),
    )

    # Mui ten hai chieu o nua duoi.
    cx, cy = size / 2, size * 0.74
    half = size * 0.24
    stroke = max(2, int(size * 0.045))
    arrow = (255, 255, 255, 230)
    draw.line([(cx - half, cy - size * 0.045), (cx + half, cy - size * 0.045)],
              fill=arrow, width=stroke)
    draw.line([(cx - half, cy + size * 0.045), (cx + half, cy + size * 0.045)],
              fill=arrow, width=stroke)

    tip = size * 0.075
    # Mui ten phai (hang tren)
    draw.polygon(
        [(cx + half, cy - size * 0.045),
         (cx + half - tip, cy - size * 0.045 - tip * 0.8),
         (cx + half - tip, cy - size * 0.045 + tip * 0.8)],
        fill=arrow,
    )
    # Mui ten trai (hang duoi)
    draw.polygon(
        [(cx - half, cy + size * 0.045),
         (cx - half + tip, cy + size * 0.045 - tip * 0.8),
         (cx - half + tip, cy + size * 0.045 + tip * 0.8)],
        fill=arrow,
    )

    return base


def main() -> int:
    icon = draw_icon()
    png_path = OUT / "icon.png"
    ico_path = OUT / "icon.ico"
    icon.save(png_path)
    icon.save(ico_path, sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                               (64, 64), (128, 128), (256, 256)])
    print("wrote", png_path)
    print("wrote", ico_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
