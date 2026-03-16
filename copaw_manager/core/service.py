# -*- coding: utf-8 -*-
"""CoPaw service lifecycle management."""
from __future__ import annotations

import os
import queue
import subprocess
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable

import psutil

from .config import Config


class ServiceStatus:
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    ERROR = "error"
    NOT_INSTALLED = "not_installed"


class CopawService:
    def __init__(self, config: Config):
        self.config = config
        self._process: subprocess.Popen | None = None
        self._log_queue: queue.Queue[str] = queue.Queue(maxsize=5000)
        self._status = ServiceStatus.STOPPED
        self._status_callbacks: list[Callable[[str], None]] = []
        self._log_thread: threading.Thread | None = None
        self._lock = threading.Lock()

    # ── callbacks ──────────────────────────────────────────────────────────

    def add_status_callback(self, cb: Callable[[str], None]):
        self._status_callbacks.append(cb)

    def _set_status(self, status: str):
        self._status = status
        for cb in self._status_callbacks:
            try:
                cb(status)
            except Exception:
                pass

    # ── public api ─────────────────────────────────────────────────────────

    def get_status(self) -> str:
        if self._process is not None and self._process.poll() is None:
            return ServiceStatus.RUNNING
        # Check stale PID file
        pid_file = self.config.get_pid_file()
        if pid_file.exists():
            try:
                pid = int(pid_file.read_text().strip())
                proc = psutil.Process(pid)
                if proc.is_running() and "copaw" in " ".join(proc.cmdline()).lower():
                    return ServiceStatus.RUNNING
            except (ValueError, psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            pid_file.unlink(missing_ok=True)

        exe = self.config.get_copaw_exe()
        if not exe.exists():
            return ServiceStatus.NOT_INSTALLED
        return ServiceStatus.STOPPED

    def is_running(self) -> bool:
        return self.get_status() == ServiceStatus.RUNNING

    def start(self) -> bool:
        exe = self.config.get_copaw_exe()
        if not exe.exists():
            self._push_log(f"[ERROR] copaw.exe not found: {exe}")
            self._set_status(ServiceStatus.ERROR)
            return False

        if self.is_running():
            self._push_log("[INFO] Service already running.")
            return True

        self._set_status(ServiceStatus.STARTING)
        self._push_log(f"[INFO] Starting CoPaw: {exe}")

        try:
            log_file_path = self.config.get_log_file()
            log_file_path.parent.mkdir(parents=True, exist_ok=True)
            self._log_file_handle = open(log_file_path, "a", encoding="utf-8", buffering=1)

            env = os.environ.copy()
            self._process = subprocess.Popen(
                [
                    str(exe),
                    "app",
                    "--host", self.config.host,
                    "--port", str(self.config.port),
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )

            # Save PID
            pid_file = self.config.get_pid_file()
            pid_file.parent.mkdir(parents=True, exist_ok=True)
            pid_file.write_text(str(self._process.pid))

            # Start log reader
            self._log_thread = threading.Thread(
                target=self._read_logs,
                args=(self._process,),
                daemon=True,
                name="copaw-log-reader",
            )
            self._log_thread.start()

            self._set_status(ServiceStatus.RUNNING)
            self._push_log(
                f"[INFO] Service started (PID={self._process.pid}) "
                f"at {self.config.get_service_url()}"
            )
            return True

        except Exception as exc:
            self._push_log(f"[ERROR] Failed to start service: {exc}")
            self._set_status(ServiceStatus.ERROR)
            return False

    def stop(self) -> bool:
        self._set_status(ServiceStatus.STOPPING)
        stopped = False

        if self._process is not None:
            try:
                if self._process.poll() is None:
                    self._process.terminate()
                    try:
                        self._process.wait(timeout=8)
                    except subprocess.TimeoutExpired:
                        self._process.kill()
                        self._process.wait(timeout=3)
                stopped = True
                self._push_log("[INFO] Service stopped.")
            except Exception as exc:
                self._push_log(f"[WARN] Stop error: {exc}")
            finally:
                self._process = None

        # Also kill by PID file
        pid_file = self.config.get_pid_file()
        if pid_file.exists():
            try:
                pid = int(pid_file.read_text().strip())
                proc = psutil.Process(pid)
                proc.terminate()
                proc.wait(timeout=5)
                stopped = True
            except (ValueError, psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            finally:
                pid_file.unlink(missing_ok=True)

        # Close log file handle
        if hasattr(self, "_log_file_handle") and self._log_file_handle:
            try:
                self._log_file_handle.close()
            except Exception:
                pass
            self._log_file_handle = None

        self._set_status(ServiceStatus.STOPPED)
        return stopped

    # ── log helpers ────────────────────────────────────────────────────────

    def _push_log(self, line: str):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = f"[{timestamp}] {line}"
        # Write to log file if handle available
        if hasattr(self, "_log_file_handle") and self._log_file_handle:
            try:
                self._log_file_handle.write(entry + "\n")
            except Exception:
                pass
        try:
            self._log_queue.put_nowait(entry)
        except queue.Full:
            try:
                self._log_queue.get_nowait()  # discard oldest
                self._log_queue.put_nowait(entry)
            except queue.Empty:
                pass

    def _read_logs(self, process: subprocess.Popen):
        try:
            if process.stdout:
                for line in process.stdout:
                    self._push_log(line.rstrip())
        except Exception:
            pass
        finally:
            # Process ended
            if self._status == ServiceStatus.RUNNING:
                self._set_status(ServiceStatus.STOPPED)
                self._push_log("[INFO] Service process exited.")

    def get_new_logs(self) -> list[str]:
        lines = []
        while True:
            try:
                lines.append(self._log_queue.get_nowait())
            except queue.Empty:
                break
        return lines

    def get_log_file_path(self) -> Path:
        return self.config.get_log_file()
