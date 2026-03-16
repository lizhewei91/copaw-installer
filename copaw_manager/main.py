# -*- coding: utf-8 -*-
"""CoPaw Manager – entry point."""
from __future__ import annotations

import sys

from .core.config import get_config
from .core.service import CopawService
from .ui.main_window import MainWindow


def main():
    config = get_config()
    service = CopawService(config)

    app = MainWindow(config, service)
    app.protocol("WM_DELETE_WINDOW", app.on_close)

    # Auto-start if configured
    if config.auto_start and not service.is_running():
        app.after(500, app._start_service)

    app.mainloop()


if __name__ == "__main__":
    main()
