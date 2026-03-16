# -*- coding: utf-8 -*-
"""Entry point for copaw-manager.exe (used by PyInstaller)."""
import sys

# Ensure UTF-8 on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass

from copaw_manager.main import main

if __name__ == "__main__":
    main()
