"""Giao dien chinh cua TransDic (PySide6)."""

from __future__ import annotations

import threading
import time
from pathlib import Path

from PySide6.QtCore import QObject, QSettings, Qt, QThread, Signal
from PySide6.QtGui import QAction, QFont, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSplitter,
    QStatusBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .downloader import DownloadError, download, has_model
from .engine import LANGUAGES, TranslatorEngine, TranslationCancelled, TranslationResult
from .glossary import Glossary
from .paths import (
    DEFAULT_VARIANT,
    MODEL_VARIANTS,
    SETTINGS_PATH,
    available_variants,
    ensure_data_dir,
    model_dir,
    model_repo,
    resolve_glossary_path,
    resolve_variant,
)
from .settings import load_settings, save_settings
from .theme import (
    DEFAULT_FONT_PX,
    MAX_FONT_PX,
    MIN_FONT_PX,
    apply_theme,
    system_is_dark,
)

PLACEHOLDER = (
    "Dán hoặc gõ văn bản cần dịch ở đây…\n\n"
    "Ctrl+Enter để dịch · Ctrl+Shift+S để đổi chiều"
)


class Worker(QObject):
    """Chay dich trong luong rieng de giao dien khong bi treo."""

    finished = Signal(object)
    failed = Signal(str)
    progress = Signal(int, int)

    def __init__(self, engine: TranslatorEngine, **kwargs) -> None:
        super().__init__()
        self._engine = engine
        self._kwargs = kwargs
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    def run(self) -> None:
        try:
            result = self._engine.translate(
                cancel=self._cancel,
                progress=lambda done, total: self.progress.emit(done, total),
                **self._kwargs,
            )
            self.finished.emit(result)
        except TranslationCancelled:
            self.failed.emit("")
        except Exception as exc:  # noqa: BLE001 - hien thi loi cho nguoi dung
            self.failed.emit(str(exc))


