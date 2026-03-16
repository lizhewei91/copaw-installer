# -*- coding: utf-8 -*-
"""Configuration management for CoPaw Manager."""
from __future__ import annotations

import json
import os
from pathlib import Path


_APPDATA_DIR = Path(os.environ.get("APPDATA", Path.home())) / "CoPaw"
_CONFIG_FILE = _APPDATA_DIR / "manager_config.json"


def _detect_install_dir() -> str:
    """Return install_dir from install_info or fall back to ~/.copaw."""
    try:
        import sys as _sys
        _root = Path(__file__).parent.parent.parent
        _sys.path.insert(0, str(_root))
        from installer.core.detect import get_install_info
        info = get_install_info()
        if info and info.get("install_dir"):
            return info["install_dir"]
    except Exception:
        pass
    return str(Path.home() / ".copaw")


_DEFAULTS = {
    "install_dir": _detect_install_dir(),
    "host": "127.0.0.1",
    "port": 8088,
    "auto_start": False,
    "log_max_lines": 2000,
}


class Config:
    def __init__(self):
        self._data: dict = dict(_DEFAULTS)
        self._load()

    def _load(self):
        if _CONFIG_FILE.exists():
            try:
                data = json.loads(_CONFIG_FILE.read_text(encoding="utf-8"))
                self._data.update(data)
            except Exception:
                pass

    def save(self):
        _APPDATA_DIR.mkdir(parents=True, exist_ok=True)
        _CONFIG_FILE.write_text(
            json.dumps(self._data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def get(self, key: str, default=None):
        return self._data.get(key, default)

    def set(self, key: str, value):
        self._data[key] = value

    def get_appdata_dir(self) -> str:
        return str(_APPDATA_DIR)

    @property
    def install_dir(self) -> Path:
        return Path(self._data.get("install_dir", _DEFAULTS["install_dir"]))

    @property
    def host(self) -> str:
        return self._data.get("host", "127.0.0.1")

    @property
    def port(self) -> int:
        return int(self._data.get("port", 8088))

    @property
    def auto_start(self) -> bool:
        return bool(self._data.get("auto_start", False))

    @property
    def log_max_lines(self) -> int:
        return int(self._data.get("log_max_lines", 2000))

    def get_copaw_exe(self) -> Path:
        return self.install_dir / "venv" / "Scripts" / "copaw.exe"

    def get_service_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def get_log_file(self) -> Path:
        return _APPDATA_DIR / "copaw_service.log"

    def get_pid_file(self) -> Path:
        return _APPDATA_DIR / "copaw.pid"


_instance: Config | None = None


def get_config() -> Config:
    global _instance
    if _instance is None:
        _instance = Config()
    return _instance
