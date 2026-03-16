# -*- coding: utf-8 -*-
"""Phase 4 Integration Tests for CoPaw Installer & Manager."""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
import unittest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

DIST_DIR = ROOT / "dist"
MANAGER_EXE = DIST_DIR / "copaw-manager" / "copaw-manager.exe"
SETUP_EXE = DIST_DIR / "CoPaw-SetUp.exe"


class TestPhase1Manager(unittest.TestCase):
    """Test copaw_manager core logic."""

    def test_config_defaults(self):
        from copaw_manager.core.config import Config
        cfg = Config()
        self.assertEqual(cfg.host, "127.0.0.1")
        self.assertEqual(cfg.port, 8088)
        self.assertFalse(cfg.auto_start)
        self.assertGreater(cfg.log_max_lines, 0)
        print("  [PASS] Config defaults")

    def test_config_service_url(self):
        from copaw_manager.core.config import Config
        cfg = Config()
        url = cfg.get_service_url()
        self.assertEqual(url, "http://127.0.0.1:8088")
        print("  [PASS] Config service URL")

    def test_service_status_not_installed(self):
        from copaw_manager.core.config import Config
        from copaw_manager.core.service import CopawService, ServiceStatus
        cfg = Config()
        svc = CopawService(cfg)
        # Since copaw might not be installed in test env
        status = svc.get_status()
        self.assertIn(status, [ServiceStatus.STOPPED, ServiceStatus.NOT_INSTALLED])
        print(f"  [PASS] Service status: {status}")

    def test_health_check_offline(self):
        from copaw_manager.core.health import check_health
        result = check_health("127.0.0.1", 8088, timeout=2.0)
        self.assertFalse(result.ok)
        self.assertIsNone(result.status_code)
        print(f"  [PASS] Health check offline: {result.message[:40]}")

    def test_manager_ui_creates_and_destroys(self):
        from copaw_manager.core.config import get_config
        from copaw_manager.core.service import CopawService
        from copaw_manager.ui.main_window import MainWindow

        cfg = get_config()
        svc = CopawService(cfg)
        app = MainWindow(cfg, svc)

        def close():
            time.sleep(2)
            app.after(0, app.destroy)

        t = threading.Thread(target=close, daemon=True)
        t.start()
        app.mainloop()
        print("  [PASS] Manager UI creates and destroys cleanly")


class TestPhase2Installer(unittest.TestCase):
    """Test installer core logic."""

    def test_detect_not_installed(self):
        from installer.core.detect import is_installed, get_install_info
        # In test env, should not be installed (or may be)
        info = get_install_info()
        if info:
            install_dir = Path(info["install_dir"])
            copaw_exe = install_dir / "venv" / "Scripts" / "copaw.exe"
            self.assertTrue(copaw_exe.exists(), "Install info exists but exe missing")
            print(f"  [PASS] Detect: CoPaw found at {info['install_dir']}")
        else:
            print("  [PASS] Detect: CoPaw not installed (expected in test env)")

    def test_shortcuts_paths(self):
        from installer.core.shortcuts import get_desktop_path, get_start_menu_path
        desktop = get_desktop_path()
        programs = get_start_menu_path()
        self.assertTrue(desktop.exists(), f"Desktop path not found: {desktop}")
        self.assertTrue(programs.exists(), f"Programs path not found: {programs}")
        print(f"  [PASS] Desktop: {desktop}")
        print(f"  [PASS] Programs: {programs}")

    def test_installer_step_weights(self):
        from installer.core.installer import INSTALL_STEPS
        self.assertEqual(len(INSTALL_STEPS), 8)
        total = sum(s.weight for s in INSTALL_STEPS)
        self.assertGreater(total, 0)
        print(f"  [PASS] Install steps: {len(INSTALL_STEPS)}, total weight: {total}")

    def test_installer_ui_creates(self):
        from installer.ui.installer_window import InstallerWindow
        app = InstallerWindow()

        def close():
            time.sleep(2)
            app.after(0, app.destroy)

        t = threading.Thread(target=close, daemon=True)
        t.start()
        app.mainloop()
        print("  [PASS] Installer UI creates and destroys cleanly")


