# -*- coding: utf-8 -*-
"""Create and remove Windows shortcuts."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def _ps_escape(s: str) -> str:
    return s.replace("'", "''")


def create_shortcut(
    shortcut_path: str,
    target_exe: str,
    description: str = "CoPaw Manager",
    icon_path: str = "",
    working_dir: str = "",
):
    """Create a Windows .lnk shortcut via PowerShell."""
    if sys.platform != "win32":
        return

    target = _ps_escape(target_exe)
    shortcut = _ps_escape(shortcut_path)
    desc = _ps_escape(description)
    work_dir = _ps_escape(working_dir or str(Path(target_exe).parent))
    icon = _ps_escape(icon_path or target_exe)

    ps_script = f"""
$WScript = New-Object -ComObject WScript.Shell
$Shortcut = $WScript.CreateShortcut('{shortcut}')
$Shortcut.TargetPath = '{target}'
$Shortcut.Description = '{desc}'
$Shortcut.WorkingDirectory = '{work_dir}'
$Shortcut.IconLocation = '{icon}'
$Shortcut.Save()
"""
    subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=15,
    )


def get_desktop_path() -> Path:
    """Return the current user's Desktop path."""
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders",
            ) as key:
                desktop, _ = winreg.QueryValueEx(key, "Desktop")
                return Path(desktop)
        except Exception:
            pass
    return Path.home() / "Desktop"


def get_start_menu_path() -> Path:
    """Return the user's Start Menu Programs path."""
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders",
            ) as key:
                programs, _ = winreg.QueryValueEx(key, "Programs")
                return Path(programs)
        except Exception:
            pass
    return Path.home() / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs"


def create_desktop_shortcut(manager_exe: str, icon_path: str = "") -> bool:
    """Create CoPaw Manager shortcut on the desktop."""
    try:
        desktop = get_desktop_path()
        shortcut_path = str(desktop / "CoPaw Manager.lnk")
        exe_path = Path(manager_exe)
        create_shortcut(
            shortcut_path=shortcut_path,
            target_exe=manager_exe,
            description="CoPaw Manager - 管理 CoPaw 服务",
            icon_path=icon_path or manager_exe,
            working_dir=str(exe_path.parent),
        )
        return True
    except Exception:
        return False


def create_startmenu_shortcut(manager_exe: str, icon_path: str = "") -> bool:
    """Create CoPaw Manager shortcut in the Start Menu."""
    try:
        programs = get_start_menu_path()
        copaw_dir = programs / "CoPaw"
        copaw_dir.mkdir(parents=True, exist_ok=True)
        shortcut_path = str(copaw_dir / "CoPaw Manager.lnk")
        exe_path = Path(manager_exe)
        create_shortcut(
            shortcut_path=shortcut_path,
            target_exe=manager_exe,
            description="CoPaw Manager",
            icon_path=icon_path or manager_exe,
            working_dir=str(exe_path.parent),
        )
        return True
    except Exception:
        return False


def remove_shortcuts():
    """Remove all CoPaw shortcuts."""
    # Desktop
    desktop = get_desktop_path()
    lnk = desktop / "CoPaw Manager.lnk"
    lnk.unlink(missing_ok=True)

    # Start Menu
    programs = get_start_menu_path()
    copaw_dir = programs / "CoPaw"
    if copaw_dir.exists():
        import shutil
        shutil.rmtree(copaw_dir, ignore_errors=True)
