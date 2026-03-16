# -*- coding: utf-8 -*-
"""CoPaw Setup – entry point."""
from __future__ import annotations

import sys


def main():
    from installer.ui.installer_window import InstallerWindow
    app = InstallerWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
