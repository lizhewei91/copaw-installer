# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for CoPaw-Uninstall.exe

from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

ROOT = Path(SPECPATH).parent.resolve()

ctk_datas = collect_data_files("customtkinter")
extra_datas = list(ctk_datas)

a = Analysis(
    [str(ROOT / "copaw_uninstall_run.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=extra_datas,
    hiddenimports=[
        "customtkinter",
        "darkdetect",
        "psutil",
        "tkinter",
        "tkinter.ttk",
        "winreg",
        "installer",
        "installer.core",
        "installer.core.detect",
        "installer.core.uninstaller",
        "installer.core.shortcuts",
        "installer.ui",
        "installer.ui.uninstall_standalone",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "matplotlib", "numpy", "pandas", "scipy",
        "IPython", "jupyter", "requests",
        "copaw_manager",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

icon_path = str(ROOT / "assets" / "uninstall.ico")
use_icon = (ROOT / "assets" / "uninstall.ico").exists()

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="CoPaw-Uninstall",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_path if use_icon else None,
)