class Loader(QThread):
    """Nap model, hoac tai truoc neu chua co."""

    done = Signal(str)
    status = Signal(str)

    def __init__(
        self, engine: TranslatorEngine, model_path: Path, repo: str
    ) -> None:
        super().__init__()
        self._engine = engine
        self._model_dir = model_path
        self._repo = repo

    def run(self) -> None:
        try:
            if not has_model(self._model_dir):
                download(
                    self._model_dir,
                    self._repo,
                    progress=lambda message: self.status.emit(message),
                )
            self.status.emit("Đang nạp model…")
            self._engine.switch_model(self._model_dir)
            self.done.emit("")
        except DownloadError as exc:
            self.done.emit(str(exc))
        except Exception as exc:  # noqa: BLE001
            self.done.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings = QSettings("TransDic", "TransDic")
        ensure_data_dir()
        self.trans_settings = load_settings(SETTINGS_PATH)
        self.glossary_path = resolve_glossary_path()
        self.variant = resolve_variant(
            self.settings.value("model_variant", DEFAULT_VARIANT, type=str)
        )
        self.engine = TranslatorEngine(model_dir(self.variant))
        self.glossary = Glossary.load(
            self.glossary_path,
            enabled_domains=self.trans_settings.enabled_domains,
        )

        saved_font = self.settings.value("font_px", DEFAULT_FONT_PX, type=int)
        self.font_px = min(MAX_FONT_PX, max(MIN_FONT_PX, saved_font))

        self._thread: QThread | None = None
        self._worker: Worker | None = None
        self._last_input = ""

        self.setWindowTitle("TransDic — Dịch Anh ↔ Việt offline")
        self.resize(1180, 720)
        self.setMinimumSize(860, 520)

        self._build_ui()
        self._build_shortcuts()
        self._restore_state()
        self._start_model_load()

    # ------------------------------------------------------------- giao dien

    def _build_ui(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 14, 16, 10)
        root.setSpacing(12)

        root.addLayout(self._build_header())

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self._build_pane_input())
        splitter.addWidget(self._build_pane_output())
        splitter.setSizes([590, 590])
        root.addWidget(splitter, 1)

        root.addLayout(self._build_footer())
        self.setCentralWidget(central)

        status = QStatusBar()
        status.setSizeGripEnabled(False)
        self.setStatusBar(status)
        self._status_label = QLabel("Đang nạp model…")
        status.addWidget(self._status_label)
        self._counter_label = QLabel("0 ký tự")
        status.addPermanentWidget(self._counter_label)

    def _build_header(self) -> QVBoxLayout:
        box = QVBoxLayout()
        box.setSpacing(8)

        # Hang 1: ten app, chon chieu dich, co chu, giao dien.
        row = QHBoxLayout()
        row.setSpacing(8)

        title = QLabel("TransDic")
        font = QFont()
        font.setPointSize(15)
        font.setWeight(QFont.DemiBold)
        title.setFont(font)
        row.addWidget(title)

        row.addSpacing(10)

        self.lang_combo = QComboBox()
        self.lang_combo.addItem("Anh → Việt", ("en", "vi"))
        self.lang_combo.addItem("Việt → Anh", ("vi", "en"))
        self.lang_combo.setMinimumWidth(150)
        self.lang_combo.currentIndexChanged.connect(self._on_language_changed)
        row.addWidget(self.lang_combo)

        self.swap_button = QPushButton("⇄")
        self.swap_button.setMinimumWidth(40)
        self.swap_button.setToolTip("Đổi chiều dịch (Ctrl+Shift+S)")
        self.swap_button.clicked.connect(self._swap_languages)
        row.addWidget(self.swap_button)

        row.addStretch(1)

        self.theme_button = QPushButton("🌙")
        self.theme_button.setMinimumWidth(40)
        self.theme_button.setToolTip("Chuyển giao diện sáng / tối")
        self.theme_button.clicked.connect(self._toggle_theme)
        row.addWidget(self.theme_button)

        self.font_down = QPushButton("A−")
        self.font_down.setMinimumWidth(40)
        self.font_down.setToolTip("Thu nhỏ chữ (Ctrl+-)")
        self.font_down.clicked.connect(lambda: self._change_font(-1))
        row.addWidget(self.font_down)

        self.font_up = QPushButton("A+")
        self.font_up.setMinimumWidth(40)
        self.font_up.setToolTip("Phóng to chữ (Ctrl+=)")
        self.font_up.clicked.connect(lambda: self._change_font(1))
        row.addWidget(self.font_up)

        box.addLayout(row)

        # Hang 2: tuy chon dich (thuat ngu, model, chat luong).
        options = QHBoxLayout()
        options.setSpacing(8)

        self.glossary_check = QCheckBox()
        self.glossary_check.setChecked(self.trans_settings.use_glossary)
        self.glossary_check.setToolTip(
            f"Bảo vệ thuật ngữ chuyên ngành trong {self.glossary_path.name}"
        )
        self.glossary_check.toggled.connect(self._on_glossary_toggled)
        options.addWidget(self.glossary_check)
        self._update_glossary_label()

        self.model_combo = QComboBox()
        for key in available_variants():
            self.model_combo.addItem(MODEL_VARIANTS[key]["label"], key)
            self.model_combo.setItemData(
                self.model_combo.count() - 1,
                MODEL_VARIANTS[key]["note"],
                Qt.ToolTipRole,
            )
        self.model_combo.setToolTip("Model dịch")
        self.model_combo.currentIndexChanged.connect(self._on_model_changed)
        # Chi hien o chon model khi co tu hai model tro len.
        if self.model_combo.count() > 1:
            options.addWidget(self.model_combo)

        self.quality_combo = QComboBox()
        self.quality_combo.addItem("Cân bằng", 5)
        self.quality_combo.addItem("Nhanh", 1)
        self.quality_combo.addItem("Kỹ", 8)
        self.quality_combo.setToolTip("Số nhánh tìm kiếm khi dịch (beam_size)")
        options.addWidget(self.quality_combo)

        # Chon linh vuc glossary duoc bat (CNPM, Agile, ...).
        self.domain_button = QToolButton()
        self.domain_button.setText("Lĩnh vực")
        self.domain_button.setPopupMode(QToolButton.InstantPopup)
        self.domain_menu = QMenu(self.domain_button)
        self._build_domain_menu()
        self.domain_button.setMenu(self.domain_menu)
        self.domain_button.setToolTip("Bật/tắt nhóm thuật ngữ theo lĩnh vực")
        options.addWidget(self.domain_button)

        options.addStretch(1)
        box.addLayout(options)

        return box

    def _build_domain_menu(self) -> None:
        self.domain_actions: dict[str, QAction] = {}
        enabled = set(self.trans_settings.enabled_domains)
        for domain in self.glossary.domains():
            action = self.domain_menu.addAction(domain)
            action.setCheckable(True)
            action.setChecked(domain in enabled)
            action.toggled.connect(self._on_domains_changed)
            self.domain_actions[domain] = action
        if not self.domain_actions:
            self.domain_button.setEnabled(False)

    def _on_domains_changed(self, _checked: bool = False) -> None:
        enabled = [
            domain for domain, action in self.domain_actions.items() if action.isChecked()
        ]
        self.trans_settings.enabled_domains = enabled
        self.glossary.set_enabled_domains(enabled)
        self._update_glossary_label()
        self._save_settings_file()

    def _on_glossary_toggled(self, checked: bool) -> None:
        self.trans_settings.use_glossary = checked
        self._save_settings_file()

    def _update_glossary_label(self) -> None:
        count = len(self.glossary.enabled_terms())
        self.glossary_check.setText(f"Thuật ngữ ({count})")

    def _save_settings_file(self) -> None:
        try:
            save_settings(self.trans_settings, SETTINGS_PATH)
        except OSError:
            pass

    def _build_pane_input(self) -> QWidget:
        frame = QFrame()
        frame.setObjectName("pane")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        header = QHBoxLayout()
        label = QLabel("Văn bản gốc")
        label.setObjectName("paneTitle")
        header.addWidget(label)
        header.addStretch(1)

        paste = QPushButton("Dán")
        paste.clicked.connect(self._paste)
        header.addWidget(paste)

        clear = QPushButton("Xoá")
        clear.clicked.connect(self._clear_input)
        header.addWidget(clear)
        layout.addLayout(header)

        self.input_edit = QPlainTextEdit()
        self.input_edit.setPlaceholderText(PLACEHOLDER)
        self.input_edit.setTabChangesFocus(True)
        self.input_edit.textChanged.connect(self._on_input_changed)
        layout.addWidget(self.input_edit, 1)
        return frame

    def _build_pane_output(self) -> QWidget:
        frame = QFrame()
        frame.setObjectName("pane")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        header = QHBoxLayout()
        label = QLabel("Bản dịch")
        label.setObjectName("paneTitle")
        header.addWidget(label)
        header.addStretch(1)

        self.copy_button = QPushButton("Sao chép")
        self.copy_button.clicked.connect(self._copy_output)
        header.addWidget(self.copy_button)
        layout.addLayout(header)

        self.output_edit = QPlainTextEdit()
        self.output_edit.setReadOnly(True)
        self.output_edit.setPlaceholderText("Kết quả sẽ hiện ở đây")
        layout.addWidget(self.output_edit, 1)
        return frame

    def _build_footer(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(10)

        self.translate_button = QPushButton("Dịch  (Ctrl+Enter)")
        self.translate_button.setObjectName("primary")
        self.translate_button.setMinimumHeight(38)
        self.translate_button.setMinimumWidth(170)
        self.translate_button.clicked.connect(self._start_translation)
        row.addWidget(self.translate_button)

        self.cancel_button = QPushButton("Huỷ")
        self.cancel_button.setMinimumHeight(38)
        self.cancel_button.setVisible(False)
        self.cancel_button.clicked.connect(self._cancel_translation)
        row.addWidget(self.cancel_button)

        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setVisible(False)
        row.addWidget(self.progress, 1)

        self.info_label = QLabel("Sẵn sàng")
        self.info_label.setObjectName("info")
        self.info_label.setMinimumWidth(180)
        row.addWidget(self.info_label)

        return row

    def _build_shortcuts(self) -> None:
        for keys in ("Ctrl+Return", "Ctrl+Enter"):
            QShortcut(QKeySequence(keys), self, self._start_translation)
        QShortcut(QKeySequence("Ctrl+Shift+S"), self, self._swap_languages)
        QShortcut(QKeySequence("Ctrl+Shift+C"), self, self._copy_output)
        QShortcut(QKeySequence("Esc"), self, self._cancel_translation)
        QShortcut(QKeySequence("Ctrl+="), self, lambda: self._change_font(1))
        QShortcut(QKeySequence("Ctrl++"), self, lambda: self._change_font(1))
        QShortcut(QKeySequence("Ctrl+-"), self, lambda: self._change_font(-1))
        QShortcut(QKeySequence("Ctrl+0"), self, self._reset_font)

    # ---------------------------------------------------------------- trang thai

    def _restore_state(self) -> None:
        index = self.settings.value("language_index", 0, type=int)
        if 0 <= index < self.lang_combo.count():
            self.lang_combo.setCurrentIndex(index)
        quality = self.settings.value(
            "beam_size", self.trans_settings.beam_size, type=int
        )
        pos = self.quality_combo.findData(quality)
        if pos >= 0:
            self.quality_combo.setCurrentIndex(pos)
        model_pos = self.model_combo.findData(self.variant)
        if model_pos >= 0:
            self.model_combo.blockSignals(True)
            self.model_combo.setCurrentIndex(model_pos)
            self.model_combo.blockSignals(False)

        # "auto" = theo Windows; con lai la lua chon tay cua nguoi dung.
        saved = self.settings.value("theme", "auto", type=str)
        if saved == "dark":
            self.dark = True
        elif saved == "light":
            self.dark = False
        else:
            self.dark = system_is_dark(QApplication.instance())
        self._apply_theme()

    def _toggle_theme(self) -> None:
        self.dark = not self.dark
        self.settings.setValue("theme", "dark" if self.dark else "light")
        self._apply_theme()

    def _change_font(self, delta: int) -> None:
        self.font_px = min(MAX_FONT_PX, max(MIN_FONT_PX, self.font_px + delta))
        self._apply_theme()

    def _reset_font(self) -> None:
        self.font_px = DEFAULT_FONT_PX
        self._apply_theme()

    def _apply_theme(self) -> None:
        apply_theme(QApplication.instance(), self.dark, self.font_px)
        self.theme_button.setText("☀" if self.dark else "🌙")
        self.theme_button.setToolTip(
            "Chuyển sang giao diện sáng" if self.dark else "Chuyển sang giao diện tối"
        )
        self.font_down.setEnabled(self.font_px > MIN_FONT_PX)
        self.font_up.setEnabled(self.font_px < MAX_FONT_PX)
        self.settings.setValue("font_px", self.font_px)

    def _save_state(self) -> None:
        self.settings.setValue("language_index", self.lang_combo.currentIndex())
        self.settings.setValue("beam_size", self.quality_combo.currentData())
        self.settings.setValue("use_glossary", self.glossary_check.isChecked())
        self.settings.setValue("model_variant", self.variant)
        self.trans_settings.beam_size = int(self.quality_combo.currentData())
        self.trans_settings.use_glossary = self.glossary_check.isChecked()
        self._save_settings_file()

    def closeEvent(self, event) -> None:  # noqa: N802 - API Qt
        self._save_state()
        if self._worker is not None:
            self._worker.cancel()
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait(3000)
        super().closeEvent(event)

    def _start_model_load(self) -> None:
        self.translate_button.setEnabled(False)
        self.model_combo.setEnabled(False)

        self._loader = Loader(
            self.engine, model_dir(self.variant), model_repo(self.variant)
        )
        self._loader.done.connect(self._on_model_loaded)
        self._loader.status.connect(self._status_label.setText)
        self._loader.start()

    def _on_model_changed(self) -> None:
        variant = self.model_combo.currentData()
        if variant == self.variant:
            return
        self.variant = variant
        self.settings.setValue("model_variant", variant)
        self._status_label.setText("Đang đổi model…")
        self._start_model_load()

    def _on_model_loaded(self, error: str) -> None:
        self.model_combo.setEnabled(True)
        if error:
            self._status_label.setText("Không nạp được model")
            QMessageBox.critical(
                self,
                "Không nạp được model",
                f"{error}\n\nĐường dẫn mong đợi:\n{model_dir(self.variant)}",
            )
            return
        self.translate_button.setEnabled(True)
        self._status_label.setText("Sẵn sàng — xử lý hoàn toàn trên máy")

    # ----------------------------------------------------------------- hanh dong

    def _direction(self) -> tuple[str, str]:
        return self.lang_combo.currentData()

    def _on_language_changed(self) -> None:
        source, target = self._direction()
        self.input_edit.setPlaceholderText(
            "Nhập văn bản tiếng Anh…" if source == "en" else "Nhập văn bản tiếng Việt…"
        )
        # Doi chieu thi ban dich cu tro thanh van ban goc.
        if self.output_edit.toPlainText().strip():
            self.input_edit.setPlainText(self.output_edit.toPlainText())
            self.output_edit.clear()

    def _swap_languages(self) -> None:
        self.lang_combo.setCurrentIndex(1 - self.lang_combo.currentIndex())

    def _paste(self) -> None:
        text = QApplication.clipboard().text()
        if text:
            self.input_edit.setPlainText(text)

    def _clear_input(self) -> None:
        self.input_edit.clear()
        self.output_edit.clear()
        self.info_label.setText("")

    def _copy_output(self) -> None:
        text = self.output_edit.toPlainText()
        if not text:
            return
        QApplication.clipboard().setText(text)
        self._status_label.setText("Đã sao chép bản dịch")

    def _on_input_changed(self) -> None:
        text = self.input_edit.toPlainText()
        self._counter_label.setText(f"{len(text):,} ký tự".replace(",", "."))

    def _start_translation(self) -> None:
        if self._worker is not None:
            return
        if not self.engine.is_ready:
            self._status_label.setText("Model chưa nạp xong…")
            return

        text = self.input_edit.toPlainText()
        if not text.strip():
            return
        if text == self._last_input and self.output_edit.toPlainText().strip():
            return

        source, target = self._direction()
        self._last_input = text
        self._set_busy(True)
        self.progress.setRange(0, 0)
        self.info_label.setText("Đang dịch…")

        self._thread = QThread()
        self._worker = Worker(
            self.engine,
            text=text,
            source=source,
            target=target,
            glossary=self.glossary,
            use_glossary=self.glossary_check.isChecked(),
            beam_size=int(self.quality_combo.currentData()),
            settings=self.trans_settings.merged(
                beam_size=int(self.quality_combo.currentData())
            ),
        )
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._thread.start()

    def _on_progress(self, done: int, total: int) -> None:
        if total <= 0:
            return
        self.progress.setRange(0, total)
        self.progress.setValue(done)

    def _on_finished(self, result: TranslationResult) -> None:
        self._teardown_thread()
        self.output_edit.setPlainText(result.text)
        self._set_busy(False)
        speed = result.segments / result.elapsed if result.elapsed > 0 else 0
        self.info_label.setText(
            f"{result.segments} câu · {result.elapsed:.1f}s · {speed:.1f} câu/s"
        )
        self._status_label.setText("Hoàn tất")

    def _on_failed(self, message: str) -> None:
        self._teardown_thread()
        self._set_busy(False)
        if not message:
            self._status_label.setText("Đã huỷ")
            self.info_label.setText("")
            return
        self._status_label.setText("Lỗi khi dịch")
        self.info_label.setText("")
        QMessageBox.warning(self, "Lỗi dịch", message)

    def _cancel_translation(self) -> None:
        if self._worker is not None:
            self._worker.cancel()
            self._status_label.setText("Đang huỷ…")

    def _teardown_thread(self) -> None:
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait(5000)
            self._thread = None
        self._worker = None

    def _set_busy(self, busy: bool) -> None:
        self.translate_button.setEnabled(not busy)
        self.cancel_button.setVisible(busy)
        self.progress.setVisible(busy)
        self.input_edit.setReadOnly(busy)
        # Khong cho doi model giua luc dang dich (se go model dang dung).
        self.model_combo.setEnabled(not busy and self.engine.is_ready)
        if not busy:
            self.progress.setRange(0, 100)
            self.progress.setValue(0)
