"""Kiem tra tung widget: chu co thuc su hien ra tren nen khong.

Chup truc tiep tung widget (widget.grab()) de khong phu thuoc vao viec
anh xa toa do, va do tuong phan WCAG giua mau chu va mau nen.
"""

import sys
from collections import Counter
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from transdic.ui import MainWindow

OUT = Path(r"D:\OpenCode\TransDic\tests\shots")
OUT.mkdir(parents=True, exist_ok=True)

MIN_CONTRAST = 4.5
MIN_TEXT_SHARE = 0.20  # % diem anh phai la chu, de biet chu co hien ra that


def luminance(rgb):
    def ch(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    return 0.2126 * ch(rgb[0]) + 0.7152 * ch(rgb[1]) + 0.0722 * ch(rgb[2])


def contrast(fg, bg):
    a, b = luminance(fg), luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def analyse(image):
    counts = Counter()
    total = 0
    for y in range(image.height()):
        for x in range(image.width()):
            counts[image.pixelColor(x, y).rgb() & 0xFFFFFF] += 1
            total += 1
    if not total:
        return None

    bg_value = counts.most_common(1)[0][0]
    bg = ((bg_value >> 16) & 255, (bg_value >> 8) & 255, bg_value & 255)
    bg_lum = luminance(bg)

    text_pixels = 0
    best_delta = 0.0
    extreme = bg
    for value, count in counts.items():
        rgb = ((value >> 16) & 255, (value >> 8) & 255, value & 255)
        delta = abs(luminance(rgb) - bg_lum)
        if delta > 0.10:
            text_pixels += count
        if delta > best_delta:
            best_delta = delta
            extreme = rgb

    return bg, extreme, contrast(extreme, bg), 100.0 * text_pixels / total


def run():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.resize(1100, 700)
    window.input_edit.setPlainText(
        "The patient was admitted with acute myocardial infarction.\n"
        "Please restart the server after deployment."
    )
    window.output_edit.setPlainText(
        "Bệnh nhân được nhập viện với nhồi máu cơ tim cấp.\n"
        "Vui lòng khởi động lại máy chủ sau khi triển khai."
    )
    window.show()

    targets = {
        "input box": lambda: window.input_edit,
        "output box": lambda: window.output_edit,
        "translate btn": lambda: window.translate_button,
        "copy btn": lambda: window.copy_button,
        "lang combo": lambda: window.lang_combo,
        "glossary chk": lambda: window.glossary_check,
        "status bar": lambda: window.statusBar(),
        "info label": lambda: window.info_label,
        "pane title": lambda: window.findChild(type(window.info_label), "paneTitle"),
    }

    report = []
    failures = []

    def capture(name, dark):
        window.dark = dark
        window._apply_theme()
        app.processEvents()
        app.processEvents()

        print(f"\n=== {name.upper()} ===")
        shot = window.grab()
        shot.save(str(OUT / f"window-{name}.png"))

        for label, getter in targets.items():
            widget = getter()
            if widget is None or not widget.isVisible():
                continue
            image = widget.grab().toImage()
            data = analyse(image)
            if data is None:
                continue
            bg, fg, ratio, share = data
            ok = ratio >= MIN_CONTRAST and share >= MIN_TEXT_SHARE
            verdict = "OK  " if ok else "BAD "
            print(
                f"  {verdict}{label:14s} bg={str(bg):18s} fg={str(fg):18s} "
                f"contrast={ratio:5.1f}:1 text={share:5.1f}%"
            )
            report.append((name, label, ratio, share, ok))
            if not ok:
                failures.append((name, label, ratio, share))

    QTimer.singleShot(1200, lambda: capture("light", False))
    QTimer.singleShot(2500, lambda: capture("dark", True))
    QTimer.singleShot(3600, app.quit)
    app.exec()

    print()
    if failures:
        print(f"FAILED {len(failures)} widget(s):")
        for name, label, ratio, share in failures:
            print(f"  {name}/{label}: contrast={ratio:.1f}:1 text={share:.1f}%")
        return 1
    print(f"All {len(report)} widgets pass: contrast >= {MIN_CONTRAST}:1, text visible.")
    return 0


if __name__ == "__main__":
    sys.exit(run())
