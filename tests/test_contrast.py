"""Do tuong phan thuc te bang cach chup anh cua so o ca hai theme."""

import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from transdic.theme import apply_theme
from transdic.ui import MainWindow

OUT = Path(r"D:\OpenCode\TransDic\tests\shots")
OUT.mkdir(parents=True, exist_ok=True)


def luminance(rgb):
    def channel(value):
        value /= 255.0
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg, bg):
    a, b = luminance(fg), luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def darkest_and_lightest(image):
    """Tim mau chu dam nhat va mau nen pho bien nhat trong anh."""
    from collections import Counter

    counts = Counter()
    for y in range(0, image.height(), 3):
        for x in range(0, image.width(), 3):
            counts[image.pixelColor(x, y).rgb() & 0xFFFFFF] += 1
    if not counts:
        return None, None
    bg = counts.most_common(1)[0][0]
    bg_rgb = ((bg >> 16) & 255, (bg >> 8) & 255, bg & 255)
    bg_lum = luminance(bg_rgb)

    extreme = None
    for value in counts:
        rgb = ((value >> 16) & 255, (value >> 8) & 255, value & 255)
        if extreme is None:
            extreme = rgb
            continue
        if abs(luminance(rgb) - bg_lum) > abs(luminance(extreme) - bg_lum):
            extreme = rgb
    return bg_rgb, extreme


def run():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.input_edit.setPlainText(
        "The patient was admitted with acute myocardial infarction.\n"
        "Please restart the server after deployment."
    )
    window.show()

    results = []

    def capture(name, dark):
        apply_theme(app, dark)
        window.dark = dark
        window._apply_theme()
        app.processEvents()
        pixmap = window.grab()
        image = pixmap.toImage()
        path = OUT / f"{name}.png"
        image.save(str(path))
        bg, fg = darkest_and_lightest(image)
        ratio = contrast(fg, bg) if bg and fg else 0
        results.append((name, bg, fg, ratio, path))
        print(f"{name:6s} bg={bg} fg={fg} contrast={ratio:.2f}:1")

    QTimer.singleShot(1500, lambda: capture("light", False))
    QTimer.singleShot(2500, lambda: capture("dark", True))
    QTimer.singleShot(3500, app.quit)
    app.exec()

    print()
    ok = True
    for name, bg, fg, ratio, path in results:
        verdict = "PASS" if ratio >= 4.5 else "FAIL"
        if ratio < 4.5:
            ok = False
        print(f"{name:6s} {verdict}  {ratio:.2f}:1  -> {path}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(run())
