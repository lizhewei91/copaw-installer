# -*- coding: utf-8 -*-
"""CoPaw uninstallation logic."""
from __future__ import annotations

import os
import shutil
import sys
import time
from pathlib import Path
from typing import Callable, Optional

from .detect import delete_install_info, get_install_info
from .shortcuts import remove_shortcuts


class Uninstaller:
    def __init__(
        self,
        install_dir: str,
        log_cb: Optional[Callable[[str], None]] = None,
        progress_cb: Optional[Callable[[float, str], None]] = None,
    ):
        self.install_dir = Path(install_dir)
        self._log = log_cb or print
        self._progress = progress_cb or (lambda p, s: None)

    def _stop_service(self):
        """Attempt to stop any running copaw process."""
        try:
            import psutil
            for proc in psutil.process_iter(["name", "cmdline", "pid"]):
                try:
                    cmdline = " ".join(proc.info.get("cmdline") or [])
                    if "copaw" in cmdline.lower() and "app" in cmdline.lower():
                        self._log(f"  停止进程 PID={proc.pid}…")
                        proc.terminate()
                        try:
                            proc.wait(timeout=5)
                        except Exception:
                            proc.kill()
                except Exception:
                    pass
        except ImportError:
            pass

    def _remove_dir(self, path: Path, desc: str):
        if path.exists():
            self._log(f"  删除 {desc}: {path}")
            try:
                shutil.rmtree(path, ignore_errors=False)
            except PermissionError:
                # Retry after short wait (file lock)
                time.sleep(1)
                shutil.rmtree(path, ignore_errors=True)

    def run(self) -> bool:
        try:
            return self._run_steps()
        except Exception as exc:
            self._log(f"[错误] 卸载失败: {exc}")
            self._progress(-1, str(exc))
            return False

    def _run_steps(self) -> bool:
        self._progress(5, "正在停止 CoPaw 服务…")
        self._stop_service()
        time.sleep(0.5)

        self._progress(20, "删除虚拟环境…")
        self._remove_dir(self.install_dir / "venv", "Python 虚拟环境")

        self._progress(35, "删除安装文件…")
        # Remove copaw-manager directory
        self._remove_dir(self.install_dir / "copaw-manager", "copaw-manager 目录")

        # Remove standalone uninstaller and other loose files
        for fname in ["CoPaw-Uninstall.exe", "copaw.pid", "copaw.cmd"]:
            f = self.install_dir / fname
            try:
                if f.exists():
                    f.unlink(missing_ok=True)
                    self._log(f"  删除文件: {f}")
            except Exception as exc:
                self._log(f"  [WARN] 无法删除 {fname}: {exc}")

        # Remove bin dir
        self._remove_dir(self.install_dir / "bin", "bin 目录")

        self._progress(55, "删除配置数据…")
        # Remove appdata dir
        appdata_dir = Path(os.environ.get("APPDATA", Path.home())) / "CoPaw"
        self._remove_dir(appdata_dir, "CoPaw 应用数据")

        self._progress(70, "删除 CoPaw 工作目录…")
        # Remove CoPaw working dir (~/.copaw data - HEARTBEAT.md, config.json etc.)
        copaw_data = self.install_dir
        if copaw_data.exists() and not list(copaw_data.iterdir()):
            copaw_data.rmdir()
            self._log(f"  删除空目录: {copaw_data}")
        elif copaw_data.exists():
            # Remove remaining files but keep directory if user data exists.
            # Skip Windows reserved device names (nul, con, prn, …) – they cannot
            # be deleted via normal file APIs even though they "appear" in listings.
            _WIN_RESERVED = {"nul", "con", "prn", "aux", "com1", "lpt1"}
            for item in list(copaw_data.iterdir()):
                if item.name.lower() in _WIN_RESERVED:
                    continue
                if item.name not in ("logs",):
                    try:
                        if item.is_dir():
                            shutil.rmtree(item, ignore_errors=True)
                        else:
                            item.unlink(missing_ok=True)
                    except Exception:
                        pass

        self._progress(85, "删除桌面快捷方式…")
        remove_shortcuts()

        self._progress(95, "清理注册表和安装记录…")
        delete_install_info()
        self._remove_path_from_env()

        self._progress(100, "卸载完成！")
        self._log("[完成] CoPaw 已卸载")
        return True

    def _remove_path_from_env(self):
        """Remove CoPaw bin dir from user PATH registry entry."""
        if sys.platform != "win32":
            return
        try:
            import winreg
            bin_dir = str(self.install_dir / "bin")
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Environment",
                0,
                winreg.KEY_READ | winreg.KEY_WRITE,
            ) as key:
                try:
                    path_val, _ = winreg.QueryValueEx(key, "Path")
                    parts = [p for p in path_val.split(";") if p and p.lower() != bin_dir.lower()]
                    new_path = ";".join(parts)
                    winreg.SetValueEx(key, "Path", 0, winreg.REG_EXPAND_SZ, new_path)
                    self._log("  从 PATH 中移除 CoPaw bin 目录")
                except FileNotFoundError:
                    pass
        except Exception:
            pass
