"""Check install directories for real files named 'nul'."""
import ctypes, os
from pathlib import Path

def file_type(path: Path) -> str:
    GENERIC_READ = 0x80000000
    OPEN_EXISTING = 3
    FILE_ATTRIBUTE_NORMAL = 128
    h = ctypes.windll.kernel32.CreateFileW(
        str(path), GENERIC_READ, 1, None, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, None
    )
    if h == ctypes.c_void_p(-1).value:
        err = ctypes.GetLastError()
        return f"OPEN_FAILED(err={err})"
    ft = ctypes.windll.kernel32.GetFileType(h)
    ctypes.windll.kernel32.CloseHandle(h)
    return {1: "DISK_FILE", 2: "CHAR_DEVICE", 3: "PIPE", 0: "UNKNOWN"}.get(ft, f"type={ft}")

check_dirs = [
    Path(r"C:\Program Files (x86)\copaw"),
    Path(r"C:\Users\Administrator\copaw"),
    Path(r"C:\Users\Administrator\.copaw"),
]

for d in check_dirs:
    if not d.exists():
        print(f"[not found] {d}")
        continue
    print(f"\n=== {d} ===")
    # Normal listing (what user sees in Explorer/cmd)
    entries = sorted(d.iterdir())
    print(f"  files ({len(entries)}): {[e.name for e in entries[:20]]}")
    # Check nul specifically
    nul = d / "nul"
    ftype = file_type(nul)
    print(f"  nul file_type: {ftype}")
    # Recursive check for any real disk file named nul
    real_nuls = []
    for root, dirs, files in os.walk(d):
        for name in files:
            if name.lower() == "nul":
                fp = Path(root) / name
                ft = file_type(fp)
                if "DISK_FILE" in ft:
                    real_nuls.append(str(fp))
    if real_nuls:
        print(f"  REAL nul disk files: {real_nuls}")
    else:
        print(f"  No real disk files named 'nul' found by os.walk")
