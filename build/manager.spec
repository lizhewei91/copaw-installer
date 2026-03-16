# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for copaw-manager.exe

import sys
import os
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_all

block_cipher = None

# SPECPATH is the directory containing this spec file (build/)
# ROOT is the parent directory (copaw-installer/)
ROOT = Path(SPECPATH).parent.resolve()

# Collect customtkinter data files
ctk_datas = collect_data_files("customtkinter")

a = Analysis(
    [str(ROOT / "copaw_manager_run.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[
        *ctk_datas,
    ],
    hiddenimports=[
        "customtkinter",
        "darkdetect",
        "packaging",
        "psutil",
        "requests",
        "urllib3",
        "certifi",
        "charset_normalizer",
        "idna",
        "tkinter",
        "tkinter.ttk",
        "tkinter.filedialog",
        "tkinter.messagebox",
        "PIL",
        "PIL.Image",
        "copaw_manager",
        "copaw_manager.core",
        "copaw_manager.core.config",
        "copaw_manager.core.service",
        "copaw_manager.core.health",
        "copaw_manager.ui",
        "copaw_manager.ui.main_window",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "matplotlib", "numpy", "pandas", "scipy",
        "IPython", "jupyter", "notebook",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="copaw-manager",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "assets" / "manager.ico") if (ROOT / "assets" / "manager.ico").exists() else None,
    version_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="copaw-manager",
)
