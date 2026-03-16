"""Verify that each EXE has the correct icon embedded by extracting the
icon resource via Windows API and sampling key pixel colours."""
import ctypes
import ctypes.wintypes
import io
import sys
from pathlib import Path

from PIL import Image

# ── Windows API helpers ────────────────────────────────────────────────────

shell32  = ctypes.windll.shell32
user32   = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

HICON = ctypes.wintypes.HICON


def extract_largest_icon(exe_path: str) -> Image.Image | None:
    """Extract the first icon group from an EXE and return a PIL Image."""
    # ExtractIconEx returns small + large icons
    large = (HICON * 1)()
    n = shell32.ExtractIconExW(exe_path, 0, large, None, 1)
    if n < 1 or not large[0]:
        return None

    hicon = large[0]
    # Get icon dimensions
    ii = ctypes.create_string_buffer(ctypes.sizeof(ctypes.wintypes.RECT) * 4)

    # Create a memory DC and bitmap to render the icon
    hdc_screen = user32.GetDC(None)
    hdc_mem    = ctypes.windll.gdi32.CreateCompatibleDC(hdc_screen)

    BITMAPINFOHEADER_SIZE = 40
    bmi_buf = ctypes.create_string_buffer(BITMAPINFOHEADER_SIZE)
    import struct
    sz = 256  # request 256×256
    struct.pack_into("<IiiHHIIiiII", bmi_buf, 0,
                     BITMAPINFOHEADER_SIZE, sz, -sz, 1, 32, 0, sz * sz * 4, 0, 0, 0, 0)

    pvBits = ctypes.c_void_p()
    hbm = ctypes.windll.gdi32.CreateDIBSection(
        hdc_mem, bmi_buf, 0, ctypes.byref(pvBits), None, 0)
    old_bm = ctypes.windll.gdi32.SelectObject(hdc_mem, hbm)

    # Fill with black
    ctypes.windll.gdi32.PatBlt(hdc_mem, 0, 0, sz, sz, 0x000042)  # BLACKNESS
    user32.DrawIconEx(hdc_mem, 0, 0, hicon, sz, sz, 0, None, 0x0003)

    # Read pixel data
    buf = (ctypes.c_ubyte * (sz * sz * 4))()
    ctypes.windll.gdi32.GetDIBits(hdc_mem, hbm, 0, sz, buf, bmi_buf, 0)

    # Clean up GDI
    ctypes.windll.gdi32.SelectObject(hdc_mem, old_bm)
    ctypes.windll.gdi32.DeleteObject(hbm)
    ctypes.windll.gdi32.DeleteDC(hdc_mem)
    user32.ReleaseDC(None, hdc_screen)
    user32.DestroyIcon(hicon)

    # Convert BGRA → RGBA
    raw = bytes(buf)
    img = Image.frombytes("RGBA", (sz, sz), raw, "raw", "BGRA")
    # Flip vertically (DIB is bottom-up)
    img = img.transpose(Image.FLIP_TOP_BOTTOM)
    return img


# ── Expected background colours at icon centre ────────────────────────────
# We sample a corner pixel (near top-left, inside the rounded rect fill)
# which should be close to the designed background colour.

EXPECTED = {
    "CoPaw-SetUp.exe":      {"bg_rgb": (30,  64, 175), "label": "blue (setup)"},
    "copaw-manager.exe":    {"bg_rgb": (15,  23,  42), "label": "dark slate (manager)"},
    "CoPaw-Uninstall.exe":  {"bg_rgb": (127, 29,  29), "label": "dark red (uninstall)"},
}

DIST = Path(__file__).parent.parent / "dist"
EXES = {
    "CoPaw-SetUp.exe":     DIST / "CoPaw-SetUp.exe",
    "copaw-manager.exe":   DIST / "copaw-manager" / "copaw-manager.exe",
    "CoPaw-Uninstall.exe": DIST / "CoPaw-Uninstall.exe",
}

TOLERANCE = 30   # allow some colour rounding from icon compression

def colour_close(a, b, tol=TOLERANCE):
    return all(abs(int(x) - int(y)) <= tol for x, y in zip(a, b))


all_ok = True
print()
for name, path in EXES.items():
    exp = EXPECTED[name]
    if not path.exists():
        print(f"  [MISS] {name}: file not found at {path}")
        all_ok = False
        continue

    img = extract_largest_icon(str(path))
    if img is None:
        print(f"  [FAIL] {name}: could not extract icon")
        all_ok = False
        continue

    # Sample a pixel near the centre-left area (should be background colour)
    sample_x, sample_y = 30, 128
    r, g, b, a = img.getpixel((sample_x, sample_y))
    exp_rgb = exp["bg_rgb"]
    ok = colour_close((r, g, b), exp_rgb)

    status = "OK  " if ok else "WARN"
    print(f"  [{status}] {name:<28}  "
          f"sampled=({r:3},{g:3},{b:3})  "
          f"expected≈({exp_rgb[0]:3},{exp_rgb[1]:3},{exp_rgb[2]:3})  "
          f"→ {exp['label']}")

    # Save extracted icon for visual inspection
    out_png = Path(__file__).parent / f"verify_{name.replace('.exe','')}.png"
    img.save(out_png)
    print(f"           saved preview → {out_png.name}")

    if not ok:
        all_ok = False

print()
if all_ok:
    print("All icons verified successfully.")
else:
    print("Some icons may need attention (check preview PNGs above).")
