# -*- coding: utf-8 -*-
"""CoPaw installation logic."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Callable, Optional

from .detect import write_install_info
from .shortcuts import (
    create_desktop_shortcut,
    create_startmenu_shortcut,
)

# uv installer URL
_UV_INSTALLER_URL = "https://astral.sh/uv/install.ps1"
_PYTHON_VERSION = "3.12"
_COPAW_PACKAGE = "copaw"


class InstallStep:
    def __init__(self, name: str, weight: float = 1.0):
        self.name = name
        self.weight = weight


INSTALL_STEPS = [
    InstallStep("检查系统环境", 0.5),
    InstallStep("安装 uv 包管理器", 1.5),
    InstallStep("创建 Python 虚拟环境", 1.0),
    InstallStep("安装 CoPaw 依赖包", 4.0),
    InstallStep("执行 CoPaw 初始化", 1.0),
    InstallStep("部署管理工具", 0.5),
    InstallStep("创建桌面快捷方式", 0.5),
    InstallStep("完成安装", 0.5),
]


class Installer:
    def __init__(
        self,
        install_dir: str,
        create_desktop_sc: bool = True,
        log_cb: Optional[Callable[[str], None]] = None,
        progress_cb: Optional[Callable[[float, str], None]] = None,
        source_dir: Optional[str] = None,
    ):
        self.install_dir = Path(install_dir)
        self.create_desktop_sc = create_desktop_sc
        self._log = log_cb or print
        self._progress = progress_cb or (lambda p, s: None)
        self.source_dir = Path(source_dir) if source_dir else None
        self._total_weight = sum(s.weight for s in INSTALL_STEPS)
        self._done_weight = 0.0
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def _check_cancel(self):
        if self._cancelled:
            raise RuntimeError("安装已取消")

    def _step(self, step: InstallStep, detail: str = ""):
        self._done_weight += step.weight
        pct = min(99.0, self._done_weight / self._total_weight * 100)
        label = f"{step.name}" + (f" – {detail}" if detail else "")
        self._progress(pct, label)
        self._log(f"[步骤] {label}")

    def _run(
        self,
        args: list[str],
        desc: str,
        env: Optional[dict] = None,
        cwd: Optional[str] = None,
        timeout: int = 600,
    ) -> bool:
        self._log(f"  运行: {' '.join(args[:3])}…")
        run_env = os.environ.copy()
        if env:
            run_env.update(env)
        try:
            proc = subprocess.Popen(
                args,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=run_env,
                cwd=cwd,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
            output_lines = []
            for line in proc.stdout:
                line = line.rstrip()
                if line:
                    output_lines.append(line)
                    self._log(f"    {line}")
                self._check_cancel()
            proc.wait(timeout=timeout)
            if proc.returncode != 0:
                self._log(f"  [FAIL] {desc} 返回码: {proc.returncode}")
                return False
            return True
        except RuntimeError:
            raise
        except subprocess.TimeoutExpired:
            proc.kill()
            self._log(f"  [FAIL] {desc} 超时（{timeout}s）")
            return False
        except Exception as exc:
            self._log(f"  [FAIL] {desc} 异常: {exc}")
            return False

    # ── console frontend ───────────────────────────────────────────────────

    def _prepare_console(self, source_dir: Path):
        """Ensure console/dist is built and copied to src/copaw/console/."""
        console_dest = source_dir / "src" / "copaw" / "console"
        console_dist = source_dir / "console" / "dist"

        # Already populated (pre-built with the source)
        if (console_dest / "index.html").exists():
            self._log("  Web 控制台已就绪（使用预构建版本）")
            return

        # Copy from console/dist if available (pre-built by release pipeline)
        if (console_dist / "index.html").exists():
            self._log("  复制 console/dist 到 src/copaw/console/…")
            if console_dest.exists():
                shutil.rmtree(console_dest)
            shutil.copytree(console_dist, console_dest)
            self._log("  Web 控制台复制完成")
            return

        # Try to build from source with npm
        package_json = source_dir / "console" / "package.json"
        if not package_json.exists():
            self._log("  [WARN] 未找到 console/package.json，跳过前端构建")
            return

        npm = shutil.which("npm")
        if not npm:
            self._log("  [WARN] 未找到 npm，跳过前端构建（控制台 UI 不可用）")
            self._log("         安装完成后可访问 http://127.0.0.1:8088/api/version 验证服务")
            return

        self._log("  构建 Web 控制台（npm ci && npm run build）…")
        console_dir = str(source_dir / "console")

        ok = self._run([npm, "ci"], "npm ci", cwd=console_dir, timeout=180)
        if not ok:
            self._log("  [WARN] npm ci 失败，跳过前端构建")
            return

        ok = self._run([npm, "run", "build"], "npm run build", cwd=console_dir, timeout=300)
        if not ok:
            self._log("  [WARN] npm run build 失败，跳过前端构建")
            return

        if (console_dist / "index.html").exists():
            if console_dest.exists():
                shutil.rmtree(console_dest)
            shutil.copytree(console_dist, console_dest)
            self._log("  Web 控制台构建并复制完成")
        else:
            self._log("  [WARN] 构建完成但未找到 index.html")

    # ── uv ─────────────────────────────────────────────────────────────────

    def _find_uv(self) -> Optional[str]:
        uv = shutil.which("uv")
        if uv:
            return uv
        candidates = [
            Path.home() / ".local" / "bin" / "uv.exe",
            Path.home() / ".cargo" / "bin" / "uv.exe",
            Path(os.environ.get("LOCALAPPDATA", "")) / "uv" / "uv.exe",
        ]
        for c in candidates:
            if c.exists():
                return str(c)
        return None

    def _ensure_uv(self) -> str:
        uv = self._find_uv()
        if uv:
            self._log(f"  uv 已找到: {uv}")
            return uv

        self._log("  uv 未安装，正在下载安装…")
        if sys.platform == "win32":
            # Download uv.exe directly from GitHub releases
            install_dir = Path.home() / ".local" / "bin"
            install_dir.mkdir(parents=True, exist_ok=True)
            uv_exe = install_dir / "uv.exe"

            self._log(f"  下载 uv 到 {uv_exe}…")
            try:
                import urllib.request
                import zipfile
                import io
                import shutil

                # Download uv from GitHub releases
                uv_url = "https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip"

                req = urllib.request.Request(
                    uv_url,
                    headers={'User-Agent': 'Mozilla/5.0'}
                )
                with urllib.request.urlopen(req, timeout=120) as response:
                    zip_data = response.read()
                self._log(f"  下载完成，{len(zip_data) // 1024} KB")

                # Extract uv.exe from zip
                with zipfile.ZipFile(io.BytesIO(zip_data)) as zf:
                    uv_name = None
                    for name in zf.namelist():
                        if name.endswith('uv.exe'):
                            uv_name = name
                            break
                    if not uv_name:
                        raise RuntimeError("ZIP 档案中找不到 uv.exe")

                    temp_extract = install_dir / "uv_temp"
                    zf.extract(uv_name, str(temp_extract))
                    extracted_exe = temp_extract / uv_name
                    if extracted_exe.parent != install_dir:
                        shutil.move(str(extracted_exe), str(uv_exe))
                        shutil.rmtree(temp_extract)
                    else:
                        extracted_exe.rename(uv_exe)

                self._log(f"  uv.exe 已安装到 {uv_exe}")

            except Exception as e:
                self._log(f"  下载失败：{e}")
                raise RuntimeError(f"uv 下载失败：{e}")

            # Refresh PATH
            for p in [
                str(Path.home() / ".local" / "bin"),
                str(Path.home() / ".cargo" / "bin"),
                str(Path(os.environ.get("LOCALAPPDATA", "")) / "uv"),
            ]:
                if p not in os.environ.get("PATH", ""):
                    os.environ["PATH"] = p + ";" + os.environ.get("PATH", "")
        else:
            ok = self._run(
                ["sh", "-c", "curl -LsSf https://astral.sh/uv/install.sh | sh"],
                "安装 uv",
                timeout=120,
            )
            if not ok:
                raise RuntimeError("uv 安装失败")

        # Verify uv works
        import time
        for i in range(5):
            time.sleep(0.3)
            if uv_exe.exists():
                try:
                    result = subprocess.run(
                        [str(uv_exe), "--version"],
                        capture_output=True,
                        text=True,
                        timeout=5
                    )
                    if result.returncode == 0:
                        self._log(f"  uv 验证成功：{result.stdout.strip()}")
                        return str(uv_exe)
                except Exception:
                    pass
            self._log(f"  等待 uv 就绪... ({i+1}/5)")

        # Fallback: just check if file exists
        if uv_exe.exists():
            self._log(f"  uv 已安装 (未验证版本): {uv_exe}")
            return str(uv_exe)

        raise RuntimeError(f"uv 安装失败：{uv_exe} 不存在")

    # ── main install ───────────────────────────────────────────────────────

    def run(self) -> bool:
        try:
            return self._run_steps()
        except RuntimeError as exc:
            self._log(f"[错误] {exc}")
            self._progress(-1, str(exc))
            return False
        except Exception as exc:
            self._log(f"[错误] 安装意外失败: {exc}")
            self._progress(-1, str(exc))
            return False

    def _run_steps(self) -> bool:
        import tempfile

        # Use a dedicated temp dir as CWD for all subprocesses.
        # This prevents Windows NUL-device artifacts from landing in the install dir.
        _tmp_work = Path(tempfile.mkdtemp(prefix="copaw_install_"))
        try:
            return self._run_steps_inner(_tmp_work)
        finally:
            shutil.rmtree(_tmp_work, ignore_errors=True)

    def _run_steps_inner(self, work_dir: Path) -> bool:
        # Step 1: Check env
        self._check_cancel()
        step = INSTALL_STEPS[0]
        self._log("检查系统环境…")
        self.install_dir.mkdir(parents=True, exist_ok=True)
        self._step(step, str(self.install_dir))

        # Step 2: uv
        self._check_cancel()
        step = INSTALL_STEPS[1]
        self._log("准备 uv 包管理器…")
        uv = self._ensure_uv()
        self._step(step, uv)

        # Step 3: venv
        self._check_cancel()
        step = INSTALL_STEPS[2]
        venv_dir = self.install_dir / "venv"
        self._log(f"创建 Python {_PYTHON_VERSION} 虚拟环境于 {venv_dir}…")
        ok = self._run(
            [uv, "venv", str(venv_dir), "--python", _PYTHON_VERSION, "--quiet"],
            "创建虚拟环境",
            cwd=str(work_dir),
        )
        if not ok:
            raise RuntimeError(f"创建虚拟环境失败，请确认已安装 Python {_PYTHON_VERSION}")

        venv_python = venv_dir / "Scripts" / "python.exe"
        if not venv_python.exists():
            venv_python = venv_dir / "bin" / "python"
        if not venv_python.exists():
            raise RuntimeError("虚拟环境创建失败，未找到 Python 可执行文件")
        self._step(step, f"Python {_PYTHON_VERSION}")

        # Step 4: Install CoPaw
        self._check_cancel()
        step = INSTALL_STEPS[3]

        if self.source_dir and self.source_dir.exists():
            # Ensure console frontend is available before pip install
            self._prepare_console(self.source_dir)
            self._log(f"从本地源码安装 CoPaw: {self.source_dir}…")
            pkg_spec = str(self.source_dir)
        else:
            # Install from PyPI
            self._log("从 PyPI 安装 CoPaw（可能需要几分钟）…")
            pkg_spec = _COPAW_PACKAGE

        ok = self._run(
            [uv, "pip", "install", pkg_spec, "--python", str(venv_python), "--prerelease=allow"],
            "安装 CoPaw",
            cwd=str(work_dir),
            timeout=600,
        )
        if not ok:
            raise RuntimeError("CoPaw 安装失败，请检查网络连接后重试")

        copaw_exe = venv_dir / "Scripts" / "copaw.exe"
        if not copaw_exe.exists():
            copaw_exe = venv_dir / "bin" / "copaw"
        if not copaw_exe.exists():
            raise RuntimeError("CoPaw 安装失败，未找到 copaw 命令")

        self._step(step, "安装完成")

        # Step 5: Init
        self._check_cancel()
        step = INSTALL_STEPS[4]
        self._log("执行 copaw init --defaults --accept-security…")
        ok = self._run(
            [str(copaw_exe), "init", "--defaults", "--accept-security"],
            "初始化 CoPaw",
            cwd=str(work_dir),
            timeout=120,
        )
        if not ok:
            self._log("  [WARN] 初始化未完全成功，请稍后手动配置 LLM 提供商")
        self._step(step, "初始化完成")

        # Step 6: Deploy manager
        self._check_cancel()
        step = INSTALL_STEPS[5]
        manager_exe = self._deploy_manager()
        self._step(step, "管理工具部署完成")

        # Step 7: Shortcuts
        self._check_cancel()
        step = INSTALL_STEPS[6]
        if self.create_desktop_sc and manager_exe:
            create_desktop_shortcut(manager_exe)
            create_startmenu_shortcut(manager_exe)
            self._log("  桌面快捷方式已创建")
        self._step(step)

        # Step 8: Register
        self._check_cancel()
        step = INSTALL_STEPS[7]
        write_install_info(str(self.install_dir))

        # Write manager config with install dir
        self._write_manager_config()

        # Deploy standalone uninstaller to install dir
        self._deploy_uninstaller()

        self._progress(100.0, "安装完成！")
        self._log("[完成] CoPaw 安装成功！")
        self._step(step)
        return True

    def _deploy_manager(self) -> Optional[str]:
        """Copy the entire copaw-manager directory to install dir."""
        import sys as _sys

        dst_dir = self.install_dir / "copaw-manager"
        dst_exe = dst_dir / "copaw-manager.exe"

        # When running as PyInstaller bundle:
        # manager files are extracted to _MEIPASS/copaw-manager/ (dir + _internal/)
        if getattr(_sys, "frozen", False):
            bundle_dir = Path(_sys._MEIPASS)
            src_dir = bundle_dir / "copaw-manager"
            if src_dir.is_dir() and (src_dir / "copaw-manager.exe").exists():
                if dst_dir.exists():
                    shutil.rmtree(dst_dir)
                shutil.copytree(src_dir, dst_dir)
                self._log(f"  管理工具已部署至: {dst_exe}")
                return str(dst_exe)
            self._log(f"  [WARN] 未在 bundle 中找到 copaw-manager 目录: {src_dir}")

        # Development mode: copy from dist/copaw-manager/
        dev_src = Path(__file__).parent.parent.parent / "dist" / "copaw-manager"
        if dev_src.is_dir() and (dev_src / "copaw-manager.exe").exists():
            if dst_dir.exists():
                shutil.rmtree(dst_dir)
            shutil.copytree(dev_src, dst_dir)
            self._log(f"  管理工具已部署至: {dst_exe}")
            return str(dst_exe)

        self._log("  [WARN] 未找到 copaw-manager 目录，跳过部署")
        return None

    def _deploy_uninstaller(self) -> None:
        """Copy CoPaw-Uninstall.exe to the install directory."""
        import sys as _sys

        dst = self.install_dir / "CoPaw-Uninstall.exe"

        if getattr(_sys, "frozen", False):
            src = Path(_sys._MEIPASS) / "CoPaw-Uninstall.exe"
            if src.exists():
                shutil.copy2(str(src), str(dst))
                self._log(f"  卸载程序已部署至: {dst}")
                return

        # Development fallback
        dev_src = Path(__file__).parent.parent.parent / "dist" / "CoPaw-Uninstall.exe"
        if dev_src.exists():
            shutil.copy2(str(dev_src), str(dst))
            self._log(f"  卸载程序已部署至: {dst}")
        else:
            self._log("  [WARN] 未找到 CoPaw-Uninstall.exe，跳过卸载程序部署")

    def _write_manager_config(self):
        """Write manager config pointing to new install dir."""
        import json
        import os
        appdata_dir = Path(os.environ.get("APPDATA", Path.home())) / "CoPaw"
        appdata_dir.mkdir(parents=True, exist_ok=True)
        config_file = appdata_dir / "manager_config.json"
        config = {
            "install_dir": str(self.install_dir),
            "host": "127.0.0.1",
            "port": 8088,
            "auto_start": False,
            "log_max_lines": 2000,
        }
        config_file.write_text(
            json.dumps(config, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        self._log(f"  管理器配置已写入: {config_file}")
