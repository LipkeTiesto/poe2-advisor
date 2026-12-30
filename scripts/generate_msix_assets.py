"""Generate Microsoft Store / MSIX PNG visual assets from assets/icon.ico."""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

BG_COLOR = (0x14, 0x14, 0x16, 255)

REQUIRED_ASSETS: dict[str, tuple[int, int]] = {
    "StoreLogo.png": (50, 50),
    "StoreLogo.scale-200.png": (100, 100),
    "StoreLogo.scale-400.png": (200, 200),
    "Square44x44Logo.png": (44, 44),
    "Square44x44Logo.scale-200.png": (88, 88),
    "Square44x44Logo.targetsize-16_altform-unplated.png": (16, 16),
    "Square44x44Logo.targetsize-24_altform-unplated.png": (24, 24),
    "Square44x44Logo.targetsize-32_altform-unplated.png": (32, 32),
    "Square44x44Logo.targetsize-48_altform-unplated.png": (48, 48),
    "Square44x44Logo.targetsize-256_altform-unplated.png": (256, 256),
    "Square71x71Logo.png": (71, 71),
    "Square71x71Logo.scale-200.png": (142, 142),
    "Square150x150Logo.png": (150, 150),
    "Square150x150Logo.scale-200.png": (300, 300),
    "Wide310x150Logo.png": (310, 150),
    "Wide310x150Logo.scale-200.png": (620, 300),
    "Square310x310Logo.png": (310, 310),
    "Square310x310Logo.scale-200.png": (620, 620),
}


def _load_largest_rgba(icon_path: Path) -> Image.Image:
    with Image.open(icon_path) as ico:
        sizes = list(getattr(ico, "info", {}).get("sizes") or [])
        if sizes:
            best = max(sizes, key=lambda wh: wh[0] * wh[1])
            ico.size = best
        return ico.convert("RGBA").copy()


def _compose_centered(src: Image.Image, width: int, height: int, fill_ratio: float, bg_rgba: tuple[int, int, int, int]) -> Image.Image:
    canvas = Image.new("RGBA", (width, height), bg_rgba)
    target = max(1, int(round(min(width, height) * fill_ratio)))
    resized = src.resize((target, target), Image.Resampling.LANCZOS)
    x = (width - target) // 2
    y = (height - target) // 2
    canvas.paste(resized, (x, y), resized)
    return canvas


def generate_assets(icon_path: Path, out_dir: Path) -> list[Path]:
    """Generate all required MSIX logo PNGs in out_dir and return their paths."""
    src = _load_largest_rgba(Path(icon_path))
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name, (w, h) in REQUIRED_ASSETS.items():
        if name.startswith("Wide310x150Logo"):
            img = _compose_centered(src, w, h, fill_ratio=0.72, bg_rgba=BG_COLOR)
        elif name.startswith("Square310x310Logo"):
            img = _compose_centered(src, w, h, fill_ratio=0.82, bg_rgba=(0, 0, 0, 0))
        else:
            img = src.resize((w, h), Image.Resampling.LANCZOS)
        dest = target_dir / name
        img.save(dest, format="PNG")
        written.append(dest)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate MSIX visual assets from icon.ico.")
    parser.add_argument("--icon", default="assets/icon.ico", help="Source .ico file")
    parser.add_argument("--out-dir", required=True, help="Output Assets directory")
    args = parser.parse_args()
    paths = generate_assets(Path(args.icon), Path(args.out_dir))
    print(f"Generated {len(paths)} MSIX assets in {args.out_dir}")


if __name__ == "__main__":
    main()
