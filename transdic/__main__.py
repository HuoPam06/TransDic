"""Diem khoi chay ung dung TransDic."""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication


def _selftest() -> int:
    """Kiem tra ban dong goi: nap model, dich thu, ghi ket qua ra file.

    Chay: TransDic.exe --selftest
    Ban windowed khong co console nen ket qua duoc ghi ra selftest.log.
    """
    from .engine import TranslatorEngine
    from .glossary import Glossary
    from .paths import (
        BASE_DIR,
        ensure_data_dir,
        model_dir,
        resolve_glossary_path,
        resolve_variant,
    )

    log_path = BASE_DIR / "selftest.log"
    lines: list[str] = []

    def log(message: str) -> None:
        print(message)
        lines.append(message)

    try:
        ensure_data_dir()
        variant = resolve_variant()
        path = model_dir(variant)
        log(f"variant: {variant}")
        log(f"BASE model dir: {path}")
        log(f"exists: {path.exists()}")

        engine = TranslatorEngine(path)
        engine.load()
        log("model loaded OK")

        glossary_path = resolve_glossary_path()
        glossary = Glossary.load(glossary_path)
        log(f"glossary: {glossary_path.name} ({len(glossary)} terms)")

        result = engine.translate(
            "The patient had acute myocardial infarction. "
            "Please restart the server after deployment.",
            "en",
            "vi",
            glossary=glossary,
        )
        log(f"segments: {result.segments}  elapsed: {result.elapsed:.2f}s")
        log(f"OUTPUT EN->VI: {result.text}")

        # Kiem tra chieu kho (Viet -> Anh) va glossary dung chieu.
        back = engine.translate(
            "Bác sĩ chỉ định chụp mạch vành và theo dõi điện tâm đồ liên tục.",
            "vi",
            "en",
            glossary=glossary,
        )
        log(f"OUTPUT VI->EN: {back.text}")
        lowered = back.text.lower()
        terms_ok = (
            "coronary angiography" in lowered and "electrocardiogram" in lowered
        )
        log(f"VI->EN glossary: {'PASS' if terms_ok else 'FAIL'}")

        ok = (
            bool(result.text.strip())
            and result.segments > 0
            and terms_ok
        )
        log("SELFTEST: " + ("PASS" if ok else "FAIL"))
        return 0 if ok else 1
    except Exception as exc:  # noqa: BLE001 - ghi lai moi loi khi dong goi
        import traceback

        log("SELFTEST: FAIL")
        log(traceback.format_exc())
        return 1
    finally:
        try:
            log_path.write_text("\n".join(lines), encoding="utf-8")
        except OSError:
            pass


def main() -> int:
    if "--selftest" in sys.argv:
        return _selftest()

    from .ui import MainWindow
    from .paths import ICON_PATH
    from .theme import DEFAULT_FONT_PX

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("TransDic")
    app.setOrganizationName("TransDic")
    if ICON_PATH.exists():
        app.setWindowIcon(QIcon(str(ICON_PATH)))

    # Theme duoc MainWindow ap dung theo cai dat / che do he thong.
    base_font = QFont("Segoe UI")
    base_font.setPointSize(max(8, round(DEFAULT_FONT_PX * 0.75)))
    app.setFont(base_font)

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