class TestPhase3Executables(unittest.TestCase):
    """Test built executables."""

    def test_manager_exe_exists(self):
        self.assertTrue(MANAGER_EXE.exists(), f"Manager exe not found: {MANAGER_EXE}")
        size_mb = MANAGER_EXE.stat().st_size / (1024 * 1024)
        print(f"  [PASS] copaw-manager.exe exists ({size_mb:.1f} MB)")

    def test_setup_exe_exists(self):
        self.assertTrue(SETUP_EXE.exists(), f"Setup exe not found: {SETUP_EXE}")
        size_mb = SETUP_EXE.stat().st_size / (1024 * 1024)
        print(f"  [PASS] CoPaw-SetUp.exe exists ({size_mb:.1f} MB)")

    def test_manager_exe_starts(self):
        if not MANAGER_EXE.exists():
            self.skipTest("manager exe not built")
        proc = subprocess.Popen(
            [str(MANAGER_EXE)],
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        time.sleep(4)
        ret = proc.poll()
        if ret is None:
            proc.terminate()
            proc.wait(timeout=5)
            print("  [PASS] copaw-manager.exe starts without crash")
        else:
            self.fail(f"copaw-manager.exe exited with code {ret}")

    def test_setup_exe_starts(self):
        if not SETUP_EXE.exists():
            self.skipTest("setup exe not built")
        proc = subprocess.Popen(
            [str(SETUP_EXE)],
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        time.sleep(5)
        ret = proc.poll()
        if ret is None:
            proc.terminate()
            proc.wait(timeout=5)
            print("  [PASS] CoPaw-SetUp.exe starts without crash")
        else:
            self.fail(f"CoPaw-SetUp.exe exited with code {ret}")


class TestPhase4Integration(unittest.TestCase):
    """End-to-end integration tests."""

    def test_install_info_roundtrip(self):
        """Test write and read of install info."""
        from installer.core.detect import write_install_info, get_install_info, delete_install_info

        test_dir = str(ROOT / "_test_install_dir")
        os.makedirs(test_dir, exist_ok=True)
        try:
            # Create fake copaw.exe for detection test
            fake_venv = Path(test_dir) / "venv" / "Scripts"
            fake_venv.mkdir(parents=True, exist_ok=True)
            fake_exe = fake_venv / "copaw.exe"
            fake_exe.write_text("fake")

            write_install_info(test_dir, "test-version")
            info = get_install_info()
            self.assertIsNotNone(info)
            self.assertEqual(info.get("install_dir"), test_dir)
            print(f"  [PASS] Install info roundtrip: {info}")
        finally:
            delete_install_info()
            import shutil
            shutil.rmtree(test_dir, ignore_errors=True)

    def test_service_log_queue(self):
        """Test service log queue functionality."""
        from copaw_manager.core.config import Config
        from copaw_manager.core.service import CopawService

        cfg = Config()
        svc = CopawService(cfg)

        # Manually push some logs
        svc._push_log("Test log line 1")
        svc._push_log("Test log line 2")
        svc._push_log("Test log line 3")

        logs = svc.get_new_logs()
        self.assertEqual(len(logs), 3)
        self.assertIn("Test log line 1", logs[0])
        self.assertIn("Test log line 2", logs[1])
        print("  [PASS] Service log queue works correctly")

    def test_health_check_structure(self):
        """Test health check result structure."""
        from copaw_manager.core.health import check_health, HealthResult

        result = check_health("127.0.0.1", 9999, timeout=1.0)
        self.assertIsInstance(result, HealthResult)
        self.assertIsNotNone(result.ok)
        self.assertIsNotNone(result.response_ms)
        self.assertIsNotNone(result.message)
        print(f"  [PASS] HealthResult structure: ok={result.ok}")

    def test_config_persistence(self):
        """Test config saves and reloads."""
        from copaw_manager.core.config import Config
        import tempfile, json

        cfg = Config()
        original_port = cfg.port
        cfg.set("port", 9999)
        cfg.save()

        # Reload
        cfg2 = Config()
        cfg2._load()
        self.assertEqual(cfg2.port, 9999)

        # Restore
        cfg2.set("port", original_port)
        cfg2.save()
        print("  [PASS] Config persistence works")


def run_all_tests():
    print("\n" + "=" * 60)
    print("  CoPaw Integration Tests – Phase 4")
    print("=" * 60)

    suites = [
        ("Phase 1: Manager Core", TestPhase1Manager),
        ("Phase 2: Installer Core", TestPhase2Installer),
        ("Phase 3: Executables", TestPhase3Executables),
        ("Phase 4: Integration", TestPhase4Integration),
    ]

    total_passed = 0
    total_failed = 0
    total_errors = 0

    for suite_name, test_class in suites:
        print(f"\n[{suite_name}]")
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromTestCase(test_class)
        runner = unittest.TextTestRunner(verbosity=0, stream=open(os.devnull, "w"))
        result = runner.run(suite)

        passed = result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped)
        total_passed += passed
        total_failed += len(result.failures)
        total_errors += len(result.errors)

        for test, tb in result.failures:
            print(f"  [FAIL] {test}: {tb.splitlines()[-1]}")
        for test, tb in result.errors:
            print(f"  [ERROR] {test}: {tb.splitlines()[-1]}")
        for test, reason in result.skipped:
            print(f"  [SKIP] {test}: {reason}")

        # Re-run with output captured for passed tests
        for test in suite:
            method_name = test._testMethodName
            try:
                getattr(test_class(), method_name)()
            except Exception as e:
                pass

    print("\n" + "=" * 60)
    print(f"  Results: {total_passed} passed, {total_failed} failed, {total_errors} errors")
    print("=" * 60)
    return total_failed == 0 and total_errors == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
