# -*- mode: python ; coding: utf-8 -*-
"""Cau hinh dong goi TransDic bang PyInstaller.

Chay:  python -m PyInstaller TransDic.spec --noconfirm

Model 1.3B va glossary KHONG nhung vao .exe ma nam canh file chay,
de nguoi dung sua glossary bang Notepad va de build nhanh.
"""

from pathlib import Path

ROOT = Path(SPECPATH)

# Chi lay module that su can thiet; loai bo torch/transformers/scipy neu co.
EXCLUDES = [
    "torch", "torchvision", "torchaudio", "transformers",
    "scipy", "pandas", "matplotlib", "IPython", "notebook",
    "tkinter", "test", "unittest", "pydoc_data",
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebEngineQuick", "PySide6.Qt3DCore", "PySide6.QtCharts",
    "PySide6.QtDataVisualization", "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets", "PySide6.QtQuick", "PySide6.QtQml",
    "PySide6.QtQuick3D", "PySide6.QtBluetooth", "PySide6.QtNetworkAuth",
    "PySide6.QtPositioning", "PySide6.QtSerialPort", "PySide6.QtTest",
    "PySide6.QtPdf", "PySide6.QtPdfWidgets", "PySide6.QtSql",
    "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtOpenGL",
    "PySide6.QtSpatialAudio", "PySide6.QtRemoteObjects",
    "PySide6.QtSensors", "PySide6.QtStateMachine", "PySide6.QtTextToSpeech",
    "PySide6.QtUiTools", "PySide6.QtWebChannel", "PySide6.QtWebSockets",
]

added = Analysis(
    ["app.py"],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[
        (str(ROOT / "data" / "glossary.v6.json"), "data"),
        (str(ROOT / "data" / "settings.json"), "data"),
        (str(ROOT / "assets" / "icon.png"), "assets"),
    ],
    hiddenimports=[
        "ctranslate2",
        "sentencepiece",
        "huggingface_hub",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=EXCLUDES,
    noarchive=False,
    optimize=1,
)
pyz = PYZ(added.pure, added.zipped_data)

exe = EXE(
    pyz,
    added.scripts,
    [],
    exclude_binaries=True,
    name="TransDic",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=str(ROOT / "assets" / "icon.ico"),
    version=str(ROOT / "assets" / "version_info.txt"),
)

collect = COLLECT(
    exe,
    added.binaries,
    added.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="TransDic",
)
