import ctypes, os, shutil
from pathlib import Path

test_dir = Path("C:/copaw_nul_test2")
test_dir.mkdir(exist_ok=True)

nul = test_dir / "nul"
print("nul exists (device):", nul.exists())
print("nul is_file:", nul.is_file())

# Try delete via \\?\ extended path (bypasses Win32 device name reservation)
long_path = r"\\?\ ".strip() + str(nul.resolve())
long_path = "\\\\?\\" + str(nul.resolve())
print("extended path:", long_path)

ret = ctypes.windll.kernel32.DeleteFileW(long_path)
err = ctypes.GetLastError()
print(f"DeleteFileW result: {ret}  error: {err}")

print("nul exists after attempt:", nul.exists())

shutil.rmtree(str(test_dir), ignore_errors=True)
print("done")
