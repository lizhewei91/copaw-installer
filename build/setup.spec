# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for CoPaw-SetUp.exe

import sys
import os
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

# SPECPATH is the directory containing this spec file (build/)
# ROOT is the parent directory (copaw-installer/)
ROOT = Path(SPECPATH).parent.resolve()

# Collect customtkinter data
ctk_datas = collect_data_files("customtkinter")
extra_datas = list(ctk_datas)

# Bundle copaw-manager distributable
manager_dist = ROOT / "dist" / "copaw-manager"
if manager_dist.exists():
    for f in manager_dist.rglob("*"):
        if f.is_file():
            rel_parent = str(f.relative_to(manager_dist.parent).parent)
            extra_datas.append((str(f), rel_parent))
    print(f"Bundling copaw-manager from {manager_dist}")
else:
    print(f"WARNING: {manager_dist} not found. Run build_manager_only.ps1 first!")

# Bundle standalone uninstaller
uninstaller_exe = ROOT / "dist" / "CoPaw-Uninstall.exe"
if uninstaller_exe.exists():
    extra_datas.append((str(uninstaller_exe), "."))
    print(f"Bundling CoPaw-Uninstall.exe from {uninstaller_exe}")
else:
    print(f"WARNING: {uninstaller_exe} not found. Run uninstall build step first!")

# Bundle CoPaw source for local install (optional)
# Exclude heavy directories that are not needed at install time:
#   console/node_modules  - build-time only (~500 MB)
#   console/dist          - already copied to src/copaw/console/
#   website/              - docs site, not needed
#   .github/              - CI config, not needed
_EXCLUDE_DIRS = {"node_modules", "dist", "website", ".github", "__pycache__", ".git"}

copaw_src = ROOT / "source" / "CoPaw-0.0.3"
if copaw_src.exists():
    for f in copaw_src.rglob("*"):
        if not f.is_file():
            continue
        # Skip excluded dirs
        if any(part in _EXCLUDE_DIRS for part in f.parts):
            continue
        rel = f.relative_to(copaw_src)
        dest_dir = str(Path("CoPaw-source") / rel.parent)
        extra_datas.append((str(f), dest_dir))
    print(f"Bundling CoPaw source (filtered) from {copaw_src}")
else:
    print("NOTE: CoPaw source not found, will install from PyPI at runtime")

a = Analysis(
    [str(ROOT / "copaw_setup_run.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=extra_datas,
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
        "winreg",
        "installer",
        "installer.core",
        "installer.core.detect",
        "installer.core.installer",
        "installer.core.uninstaller",
        "installer.core.shortcuts",
        "installer.ui",
        "installer.ui.installer_window",
        "installer.ui.uninstall_standalone",
        "installer.core.uninstaller",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "matplotlib", "numpy", "pandas", "scipy",
        "IPython", "jupyter", "notebook",
        "copaw_manager",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

icon_path = str(ROOT / "assets" / "setup.ico")
use_icon = (ROOT / "assets" / "setup.ico").exists()

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="CoPaw-SetUp",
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
