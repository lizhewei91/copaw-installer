"""End-to-end install test: installs CoPaw to a temp dir and verifies no real
disk file named 'nul' is created anywhere in the install directory tree."""
import ctypes
import os
import shutil
import sys
import tempfile
from pathlib import Path

# Add project root to path so installer package is importable
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from installer.core.installer import Installer

# ── helpers ────────────────────────────────────────────────────────────────

def get_file_type(path: Path) -> str:
    GENERIC_READ      = 0x80000000
    FILE_SHARE_READ   = 1
    OPEN_EXISTING     = 3
    FILE_ATTR_NORMAL  = 128
    INVALID_HANDLE    = ctypes.c_void_p(-1).value

    h = ctypes.windll.kernel32.CreateFileW(
        str(path), GENERIC_READ, FILE_SHARE_READ,
        None, OPEN_EXISTING, FILE_ATTR_NORMAL, None
    )
    if h == INVALID_HANDLE:
        return f"OPEN_FAILED(err={ctypes.GetLastError()})"
    ft = ctypes.windll.kernel32.GetFileType(h)
    ctypes.windll.kernel32.CloseHandle(h)
    return {1: "DISK_FILE", 2: "CHAR_DEVICE", 3: "PIPE"}.get(ft, f"UNKNOWN({ft})")


def find_nul_disk_files(root: Path) -> list[str]:
    """Walk root and return any real disk files literally named 'nul'."""
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        for fname in filenames:
            if fname.lower() == "nul":
                fp = Path(dirpath) / fname
                if get_file_type(fp) == "DISK_FILE":
                    found.append(str(fp))
    return found


# ── test ──────────────────────────────────────────────────────────────────

INSTALL_DIR = Path(tempfile.mkdtemp(prefix="copaw_e2e_"))
LOGS: list[str] = []

print(f"\n{'='*60}")
print(f"E2E Install Test")
print(f"Install dir : {INSTALL_DIR}")
print(f"{'='*60}\n")


def log(msg: str):
    LOGS.append(msg)
    # Only print key lines
    if any(k in msg for k in ("[步骤]", "[完成]", "[错误]", "[WARN]", "[FAIL]", "INFO")):
        print(f"  {msg}")


def prog(pct: float, step: str):
    bar = int(pct / 5) * "#" + int((100 - pct) / 5) * "."
    print(f"\r  [{bar}] {pct:5.1f}%  {step:<50}", end="", flush=True)
    if pct >= 100:
        print()


# Find bundled source
source_dir = ROOT / "source" / "CoPaw-0.0.3"
src_arg = str(source_dir) if source_dir.exists() else None
print(f"Source dir  : {src_arg or '(PyPI)'}\n")

installer = Installer(
    install_dir=str(INSTALL_DIR),
    create_desktop_sc=False,       # skip shortcuts in test
    log_cb=log,
    progress_cb=prog,
    source_dir=src_arg,
)

try:
    ok = installer.run()
finally:
    print()

print(f"\n{'='*60}")
print(f"Install result: {'SUCCESS' if ok else 'FAILED'}")
print(f"{'='*60}\n")

# ── check for real nul files ──────────────────────────────────────────────
print("Checking install directory for real disk files named 'nul'...")
real_nuls = find_nul_disk_files(INSTALL_DIR)

if real_nuls:
    print(f"\n  [FAIL] Found {len(real_nuls)} real nul disk file(s):")
    for f in real_nuls:
        print(f"    {f}")
    result = "FAIL"
else:
    print("  [OK  ] No real disk files named 'nul' found.")
    result = "PASS"

# ── check NUL device (expected to exist in every dir) ────────────────────
nul_dev = INSTALL_DIR / "nul"
dev_type = get_file_type(nul_dev)
print(f"\n  NUL device check: {dev_type}")
print(f"  (CHAR_DEVICE is normal – it exists in every Windows directory)")

# ── directory listing ─────────────────────────────────────────────────────
print(f"\nInstall directory contents ({INSTALL_DIR}):")
try:
    for item in sorted(INSTALL_DIR.iterdir()):
        tag = "[dir]" if item.is_dir() else "[file]"
        print(f"  {tag} {item.name}")
except Exception as e:
    print(f"  (listing error: {e})")

# ── cleanup ───────────────────────────────────────────────────────────────
print(f"\nCleaning up {INSTALL_DIR}...")
shutil.rmtree(str(INSTALL_DIR), ignore_errors=True)
print("Cleanup done.")

print(f"\n{'='*60}")
print(f"TEST RESULT: {result}")
print(f"{'='*60}\n")

sys.exit(0 if result == "PASS" else 1)
