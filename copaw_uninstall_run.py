# -*- coding: utf-8 -*-
"""CoPaw standalone uninstaller entry point."""
from installer.ui.uninstall_standalone import UninstallWindow


def main():
    app = UninstallWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
