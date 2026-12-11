# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置：pyinstaller lulu-pet.spec"""

from PyInstaller.utils.hooks import collect_data_files

datas = [
    ("assets/atlas", "assets/atlas"),
]

hiddenimports = ["pynput.keyboard._win32", "pynput.mouse._win32"]

a = Analysis(
    ["lulu_pet/__main__.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtQuick",
              "PySide6.QtQml", "PySide6.Qt3DCore", "PySide6.QtMultimedia", "PySide6.QtPdf"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="LuluTypingBuddy",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon="assets/atlas/icon.ico" if __import__("os").path.exists("assets/atlas/icon.ico") else None,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="LuluTypingBuddy")
