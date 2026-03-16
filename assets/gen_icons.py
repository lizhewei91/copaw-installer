"""Generate CoPaw-SetUp.ico, manager.ico and uninstall.ico.

Uses a manual ICO writer that embeds PNG frames directly – compatible with
Windows Vista + and all major icon sizes (16–256 px).
"""
import io
import math
import struct
from pathlib import Path

from PIL import Image, ImageDraw

SIZES = [16, 32, 48, 64, 128, 256]
OUT = Path(__file__).parent


# ── manual ICO writer ──────────────────────────────────────────────────────

def save_ico(frames: list[Image.Image], path: Path) -> None:
    """Write a multi-frame ICO that embeds each frame as a PNG blob."""
    n = len(frames)
    pngs: list[bytes] = []
    for img in frames:
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        pngs.append(buf.getvalue())

    # Header: reserved=0, type=1 (ICO), count=n
    header = struct.pack("<HHH", 0, 1, n)

    # Directory entries: 6 bytes header + n*16 bytes dir
    data_offset = 6 + n * 16
    dir_data = b""
    for img, blob in zip(frames, pngs):
        w = img.width
        h = img.height
        bw = 0 if w >= 256 else w   # 0 means 256
        bh = 0 if h >= 256 else h
        dir_data += struct.pack(
            "<BBBBHHII",
            bw, bh,         # width / height
            0,              # colour count (0 = truecolour)
            0,              # reserved
            1,              # colour planes
            32,             # bits per pixel
            len(blob),      # size of image data
            data_offset,    # offset of image data
        )
        data_offset += len(blob)

    with open(path, "wb") as f:
        f.write(header)
        f.write(dir_data)
        for blob in pngs:
            f.write(blob)

    kb = path.stat().st_size // 1024
    print(f"[OK] {path.name:<22} {kb} KB  ({n} frames: {[s.width for s in frames]})")


# ── drawing helpers ────────────────────────────────────────────────────────

def new_canvas(size: int, bg: tuple) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    r = max(2, size // 6)
    # rounded-rectangle background
    try:
        draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=r, fill=bg)
    except AttributeError:
        draw.rectangle([0, 0, size - 1, size - 1], fill=bg)
    return img, draw


def draw_paw(draw: ImageDraw.ImageDraw, size: int, color: tuple,
             offset_y: float = -0.04, scale: float = 1.0) -> None:
    """Draw a 4-toe paw print; all sizes are fractions of `size`."""
    cx = size * 0.5
    cy = size * (0.54 + offset_y)

    # main pad
    pw = size * 0.38 * scale
    ph = size * 0.30 * scale
    draw.ellipse([cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2], fill=color)

    # toe pads
    tr = size * 0.10 * scale
    toe_y = cy - ph / 2 - size * 0.06 * scale
    for ox, oy in [
        (-size * 0.22 * scale,  size * 0.02 * scale),
        (-size * 0.08 * scale, -size * 0.05 * scale),
        ( size * 0.08 * scale, -size * 0.05 * scale),
        ( size * 0.22 * scale,  size * 0.02 * scale),
    ]:
        draw.ellipse(
            [cx + ox - tr, toe_y + oy - tr, cx + ox + tr, toe_y + oy + tr],
            fill=color,
        )


def draw_down_arrow(draw: ImageDraw.ImageDraw, size: int, color: tuple) -> None:
    """Small ↓ badge at bottom-right (shown for size >= 32)."""
    cx = size * 0.79
    shaft_w = max(1, size // 16)
    shaft_top = size * 0.62
    shaft_bot = size * 0.77
    tip_y     = size * 0.88
    head_half = size * 0.075
    draw.rectangle([cx - shaft_w, shaft_top, cx + shaft_w, shaft_bot], fill=color)
    draw.polygon(
        [(cx - head_half, shaft_bot), (cx + head_half, shaft_bot), (cx, tip_y)],
        fill=color,
    )


def draw_gear(draw: ImageDraw.ImageDraw, size: int, color: tuple) -> None:
    """Small ⚙ badge at bottom-right (shown for size >= 32)."""
    cx, cy = size * 0.79, size * 0.79
    outer_r = size * 0.115
    inner_r = size * 0.068
    teeth = 6
    pts = []
    for i in range(teeth * 2):
        angle = math.radians(i * 360 / (teeth * 2) - 90)
        r = outer_r if i % 2 == 0 else inner_r
        pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    draw.polygon(pts, fill=color)
    hub_r = inner_r * 0.52
    draw.ellipse([cx - hub_r, cy - hub_r, cx + hub_r, cy + hub_r], fill=(0, 0, 0, 0))


def draw_cross(draw: ImageDraw.ImageDraw, size: int, color: tuple) -> None:
    """Small ✕ badge at bottom-right (shown for size >= 32)."""
    cx, cy = size * 0.79, size * 0.79
    arm = size * 0.07
    lw  = max(2, size // 16)
    draw.line([cx - arm, cy - arm, cx + arm, cy + arm], fill=color, width=lw)
    draw.line([cx + arm, cy - arm, cx - arm, cy + arm], fill=color, width=lw)


# ── icon A: setup.ico ──────────────────────────────────────────────────────
#   background: deep blue (#1e40af)  |  paw: white  |  badge: emerald arrow

SETUP_BG    = (30,  64, 175, 255)
SETUP_PAW   = (255, 255, 255, 255)
SETUP_BADGE = (52,  211, 153, 255)

frames_setup: list[Image.Image] = []
for sz in SIZES:
    img, draw = new_canvas(sz, SETUP_BG)
    draw_paw(draw, sz, SETUP_PAW)
    if sz >= 32:
        draw_down_arrow(draw, sz, SETUP_BADGE)
    frames_setup.append(img)

save_ico(frames_setup, OUT / "setup.ico")


# ── icon B: manager.ico ────────────────────────────────────────────────────
#   background: dark slate (#0f172a)  |  paw: sky-blue  |  badge: amber gear

MGR_BG    = (15,  23,  42,  255)
MGR_PAW   = (56,  189, 248, 255)
MGR_BADGE = (251, 191,  36, 255)

frames_mgr: list[Image.Image] = []
for sz in SIZES:
    img, draw = new_canvas(sz, MGR_BG)
    draw_paw(draw, sz, MGR_PAW)
    if sz >= 32:
        draw_gear(draw, sz, MGR_BADGE)
    frames_mgr.append(img)

save_ico(frames_mgr, OUT / "manager.ico")


# ── icon C: uninstall.ico ──────────────────────────────────────────────────
#   background: dark red (#7f1d1d)  |  paw: rose  |  badge: red cross

UNI_BG    = (127, 29,  29,  255)
UNI_PAW   = (254, 202, 202, 255)
UNI_BADGE = (252, 165, 165, 255)

frames_uni: list[Image.Image] = []
for sz in SIZES:
    img, draw = new_canvas(sz, UNI_BG)
    draw_paw(draw, sz, UNI_PAW)
    if sz >= 32:
        draw_cross(draw, sz, UNI_BADGE)
    frames_uni.append(img)

save_ico(frames_uni, OUT / "uninstall.ico")

print("All icons generated.")
