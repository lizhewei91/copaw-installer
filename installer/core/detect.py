# -*- coding: utf-8 -*-
"""Detect whether CoPaw is already installed."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Optional

_APPDATA_DIR = Path(os.environ.get("APPDATA", Path.home())) / "CoPaw"
_INSTALL_INFO_FILE = _APPDATA_DIR / "install_info.json"
_DEFAULT_INSTALL_DIR = Path.home() / ".copaw"
_REGISTRY_KEY = r"Software\CoPaw"


def _check_registry() -> Optional[str]:
    """Return install_dir from registry, or None."""
    if sys.platform != "win32":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REGISTRY_KEY) as key:
            value, _ = winreg.QueryValueEx(key, "InstallDir")
            return value
    except Exception:
        return None


def _check_install_info() -> Optional[dict]:
    """Return install info dict from JSON file, or None."""
    if _INSTALL_INFO_FILE.exists():
        try:
            return json.loads(_INSTALL_INFO_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return None


def _check_default_path() -> Optional[str]:
    """Check default install path."""
    copaw_exe = _DEFAULT_INSTALL_DIR / "venv" / "Scripts" / "copaw.exe"
    if copaw_exe.exists():
        return str(_DEFAULT_INSTALL_DIR)
    return None


def is_installed() -> bool:
    """Return True if CoPaw appears to be installed."""
    return get_install_info() is not None


def get_install_info() -> Optional[dict]:
    """Return dict with install info, or None if not installed."""
    # 1. Try install info file (most reliable)
    info = _check_install_info()
    if info:
        install_dir = Path(info.get("install_dir", ""))
        copaw_exe = install_dir / "venv" / "Scripts" / "copaw.exe"
        if copaw_exe.exists():
            return info

    # 2. Try registry
    reg_dir = _check_registry()
    if reg_dir:
        copaw_exe = Path(reg_dir) / "venv" / "Scripts" / "copaw.exe"
        if copaw_exe.exists():
            return {"install_dir": reg_dir, "version": "unknown", "source": "registry"}

    # 3. Try default path
    default = _check_default_path()
    if default:
        return {"install_dir": default, "version": "unknown", "source": "default"}

    return None


def get_installed_version(install_dir: str) -> str:
    """Try to get the installed CoPaw version."""
    try:
        copaw_exe = Path(install_dir) / "venv" / "Scripts" / "copaw.exe"
        if copaw_exe.exists():
            import subprocess
            result = subprocess.run(
                [str(copaw_exe), "--version"],
                capture_output=True, text=True, timeout=10
            )
            output = (result.stdout + result.stderr).strip()
            for line in output.splitlines():
                if "copaw" in line.lower() or line.strip():
                    return line.strip()
    except Exception:
        pass
    return "未知版本"


def write_install_info(install_dir: str, version: str = ""):
    """Write installation info to disk and registry."""
    _APPDATA_DIR.mkdir(parents=True, exist_ok=True)
    info = {
        "install_dir": install_dir,
        "version": version,
        "source": "copaw-setup",
    }
    _INSTALL_INFO_FILE.write_text(
        json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Write registry key
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, _REGISTRY_KEY) as key:
                winreg.SetValueEx(key, "InstallDir", 0, winreg.REG_SZ, install_dir)
                winreg.SetValueEx(key, "Version", 0, winreg.REG_SZ, version)
                uninstall_exe = str(
                    Path(install_dir) / "CoPaw-Uninstall.exe"
                )
                winreg.SetValueEx(
                    key, "UninstallString", 0, winreg.REG_SZ,
                    f'"{uninstall_exe}"'
                )
        except Exception:
            pass


def delete_install_info():
    """Remove installation record from disk and registry."""
    if _INSTALL_INFO_FILE.exists():
        _INSTALL_INFO_FILE.unlink(missing_ok=True)

    if sys.platform == "win32":
        try:
            import winreg
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, _REGISTRY_KEY)
        except Exception:
            pass
