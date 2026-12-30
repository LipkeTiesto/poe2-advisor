"""Generate a PyInstaller VSVersionInfo resource file for Windows PE metadata."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

_VER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?$")


def parse_version_tuple(version: str) -> tuple[int, int, int, int]:
    """Parse X.Y.Z (or vX.Y.Z / X.Y.Z.W) into a 4-part Windows version tuple."""
    text = str(version or "").strip()
    m = _VER_RE.match(text)
    if not m:
        raise ValueError(f"Invalid version string: {version!r}")
    major, minor, patch = int(m.group(1)), int(m.group(2)), int(m.group(3))
    build = int(m.group(4)) if m.group(4) is not None else 0
    return (major, minor, patch, build)


def render_version_info(version: str) -> str:
    """Render a PyInstaller VSVersionInfo text specification for PoE2 Advisor."""
    major, minor, patch, build = parse_version_tuple(version)
    ver3 = f"{major}.{minor}.{patch}"
    ver4 = f"{major}.{minor}.{patch}.{build}"
    return (
        "VSVersionInfo(\n"
        "  ffi=FixedFileInfo(\n"
        f"    filevers=({major}, {minor}, {patch}, {build}),\n"
        f"    prodvers=({major}, {minor}, {patch}, {build}),\n"
        "    mask=0x3F,\n"
        "    flags=0x0,\n"
        "    OS=0x40004,\n"
        "    fileType=0x1,\n"
        "    subtype=0x0,\n"
        "    date=(0, 0)\n"
        "  ),\n"
        "  kids=[\n"
        "    StringFileInfo(\n"
        "      [\n"
        "        StringTable(\n"
        "          '040904B0',\n"
        "          [\n"
        "            StringStruct('CompanyName', 'LipkeTiesto'),\n"
        "            StringStruct('FileDescription', 'PoE2 Advisor - Path of Exile 2 Companion'),\n"
        f"            StringStruct('FileVersion', '{ver4}'),\n"
        "            StringStruct('InternalName', 'PoE2Advisor'),\n"
        "            StringStruct('LegalCopyright', 'Copyright (c) 2026 LipkeTiesto (MIT License)'),\n"
        "            StringStruct('OriginalFilename', 'PoE2Advisor.exe'),\n"
        "            StringStruct('ProductName', 'PoE2 Advisor'),\n"
        f"            StringStruct('ProductVersion', '{ver3}'),\n"
        "          ]\n"
        "        )\n"
        "      ]\n"
        "    ),\n"
        "    VarFileInfo([VarStruct('Translation', [1033, 1200])])\n"
        "  ]\n"
        ")\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate PyInstaller VSVersionInfo file.")
    parser.add_argument("--version", required=True, help="App version (e.g. 0.8.1)")
    parser.add_argument("--output", required=True, help="Output file path")
    args = parser.parse_args()

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_version_info(args.version), encoding="utf-8")


if __name__ == "__main__":
    main()
